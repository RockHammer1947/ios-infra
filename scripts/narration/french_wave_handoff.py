"""Prepare French-only waves and blind ASR from the exact approved render plans."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from french_guarded_audit_handoff import ASR_PROVIDER, validate_guarded_audio
from french_render_worklist import EXPECTED, LOCALE, reading_key
from production_executor import config_at, prepare_batches, renderer, write_new
from production_preflight import PinnedJSONReader, acceptance_runtime, inventory, pin, receipt_decision, within


def choose_wave(schedule, plan, edition_sha, step, *, pilot=False):
    if schedule.get("kind") != "french-first-worklist-never-enqueue" or schedule.get("locale") != LOCALE \
            or schedule.get("editionSHA256") != edition_sha or schedule.get("readyForApp") is not False \
            or schedule.get("queueSubmitted") is not False:
        raise ValueError("Schedule must bind the current French edition")
    chapters = []
    wanted = set()
    for i, wave in enumerate(schedule["waves"], 1):
        group = wave["chapters"]
        if wave["step"] != i or not 1 <= len(group) <= 10 or wave["readings"] != 2*len(group) \
                or any(type(n) is not int for n in group):
            raise ValueError("Invalid French wave layout")
        chapters.extend(group)
        if step == i:
            wanted = set(group)
    if type(step) is not int or sorted(chapters) != list(range(1, 82)) or not wanted:
        raise ValueError("A French wave must partition the exact 81 chapters")
    wanted = handoff_chapters(wanted, step, pilot)
    scope = plan.get("renderScope", {})
    gate = plan["preflight"]["editionGates"][LOCALE]
    kind = "first-chapter-pilot" if pilot else "one-edition"
    if plan.get("kind") != "narration-production-prepared-not-submitted" or scope.get("kind") != kind \
            or (pilot and scope.get("chapter") != 1) \
            or scope.get("locale") != LOCALE or scope.get("blocked") != 0 or gate.get("accepted") is not True \
            or plan.get("queueSubmitted") is not False or plan.get("readyForApp") is not False:
        raise ValueError("Production French edition and runtime must be accepted before handoff")
    rows = [r for r in plan["preflight"]["items"] if r["locale"] == LOCALE]
    if len(rows) != len(EXPECTED) or {reading_key(row) for row in rows} != EXPECTED \
            or len({row["jobID"] for row in rows}) != len(EXPECTED) \
            or any(row["runtimeSHA256"] != gate["runtimeSHA256"]
                   or row["action"] not in ("reuse-render", "render-new-attempt") for row in rows):
        raise ValueError("Production plan is missing, duplicates or mixes French readings")
    if pilot:
        first = [r for r in rows if r["chapter"] == 1]
        planned = sum(row["action"] == "render-new-attempt" for row in first)
        if (scope.get("planned"), scope.get("reused")) != (planned, 2-planned):
            raise ValueError("Pilot counts do not match the two chapter-one readings")
    return [row for row in rows if row["chapter"] in wanted]


def handoff_chapters(chapters, wave, pilot):
    if type(pilot) is not bool:
        raise ValueError("Invalid French first-chapter pilot flag")
    if pilot:
        if wave != 1 or 1 not in chapters:
            raise ValueError("The chapter-one pilot must precede the first French wave")
        return {1}
    return set(chapters)


def make_asr_input(rows, storage):
    if not 1 <= len(rows) <= 20:
        raise ValueError("ASR handoff requires a single bounded French wave")
    assets, samples, used = {}, [], set()
    for row in rows:
        chapter, mode = reading_key(row)
        if (chapter, mode) not in EXPECTED:
            raise ValueError("Audio is not a French book reading")
        name = f"fr-ch{chapter:02d}-{mode}"
        if name in assets:
            raise ValueError("Duplicate reading")
        audio, metadata = (within(row["files"][k]["path"], [storage], k).resolve(strict=True)
                           for k in ("audio", "metadata"))
        if audio.name != "audio.wav" or metadata != audio.with_suffix(".narration.json") or audio in used:
            raise ValueError("Require one distinct WAV and matching sidecar per reading")
        used.add(audio)
        assets[name] = str(audio)
        assets[name + "_metadata"] = str(metadata)
        samples.append({"asset": name, "id": name})
    return {"schema_version": 1, "provider": ASR_PROVIDER, "profile": "default",
            "assets": assets, "payload": {"samples": samples}}


def review_provenance(edition, reader, planned, storage, voice):
    source = {reading_key(r): r for r in edition["items"]}
    rows = []
    for row in planned:
        if row["action"] != "reuse-render":
            raise ValueError("Wait for all render receipts in the selected wave")
        item = source[reading_key(row)]
        if item["scriptSHA256"] != row["scriptSHA256"] or item["sourceSHA256"] != row["sourceSHA256"]:
            raise ValueError("Receipt is from a different published script")
        receipt_pin, receipt = reader.read(row["receiptPath"], [storage])
        decision = receipt_decision(receipt, item, row["runtimeSHA256"], voice, storage)
        if decision["action"] != "reuse-render" or decision["files"] != row["files"]:
            raise ValueError("Production render receipt or WAV changed since planning")
        audio, metadata = (row["files"][leaf]["path"] for leaf in ("audio", "metadata"))
        metrics = validate_guarded_audio(audio, metadata, storage, "\n".join(item["lines"]))
        if any(pin(p["path"], storage) != p for p in row["files"].values()):
            raise ValueError("Production WAV or metadata changed during the PCM inspection")
        rows.append({**row, "receipt": receipt_pin, "guardedPCM": metrics})
    return rows


def render_request(planned, plan, provider):
    pending = {row["jobID"]: row for row in planned if row["action"] == "render-new-attempt"}
    jobs = [job for batch in plan["batches"] for job in batch["jobs"]
            if job["request"]["payload"]["jobID"] in pending]
    if {j["request"]["payload"]["jobID"] for j in jobs} != set(pending) or len(jobs) != len(pending):
        raise ValueError("Selected wave must have only its exact French production requests")
    for job in jobs:
        request = job["request"]
        payload = request["payload"]
        row = pending[payload["jobID"]]
        if request["provider"] != provider or any(payload[k] != row[k]
                for k in ("locale", "chapter", "mode", "runtimeSHA256")):
            raise ValueError("Render request and selected reading differ")
    return {"schema_version": 1, "jobs": jobs}


def run(args):
    config = config_at(args.config)
    root = Path(config["production_root"]).resolve(strict=True)
    if not Path(config["storage_mount"]).is_mount():
        raise ValueError("Mount NAS first; no local fallback")
    output = within(args.output, [root], "new handoff")
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Use a fresh handoff directory on NAS")
    reader = PinnedJSONReader()
    schedule_pin, schedule = reader.read(args.worklist, [root])
    acceptance_pin, accepted = reader.read(args.acceptance, [root])
    _, provider = reader.read(args.asr_provider, config["runtime_roots"])
    if provider.get("id") != ASR_PROVIDER or provider.get("resources") != {"device": "gpu", "min_available_gib": 24}:
        raise ValueError("Use the existing guarded local second-stage timed ASR")
    source = inventory(args.book, args.core_map, root)
    edition = source["editions"][LOCALE]
    if schedule.get("coreMapSHA256") != source["coreMap"]["sha256"]:
        raise ValueError("Worklist uses a stale core map")
    if not accepted.get("editions", {}).get(LOCALE):
        raise ValueError("No current French production acceptance; require editorial, listening and accent decisions")
    if set(accepted["editions"]) != {LOCALE}:
        raise ValueError("Require independently accepted French only; do not admit other locales")
    runtime, runtime_hash = acceptance_runtime(edition, accepted["editions"][LOCALE], LOCALE, root,
                                               config["runtime_roots"])
    descriptor = renderer(runtime, config, args.config, check_models=True)
    wrapper = descriptor["wrapper"]
    if not descriptor["guardedQwen"] or runtime["voiceID"] != "Aiden" \
            or wrapper["resources"]["min_available_gib"] < 24:
        raise ValueError("This handoff is scoped to the verified Aiden guarded configuration")
    pilot = getattr(args, "pilot", False)
    scope = {"pilot_locale" if pilot else "edition_locale": LOCALE}
    plan = prepare_batches(args.book, args.core_map, args.acceptance, args.config, **scope)
    rows = choose_wave(schedule, plan, edition["editionSHA256"], args.wave, pilot=pilot)
    if any(row["runtimeSHA256"] != runtime_hash for row in rows) \
            or source["coreMap"] != pin(args.core_map, root) \
            or source["chineseBook"] != pin(args.book, Path(args.book).resolve().parent):
        raise ValueError("Live source, core map or runtime changed during wave planning")
    prepared = {"kind": "private-french-production-wave-handoff", "locale": LOCALE,
                "wave": args.wave, "pilot": pilot, "stage": args.stage, "schedule": schedule_pin,
                "acceptance": acceptance_pin, "runtimeSHA256": runtime_hash,
                "editionSHA256": edition["editionSHA256"], "readings": len(rows),
                "queueSubmitted": False, "readyForApp": False}
    with TemporaryDirectory(prefix=".fr-production-wave-", dir=output.parent) as tmp:
        staged = Path(tmp) / "handoff"
        staged.mkdir(mode=0o700)
        if args.stage == "render":
            render = render_request(rows, plan, wrapper["id"])
            write_new(staged/"render-batch-unsubmitted.json", render)
            if render["jobs"]:
                write_new(staged/"provider-unregistered.json", wrapper)
            prepared["newRenderJobs"] = len(render["jobs"])
            prepared["existingRenderReceipts"] = len(rows) - len(render["jobs"])
        else:
            readings = review_provenance(edition, reader, rows, root, runtime["voiceID"])
            write_new(staged/"render-evidence.json", readings)
            write_new(staged/"asr-request-unsubmitted.json", make_asr_input(readings, root))
            prepared["asrReadings"] = len(readings)
        reader.verify_unchanged()
        write_new(staged/"handoff.json", prepared)
        staged.rename(output)
    return prepared


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("config", "book", "core-map", "acceptance", "worklist", "asr-provider", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    parser.add_argument("--stage", required=True, choices=("render", "asr"))
    parser.add_argument("--wave", required=True, type=int)
    parser.add_argument("--pilot", action="store_true", help="Verify only chapter 1 before full wave 1")
    try:
        print(json.dumps(run(parser.parse_args())))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f"French wave not staged: {error}\n")
