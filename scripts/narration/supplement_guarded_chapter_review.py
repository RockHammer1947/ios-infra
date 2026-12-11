#!/usr/bin/env python3
"""Recover exact archived German pairs and prepare a missing French diagnostic, offline only."""

import argparse
from contextlib import closing
from html import escape
import os
from pathlib import Path
import sqlite3
from urllib.parse import quote

from batch_narration_qa import alignment_follow_up, source_evidence
from package_reading import aligned_cues
from prepare_pilot_narration import pilot_payload
from production_capacity import queue_artifact
from production_executor import config_at, renderer, write_new
from production_preflight import PinnedJSONReader, inventory, parse_json_bytes, pin, within
from reading_second_pass import compare_chunks
from review_independent_asr import CONTROL_FIRST, CONTROL_FULL, control_matches, read_verified
from screen_preview_intelligibility import summarize
from stage_qwen_runtime_candidates import match_renderer, profile_inputs, queue_rows, trace_sample


def attempt_spec(row, artifact, reader, storage):
    request_pin, request = reader.read(Path(artifact["path"]).parent.parent / "request.json", [storage])
    spec = parse_json_bytes(row["spec"].encode())
    if (request["job_id"], request["attempt_id"], request["spec"]) != (row["id"], row["attempt_id"], spec):
        raise ValueError("Archived attempt request differs from the queue record")
    return spec, request_pin


def archive_rows(db, ids):
    db = db.resolve(strict=True)
    state = PinnedJSONReader.signature(db.stat())
    sidecars = [db.with_name(db.name + suffix) for suffix in ("-wal", "-shm", "-journal")]
    if any(path.exists() for path in sidecars):
        raise ValueError("Wait for a stable queue snapshot")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)) as conn:
        french = {row[0] for row in conn.execute("""
            SELECT id FROM jobs WHERE status='completed' AND output LIKE '%/audio.wav'
            AND json_extract(spec,'$.payload.locale')='fr-FR' AND json_extract(spec,'$.payload.chapter')=1
            AND json_extract(spec,'$.payload.mode')='original'
        """)}
    rows = queue_rows(db, ids | french)
    if PinnedJSONReader.signature(db.stat()) != state or any(path.exists() for path in sidecars):
        raise ValueError("Queue changed during archive inventory")
    return rows, french


def reading(row, audit_row, second_row, mode, voice, second_prefix, item, guard, reader, storage):
    audio = queue_artifact(row, storage, "audio.wav")
    evidence = queue_artifact(audit_row, storage, "audit.json")
    _, audit = reader.read(evidence["path"], [storage], expected=evidence)
    audit_spec, audit_request_pin = attempt_spec(audit_row, evidence, reader, storage)
    if audit["offline"] is not True or audit["expectedTextProvidedToASR"] is not False:
        raise ValueError("Expected a blind offline timed ASR audit")
    sample, = [x for x in audit["samples"] if x["audio"] == audio["path"]]
    if sample["voice"] != voice or sample["expectedTextProvidedToASR"] is not False \
            or sample["audioSHA256"] != audio["sha256"] or audio["path"] not in audit_spec["assets"].values():
        raise ValueError("Timed ASR audit is not for this exact guarded reading")
    transcript = Path(evidence["path"]).parent / Path(sample["transcriptFile"]).parent.name / "merged.asr.json"
    _, paths, metadata, timed, script, pins = source_evidence(
        {"locale": "de-DE", "chapter": 1, "mode": mode, "audio": audio["path"],
         "metadata": sample["metadata"], "transcript": str(transcript)}, item, storage)
    if pins["wav"] != audio["sha256"] or pins["metadata"] != sample["metadataSHA256"]:
        raise ValueError("Retained waveform/metadata differs from the timed audit")
    take = {"audio": audio["path"], "audioSHA256": pins["wav"], "voice": voice, "chapter": 1,
            "mode": mode, "scriptSHA256": item["scriptSHA256"], "lines": item["lines"]}
    lineage = trace_sample("de-DE", take, "pilot", row, storage, {"guarded": guard})
    if lineage["matchingCandidateRendererInputs"] != "guarded":
        raise ValueError("Audition used a different command, seed or guarded input hash")
    try:
        aligned_cues(metadata, timed, script)
        failures = []
    except ValueError:
        failures = alignment_follow_up(metadata, timed)
        if not failures:
            raise
    second = None
    if second_row is not None:
        output = queue_artifact(second_row, storage, "independent-transcripts.json")
        second_spec, second_request_pin = attempt_spec(second_row, output, reader, storage)
        _, blind = reader.read(output["path"], [storage], expected=output)
        by_id = read_verified(second_spec, blind)
        if not all(control_matches(by_id[name]["text"], expected)
                   for name, expected in (("control-full", CONTROL_FULL), ("control-truncated", CONTROL_FIRST))):
            raise ValueError("Independent Text ASR controls failed")
        matched = {f"chunk-{chunk['index']:04d}": by_id[f"{second_prefix}-{chunk['index']}"]
                   for chunk in timed["chunks"]}
        checks = compare_chunks(timed["chunks"], matched, pins["wav"])
        second = {"output": output, "request": second_request_pin, "chunks": len(checks),
                  "exactChunks": sum(check["exact"] for check in checks), "controlsPassed": True,
                  "nonExactChunks": [check["index"] for check in checks if not check["exact"]]}
    return {**lineage, "sourcePins": pins, "originalWAV": audio,
            "timedAudit": evidence, "timedAuditRequest": audit_request_pin,
            "timedASR": summarize(timed), "durationSeconds": metadata["duration"],
            "clippedFraction": sample["clippedFraction"], "exactCueCoverage": not failures,
            "cueFollowUp": failures, "blindSecondTextASR": second, "readyForApp": False}


