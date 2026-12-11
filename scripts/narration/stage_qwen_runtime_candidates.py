#!/usr/bin/env python3
"""Validate local Qwen candidate runtimes and trace retained auditions; never approve or run them."""

import argparse
from collections import Counter
from contextlib import closing
from pathlib import Path
import re
import os
import sqlite3

from local_tts_runner import validated_payload
from production_capacity import queue_artifact
from production_executor import (CONTROLLER_DEPENDENCIES, ENGINE_RUNNERS, QWEN_GUARDED_RUNNER,
                                 config_at, renderer, verify_model_closure, write_new)
from production_preflight import (EDITIONS, PinnedJSONReader, inventory, load_json, parse_json_bytes, pin, within)
from voice_review_response import checked_voice_packet

VOICES = ("Aiden", "Ryan", "Serena", "Vivian")
RUNNERS = {"plain": ENGINE_RUNNERS["qwen"], "guarded": QWEN_GUARDED_RUNNER}


def sample_key(path, storage):
    relative = Path(path).relative_to(Path(storage) / "queue-runs")
    parts = relative.parts
    if len(parts) != 4 or not re.fullmatch(r"[a-f0-9]{12}", parts[0]) \
            or not re.fullmatch(r"[a-f0-9]{32}", parts[1]) or parts[2:] != ("artifacts", "audio.wav"):
        raise ValueError("Audition must come from its exact queue attempt")
    return parts[:2]


def match_renderer(spec, profiles):
    """Compare retained executable/configuration pins, not quality or old library/weight bytes."""
    seed = spec["payload"].get("seed")
    pins = spec.get("deployment_pins")
    if type(seed) is not int or seed != 42 or not isinstance(pins, list) \
            or any(not isinstance(row, list) or len(row) != 2
                   or any(not isinstance(value, str) for value in row) for row in pins):
        return None
    pinned = dict(pins)
    if len(pinned) != len(pins):
        return None
    matches = [variant for variant, profile in profiles.items()
               if spec["manifest"]["argv"] == profile["argv"]
               and all(pinned.get(name) == digest for name, digest in profile["historicalPins"].items())]
    return matches[0] if len(matches) == 1 else None


