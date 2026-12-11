"""Check the exact chapter 8/38 blind ASR against retained WAVs and the reader clock."""

import argparse
from html import escape
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import quote

from batch_narration_qa import alignment_follow_up, source_evidence
from french_guarded_audit_handoff import ASR_PROVIDER, IDS, LOCALE
from package_reading import aligned_cues
from production_capacity import queue_artifact
from production_preflight import PinnedJSONReader, inventory, pin, within
from scan_private_qa_cue_pauses import ffmpeg_log, quiet_intervals
from screen_preview_intelligibility import summarize
from segmented_audio_audit import write_json
from stage_listening_qa import diagnostic_cues
from stage_qwen_runtime_candidates import queue_rows
from supplement_guarded_chapter_review import attempt_spec


def reading(storage, report_dir, track, item, samples, artifact, spec, verifier):
    ch = track["chapter"]
    name = f"fr-ch{ch:02d}-reflection"
    wav, sidecar = (track[k] for k in ("audio", "metadata"))
    if (spec["assets"][name], spec["assets"][name + "_metadata"]) != (wav["path"], sidecar["path"]):
        raise ValueError("Queue inputs do not match the handoff")
    sample, = [s for s in samples if s["audio"] == wav["path"]]
    if (sample["voice"], sample["locale"], sample["audioSHA256"], sample["metadata"],
        sample["metadataSHA256"], sample["expectedTextProvidedToASR"]) != (
            "Aiden", LOCALE, wav["sha256"], sidecar["path"], sidecar["sha256"], False):
        raise ValueError("Expected blind offline ASR for the pinned French WAV and sidecar")
    directory = report_dir / name
    directory.mkdir()
    transcript = Path(artifact["path"]).parent / name / "merged.asr.json"
    _, paths, metadata, timed, script, pins = source_evidence(
        {"locale": LOCALE, "chapter": ch, "mode": "interpretation", "audio": wav["path"],
         "metadata": sidecar["path"], "transcript": str(transcript)}, item, storage)
    if pins["wav"] != wav["sha256"] or pins["metadata"] != sidecar["sha256"] \
            or track["scriptSHA256"] != script["scriptSHA256"] or len(timed["chunks"]) != track["passages"]:
        raise ValueError("Audio or script binding changed")
    exact, estimated, error, diagnostic_error, native = True, 0, None, None, None
    mismatch = []
    try:
        cues = aligned_cues(metadata, timed, script)
    except ValueError as exc:
        exact, error = False, str(exc)
        mismatch = alignment_follow_up(metadata, timed)
        try:
            cues, estimated = diagnostic_cues(metadata, timed, script)
        except ValueError as exc:
            cues, estimated, diagnostic_error = None, None, str(exc)
    if cues is not None:
        cue_file = directory / ("exact.cues.json" if exact else "diagnostic-estimated.cues.json")
        quiet_file = directory / "quiet-intervals.json"
        intervals = quiet_intervals(ffmpeg_log(paths["audio"]), metadata["duration"])
        write_json(cue_file, cues)
        write_json(quiet_file, [{"start": a, "end": b} for a, b in intervals])
        process = subprocess.run([str(verifier), str(cue_file), item["script"]["path"], str(paths["audio"]),
                                  str(quiet_file)], check=False, capture_output=True, text=True, timeout=30)
        if process.returncode == 0:
            native = json.loads(process.stdout)
        else:
            diagnostic_error = next((line for line in process.stderr.splitlines() if "Error" in line),
                                    f"Native verifier exited with {process.returncode}")
    if wav != pin(paths["audio"], storage) or sidecar != pin(paths["metadata"], storage):
        raise ValueError("Audio or sidecar changed during the clock check")
    sparse = summarize(timed)
    return {"chapter": ch, "locale": LOCALE, "mode": "interpretation", "wav": wav, "pins": pins,
            "transcript": str(transcript), "duration": metadata["duration"], "passages": track["passages"],
            "rmsDBFS": sample["rmsDBFS"], "clippedFraction": sample["clippedFraction"], "blindASR": sparse,
            "strictAlignment": exact, "strictAlignmentError": error, "alignmentFollowUp": mismatch,
            "estimatedWordBoundaries": estimated, "nativeClockCheck": native, "nativeClockError": diagnostic_error,
            "eligibleForRelease": False}