def player(report, directory, storage):
    def link(path):
        return escape(quote(os.path.relpath(within(path, [storage], "private review link"), directory), safe="/"))

    parts = ['<!doctype html><html lang="zh-Hans"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<title>德语第 1 章 · 群晖留档试听</title>',
             '<style>body{max-width:48rem;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui}'
             'audio{width:100%}article{border-top:1px solid #888;margin:1rem 0}'
             'body{color-scheme:light dark}summary{cursor:pointer}</style>',
             '<h1>德语第 1 章 · 留档试听</h1>',
             '<p>两组录音分别是同一音色的 Text 和 Reflection。直接播放群晖的原始 WAV；'
             '没有改手机里的试听。本页不做发音或高亮验收。下列差异只是核听点，不是已确认误读。</p>']
    for row in report["readings"]:
        label = "Text" if row["mode"] == "original" else "Reflection"
        src = link(row["originalWAV"]["path"])
        rough = row["timedASR"]["lexicalAgreement"]
        parts.append(f'<article><h2>{escape(row["voice"])} · {label}</h2>'
                     f'<audio controls preload="none" src="{src}"></audio>'
                     f'<p>已有离线 ASR 的词汇一致率：{rough:.2%}。'
                     f'精确高亮校验：{"通过机械检查" if row["exactCueCoverage"] else "未通过"}。</p>')
        if row["cueFollowUp"]:
            parts.append(f'<details><summary>{len(row["cueFollowUp"])} 个待核听分段</summary><ol>')
            for item in row["cueFollowUp"]:
                start = item["start"]
                stamp = f"{int(start)//60}:{start%60:05.2f}"
                parts.append(f'<li><a href="{src}#t={start:.3f}">{stamp} 播放原始录音</a>'
                             f'<p lang="de">{escape(item["expected"])}</p></li>')
            parts.append('</ol></details>')
        parts.append('</article>')
    return "\n".join(parts + ['<p><a href="report.json">完整核对记录</a></p></html>\n'])