def queue_rows(path, job_ids):
    path = Path(path).resolve(strict=True)

    def signature():
        if any(path.with_name(path.name + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
            raise ValueError("Wait for a stable queue database before reading audition provenance")
        return PinnedJSONReader.signature(path.stat())

    before = signature()
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.row_factory = sqlite3.Row
        if db.execute("SELECT 1 FROM jobs WHERE status IN ('queued','running') LIMIT 1").fetchone():
            raise ValueError("Do not inspect immutable queue history while jobs are active")
        placeholders = ",".join("?" for _ in job_ids)
        rows = db.execute(f"""
            SELECT j.id, j.attempt_id, j.spec, j.output, j.output_sha, a.elapsed
            FROM jobs j JOIN attempts a ON j.attempt_id=a.id AND a.job_id=j.id
            WHERE j.status='completed' AND a.status='completed' AND j.id IN ({placeholders})
        """, sorted(job_ids)).fetchall()
    if signature() != before or {row["id"] for row in rows} != job_ids:
        raise ValueError("Queue changed or the audition attempts are missing or incomplete")
    return {row["id"]: dict(row) for row in rows}


def file_pin(path, roots):
    resolved = within(path, roots, "runtime dependency")
    return pin(resolved, next(root for root in roots if resolved.is_relative_to(Path(root).resolve())))


def profile_inputs(variant, config, config_path, engine_path, closure_pin, profile):
    roots = config["runtime_roots"]
    runner = str(Path(config["runner_root"]) / RUNNERS[variant])
    argv = [config["python"], runner, "--config", str(engine_path),
            "--request", "{request}", "--output", "{output}"]
    if profile.get("argv") != argv or profile.get("resources") != {"device": "gpu", "min_available_gib": 24} \
            or profile.get("output") != "audio.wav" or profile.get("output_kind") != "audio" \
            or type(profile.get("protocol")) is not int or profile["protocol"] != 1:
        raise ValueError("Expected the retained local 24 GiB Qwen profile for each variant")
    baseline_dependencies = [config["python"], *profile["dependencies"]]
    engine_config = load_json(engine_path)
    expected = {config["python"], runner, str(engine_path),
                str(Path(engine_config["model_path"]) / "deployment-manifest.json")}
    if variant == "guarded":
        expected.add(str(Path(config["runner_root"]) / RUNNERS["plain"]))
    if set(baseline_dependencies) != expected or len(baseline_dependencies) != len(expected):
        raise ValueError("Historical Qwen renderer dependency list changed")
    historical = {path: file_pin(path, roots)["sha256"] for path in baseline_dependencies}
    all_paths = [*baseline_dependencies, *CONTROLLER_DEPENDENCIES, config_path, closure_pin["path"]]
    virtualenv = Path(config["python"]).parent.parent / "pyvenv.cfg"
    if virtualenv.is_file():
        all_paths.append(virtualenv)
    dependencies = {item["path"]: item for item in (file_pin(path, roots) for path in all_paths)}
    manifest = {"protocol": 1, "id": f"changdao-qwen-candidate-{variant}",
                "label": f"Chang Dao Qwen {variant} candidate only", "revision": "candidate-v1",
                "argv": argv, "dependencies": sorted(dependencies), "generationClosure": closure_pin["path"],
                "resources": {"device": "gpu", "min_available_gib": 24},
                "output": "audio.wav", "output_kind": "audio"}
    return {"argv": argv, "historicalPins": historical, "manifest": manifest,
            "dependencyPins": [dependencies[path] for path in sorted(dependencies)]}


def trace_sample(locale, take, kind, row, storage, profiles):
    job, attempt = sample_key(take["audio"], storage)
    if (row["id"], row["attempt_id"], row["output"]) != (job, attempt, take["audio"]):
        raise ValueError("Audition is not the exact retained attempt")
    audio = queue_artifact(row, storage, "audio.wav")
    if audio["sha256"] != take["audioSHA256"]:
        raise ValueError("Historical queue WAV differs from the audition")
    request_path = Path(audio["path"]).parent.parent / "request.json"
    request_pin = pin(request_path, storage)
    request = load_json(request_path)
    spec = parse_json_bytes(row["spec"].encode())
    if (request["job_id"], request["attempt_id"], request["spec"]) != (job, attempt, spec):
        raise ValueError("Archived request does not match the completed queue attempt")
    payload = spec["payload"]
    if (payload["locale"], payload["voice"]) != (locale, take["voice"]) or take["voice"] not in VOICES:
        raise ValueError("Audition voice or region differs from the submitted request")
    details = {}
    if kind == "pilot":
        details = {field: take[field] for field in ("chapter", "mode", "scriptSHA256")}
        if any(payload[field] != value for field, value in details.items()) \
                or payload["text"] != "\n".join(take["lines"]):
            raise ValueError("Long audition did not use the currently verified spoken text")
    else:
        metadata = Path(audio["path"]).with_suffix(".narration.json")
        if pin(metadata, storage)["sha256"] != take["metadataSHA256"]:
            raise ValueError("Short audition metadata differs from the retained source")
    return {"locale": locale, "kind": kind, "voice": take["voice"], **details,
            "audioSHA256": audio["sha256"], "requestSHA256": request_pin["sha256"],
            "historicalProvider": spec["provider"], "matchingCandidateRendererInputs": match_renderer(spec, profiles)}


def stage(args):
    config = config_at(args.config)
    storage, roots = config["production_root"], config["runtime_roots"]
    if not os.path.ismount(config["storage_mount"]):
        raise ValueError("Mounted NAS required; no local fallback")
    out = within(args.output, [storage], "candidate output")
    if out.exists() or not out.parent.is_dir():
        raise ValueError("Use a fresh output directory under the existing NAS review root")
    reader = PinnedJSONReader()
    closure_pin, closure = reader.read(args.closure, [storage])
    if closure.get("narratorApproved") is not False or closure.get("readyForApp") is not False:
        raise ValueError("Expected a diagnostic model closure, not a release record")
    config_pin, _ = reader.read(args.config, roots, expected=closure["executorConfig"])
    engine_pin, engine_config = reader.read(closure["engineConfig"]["path"], roots,
                                             expected=closure["engineConfig"])
    model_check = verify_model_closure(closure, engine_config, roots)
    profiles = {}
    for variant, profile_path in (("plain", args.plain_profile), ("guarded", args.guarded_profile)):
        profile_pin, historical = reader.read(profile_path, roots)
        profiles[variant] = profile_inputs(variant, config, config_pin["path"],
                                           engine_pin["path"], closure_pin, historical)
        profiles[variant]["historicalProfile"] = profile_pin

    source = inventory(args.book, args.core_map, storage)
    key_pin, key = reader.read(args.source_key, [storage])
    if set(key["editions"]) != set(EDITIONS) or key["narratorApproved"] is not False or key["readyForApp"] is not False:
        raise ValueError("Expected all six diagnostic review editions")
    from guarded_tts_runner import bounded_chunks
    for edition in source["editions"].values():
        for item in edition["items"]:
            text = "\n".join(item["lines"])
            validated_payload({"locale": item["locale"], "text": text, "voice": VOICES[0]})
            bounded_chunks(text)

    takes = []
    for locale in EDITIONS:
        checked_voice_packet(source, key, args.source_key.parent / "listen", locale)
        for kind, field in (("short", "short"), ("pilot", "pilots")):
            takes.extend((locale, take, kind) for take in key["editions"][locale][field])
    jobs = {sample_key(take["audio"], storage)[0] for _, take, _ in takes}
    if not 1 <= len(takes) == len(jobs) <= 192:
        raise ValueError("Expected one distinct queue attempt per audition")
    rows = queue_rows(args.queue_db, jobs)
    traced = [trace_sample(locale, take, kind, rows[sample_key(take["audio"], storage)[0]], storage, profiles)
              for locale, take, kind in takes]
    reader.verify_unchanged()

    out.mkdir()
    runtime_rows = []
    for variant, profile in profiles.items():
        manifest_path = out / f"{variant}.provider-candidate.json"
        write_new(manifest_path, profile["manifest"])
        for voice in VOICES:
            runtime = {"provider": pin(manifest_path, storage), "dependencies": profile["dependencyPins"],
                       "voiceID": voice, "assets": {}}
            descriptor = renderer(runtime, config, config_pin["path"])
            if descriptor["guardedQwen"] != (variant == "guarded") \
                    or descriptor["wrapper"]["resources"]["min_available_gib"] != 24:
                raise ValueError("Candidate descriptor changed variant or memory reserve")
            runtime_rows.append({"variant": variant, "voice": voice, "runtime": runtime,
                                 "runtimeSHA256": descriptor["runtimeSHA256"]})
    counts = Counter((row["kind"], row["matchingCandidateRendererInputs"] or "unmatched") for row in traced)
    report = {"schemaVersion": 1, "kind": "qwen-runtime-candidates-not-acceptance",
              "coreMap": source["coreMap"], "sourceKey": key_pin, "modelClosure": closure_pin,
              "modelCheck": model_check, "scriptsCheckedForBothVariants": source["readingsChecked"],
              "runtimes": runtime_rows, "auditions": traced,
              "counts": {f"{kind}.{variant}": n for (kind, variant), n in sorted(counts.items())},
              "historicalMatchScope": "submitted command, seed and selected renderer/config/deployment hashes; not historical package or weight byte equivalence",
              "providerRegistered": False, "queueSubmitted": False, "inferenceExecuted": False,
              "narratorApproved": False, "readyForApp": False}
    report_path = out / "report.json"
    write_new(report_path, report)
    print(f"{len(runtime_rows)} candidate runtimes, {len(traced)} traced auditions, no inference: {report_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "closure", "plain-profile", "guarded-profile", "book", "core-map",
                 "source-key", "queue-db", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    stage(parser.parse_args())


if __name__ == "__main__":
    main()