def player(readings, output):
    parts = ['<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" '
             'content="width=device-width, initial-scale=1"><title>Chang Dao 法语朗读 · 本地核听</title>'
             '<style>body{max-width:50rem;margin:2rem auto;padding:0 1rem;font:1rem/1.5 system-ui;color-scheme:light dark}'
             'audio{width:100%}li{margin:1rem 0}small{display:block}</style>'
             '<h1>第 8、38 章 · 法语解读</h1><p>原始 WAV 与盲转写对照。差异可能来自识别器，不代表确认误读。'
             '估算时间轴只用来排查，不用于发布。</p>']
    for row in readings:
        wav = escape(quote(os.path.relpath(row["wav"]["path"], output), safe="/"))
        parts.append(f'<h2>第 {row["chapter"]} 章</h2><audio controls preload="none" src="{wav}"></audio>'
                     f'<p>盲转写词汇一致率：{row["blindASR"]["lexicalAgreement"]:.2%}</p>')
        parts.append('<details><summary>转写或时间轴待核点</summary><ol>')
        for flag in row["alignmentFollowUp"]:
            a, b = flag["start"], flag["end"]
            stamp = f"{int(a)//60}:{a%60:05.2f}"
            parts.append(f'<li><a href="{wav}#t={a:.3f},{b:.3f}">{stamp} · 播放这一段</a>'
                         f'<small lang="fr">稿件：{escape(flag["expected"])}</small>'
                         f'<small lang="fr">识别：{escape(flag["recognized"])}</small></li>')
        parts.append('</ol></details>')
    return "\n".join(parts + ['<p><a href="review.json">完整检查记录</a></p></html>\n'])


def run(args):
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mount NAS first")
    storage = within(args.storage, ["/Volumes/local"], "private project")
    output = within(args.output, [storage], "private review")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    reader = PinnedJSONReader()
    _, handoff = reader.read(args.handoff, [storage])
    record = queue_rows(args.queue_db, {args.asr_job})[args.asr_job]
    artifact = queue_artifact(record, storage, "audit.json")
    spec, request_pin = attempt_spec(record, artifact, reader, storage)
    _, audit = reader.read(artifact["path"], [storage], expected=artifact)
    ids = {f"fr-ch{ch:02d}-reflection" for ch in IDS}
    if handoff["kind"] != "private-french-guarded-handoff" or handoff["locale"] != LOCALE \
            or {t["chapter"]: t["jobID"] for t in handoff["tracks"]} != IDS or len(handoff["tracks"]) != 2 \
            or spec["provider"] != ASR_PROVIDER or spec["manifest"]["resources"] != {"device": "gpu", "min_available_gib": 24} \
            or set(spec["assets"]) != ids | {i+"_metadata" for i in ids} \
            or {(s["asset"], s["id"]) for s in spec["payload"]["samples"]} != {(i, i) for i in ids} \
            or len(spec["payload"]["samples"]) != 2 or len(audit["samples"]) != 2 \
            or audit["offline"] is not True or audit["expectedTextProvidedToASR"] is not False:
        raise ValueError("Unexpected French-only blind ASR provenance")
    edition = inventory(args.book, within(args.core_map, [storage], "current core map"),
                        storage)["editions"][LOCALE]
    if handoff["editionSHA256"] != edition["editionSHA256"]:
        raise ValueError("Current edition changed since synthesis")
    items = {i["chapter"]: i for i in edition["items"] if i["chapter"] in IDS and i["mode"] == "interpretation"}
    with TemporaryDirectory(prefix=".fr-local-review-", dir=output.parent) as tmp:
        temp = Path(tmp) / "review"
        temp.mkdir(mode=0o700)
        readings = [reading(storage, temp, t, items[t["chapter"]], audit["samples"], artifact, spec,
                            args.verifier.resolve(strict=True)) for t in handoff["tracks"]]
        report = {"kind": "private-french-guarded-local-review", "blindASRAudit": artifact, "request": request_pin,
                  "listeningAcceptanceEstablished": False, "timelineApproved": False, "readings": readings}
        reader.verify_unchanged()
        write_json(temp / "review.json", report)
        (temp / "listen.html").write_text(player(readings, output), encoding="utf-8")
        temp.rename(output)
    return readings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("storage", "book", "core-map", "handoff", "queue-db", "verifier", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--asr-job", required=True)
    for row in run(parser.parse_args()):
        print(json.dumps({k: row[k] for k in ("chapter", "duration", "strictAlignment", "estimatedWordBoundaries",
                                             "nativeClockError")}, ensure_ascii=False))