def run(args):
    config = config_at(args.config)
    storage, roots = config["production_root"], config["runtime_roots"]
    if not os.path.ismount(config["storage_mount"]):
        raise ValueError("Mounted NAS required")
    out = within(args.output, [storage], "supplement output")
    if out.exists() or args.output.is_symlink() or not out.parent.is_dir():
        raise ValueError("Use a fresh NAS output directory")
    reader = PinnedJSONReader()
    profile_pin, profile = reader.read(args.guarded_profile, roots)
    runtime_report_pin, runtime_report = reader.read(args.runtime_report, [storage])
    if runtime_report["kind"] != "qwen-runtime-candidates-not-acceptance" \
            or runtime_report["narratorApproved"] is not False or runtime_report["readyForApp"] is not False:
        raise ValueError("Expected the staged candidate report, not an acceptance file")
    closure_pin, closure = reader.read(runtime_report["modelClosure"]["path"], [storage],
                                       expected=runtime_report["modelClosure"])
    engine_pin, _ = reader.read(closure["engineConfig"]["path"], roots, expected=closure["engineConfig"])
    config_pin, _ = reader.read(args.config, roots, expected=closure["executorConfig"])
    guard = profile_inputs("guarded", config, config_pin["path"], engine_pin["path"], closure_pin, profile)
    source = inventory(args.book, args.core_map, storage)
    if source["coreMap"] != runtime_report["coreMap"]:
        raise ValueError("Runtime report belongs to an older set of source manuscripts")
    guarded_runtimes = {row["voice"]: row for row in runtime_report["runtimes"] if row["variant"] == "guarded"}
    for voice in ("Serena", "Ryan", "Aiden"):
        row = guarded_runtimes[voice]
        desc = renderer(row["runtime"], config, config_pin["path"])
        if not desc["guardedQwen"] or desc["runtimeSHA256"] != row["runtimeSHA256"]:
            raise ValueError("Guarded candidate runtime changed since staging")
    if {row[0] for row in args.pair} != {"Serena", "Ryan"} or len(args.pair) != 2:
        raise ValueError("Specify the two complete German voice pairs")
    ids = {job for pair in args.pair for job in pair[1:5]}
    if len(ids) != 8:
        raise ValueError("Distinct historical queue job IDs are required")
    rows, french = archive_rows(args.queue_db, ids)
    scripts = {(locale, item["mode"]): item for locale in ("de-DE", "fr-FR")
               for item in source["editions"][locale]["items"] if item["chapter"] == 1}
    preview_pin, preview = reader.read(args.private_preview, [storage])
    if preview["kind"] != "private-listening-qa-only" or preview["readyForAppStore"] is not False:
        raise ValueError("Expected the independent phone preview manifest")
    phone = {item["mode"]: item["source"]["wav"] for item in preview["readings"]
             if item["locale"] == "de-DE" and item["chapter"] == 1}
    readings = []
    for voice, text_job, reflection_job, timed_job, second_job, prefix in args.pair:
        for mode, job, second in (("original", text_job, rows[second_job]),
                                  ("interpretation", reflection_job, None)):
            checked = reading(rows[job], rows[timed_job], second, mode, voice, prefix,
                              scripts["de-DE", mode], guard, reader, storage)
            readings.append({**checked, "runtimeSHA256": guarded_runtimes[voice]["runtimeSHA256"],
                             "sameWAVAsPhonePreview": checked["audioSHA256"] == phone[mode]})

    french_text = scripts["fr-FR", "original"]
    references = [row for row in runtime_report["auditions"] if row["locale"] == "fr-FR"
                  and row.get("chapter") == 1 and row.get("mode") == "interpretation"
                  and row["voice"] == "Aiden" and row["matchingCandidateRendererInputs"] == "guarded"]
    reference, = references
    french_seen = []
    for job in sorted(french):
        spec = parse_json_bytes(rows[job]["spec"].encode())
        payload = spec["payload"]
        variant = match_renderer(spec, {"guarded": guard})
        if variant == "guarded" and payload.get("voice") == "Aiden" \
                and payload.get("scriptSHA256") == french_text["scriptSHA256"] \
                and payload.get("text") == "\n".join(french_text["lines"]):
            raise ValueError("Matching French Text already exists; inspect it instead of preparing a duplicate")
        french_seen.append({"job": job, "provider": spec["provider"], "guardedMatch": variant is not None})
    script_pin, script = reader.read(french_text["script"]["path"], [storage], expected=french_text["script"])
    payload = pilot_payload(script, "Aiden")
    request = {"schema_version": 1, "provider": profile["id"], "profile": "default",
               "assets": {"app_script": script_pin["path"], "manuscript": french_text["manuscript"]["path"],
                          "editorial_review": french_text["review"]["path"], "comparison": runtime_report_pin["path"]},
               "payload": payload}
    reader.verify_unchanged()
    out.mkdir()
    write_new(out / "french-guarded-text-diagnostic-batch.json",
              {"schema_version": 1, "jobs": [{"title": "Chang Dao · fr-FR · ch01 Text · guarded listening control",
                                             "request": request}]})
    report = {"schemaVersion": 1, "kind": "retained-chapter-one-diagnostic-not-acceptance",
              "coreMap": source["coreMap"], "runtimeCandidates": runtime_report_pin, "privatePreview": preview_pin,
              "readings": readings, "frenchText": {"examined": french_seen, "matchingGuardedTextFound": False,
                  "sameVoiceGuardedReflectionSHA256": reference["audioSHA256"],
                  "guardedCandidateRuntimeSHA256": guarded_runtimes["Aiden"]["runtimeSHA256"],
                  "profile": profile_pin, "script": script_pin,
                  "diagnosticBatch": pin(out / "french-guarded-text-diagnostic-batch.json", storage)},
              "queueSubmitted": False, "inferenceExecuted": False, "narratorApproved": False,
              "timelineApproved": False, "readyForApp": False}
    write_new(out / "report.json", report)
    with (out / "index.html").open("x", encoding="utf-8") as stream:
        stream.write(player(report, out, storage))
    print(f"Verified {len(readings)} retained German readings and one unsubmitted French diagnostic: {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "guarded-profile", "runtime-report", "book", "core-map", "queue-db",
                 "private-preview", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--pair", nargs=6, action="append", required=True,
                        metavar=("VOICE", "TEXT", "REFLECTION", "TIMED_ASR", "SECOND_TEXT_ASR", "SECOND_PREFIX"))
    run(parser.parse_args())


if __name__ == "__main__":
    main()
