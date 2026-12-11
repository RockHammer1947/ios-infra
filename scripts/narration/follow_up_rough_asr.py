"""Prepare only flagged clips for offline blind ASR; verify and compare returned PCM."""

import argparse
from collections import defaultdict
from pathlib import Path

from batch_narration_qa import alignment_follow_up, index_source, source_evidence
from independent_qwen_asr import NAS
from package_reading import aligned_cues, file_sha256, symbols, verify_source
from production_preflight import inventory, load_json, within
from review_independent_asr import CONTROL_FIRST, CONTROL_FULL, control_matches, read_verified, word_differences
from rough_asr_review import score
from segmented_audio_audit import write_json


PROVIDER = "changdao-multilingual-independent-qwen-asr-24gib-v1"
LANG = {"de-DE": "German", "fr-FR": "French", "pt-PT": "Portuguese"}
PRIORITY = ("de-DE", 1, "interpretation")


def key(row):
    return row["locale"], row["chapter"], row["mode"]


def prepare(report, pilot, root):
    readings = {key(row): row for row in pilot["readings"]}
    specs = {}
    evidence = defaultdict(dict)
    for row in report["readings"]:
        reading = key(row)
        if reading == PRIORITY or not row.get("timedASR") or row["timedASR"]["roughPass"]:
            continue
        source = readings[reading]
        paths = {role: within(source[role], [root], role) for role in ("audio", "metadata", "transcript")}
        if any(file_sha256(paths[role]) != row["source"][pin]
               for role, pin in (("audio", "wav"), ("metadata", "metadata"), ("transcript", "transcript"))):
            raise ValueError("Source file differs from the rough ASR report")
        transcript = load_json(paths["transcript"])
        verify_source(paths["audio"], paths["metadata"], transcript)
        locale, chapter, mode = reading
        language = LANG[locale]
        spec = specs.setdefault(language, {"schema_version": 1, "provider": PROVIDER,
                               "assets": {}, "payload": {"language": language, "clips": []}})
        name = f"{locale}-ch{chapter:02d}-{mode}"
        spec["assets"][name] = str(paths["audio"])
        flags = set(row["timedASR"]["flaggedChunks"])
        controls = [c for c in transcript["chunks"] if c["index"] not in flags
                    and 7 <= len(c["expected"].split()) <= 20
                    and symbols(c["expected"]) == symbols(c["transcript"])]
        if not controls:
            raise ValueError(f"Expected a concordant blind check for {name}")
        control = controls[0]["index"]
        for i in sorted(flags | {control}):
            c = transcript["chunks"][i]
            if c["index"] != i:
                raise ValueError("Unexpected chunk order")
            first, last = c["sourceFrames"]
            clip_id = f"{name}-{i:04d}"
            spec["payload"]["clips"].append({"id": clip_id, "asset": name, "firstFrame": first, "endFrame": last})
            evidence[language][clip_id] = {"reading": reading, "chunk": i, "control": i == control,
                                           "sourceSHA256": row["source"]["wav"],
                                           "expected": c["expected"], "whisper": c["transcript"]}
    batch = {"schema_version": 1, "jobs": [{"title": f"Chang Dao · {language} flagged narration / local blind ASR",
             "request": spec} for language, spec in specs.items()]}
    return batch, evidence


def compare(batch, evidence, result_paths):
    results = {}
    for job in batch["jobs"]:
        spec = job["request"]
        language = spec["payload"]["language"]
        output_path = result_paths[language]
        output = load_json(output_path)
        verified = read_verified(spec, output, language)
        rows = []
        for clip_id, context in evidence[language].items():
            heard = verified[clip_id]
            if heard["sourceSHA256"] != context["sourceSHA256"]:
                raise ValueError("Transcript differs from the rough-review audio")
            expected = context["expected"]
            rows.append({**context, "clip": clip_id, "qwen": heard["text"],
                         "sourceFrames": heard["sourceFrames"], "pcmSHA256": heard["pcmSHA256"],
                         "whisperDifferences": word_differences(expected, context["whisper"]),
                         "qwenDifferences": word_differences(expected, heard["text"]),
                         "qwenScore": score(expected, heard["text"])["score"]})
        results[language] = {"output": str(output_path), "outputSHA256": file_sha256(output_path),
                             "rows": rows}
    return {"kind": "rough-asr-second-engine-evidence", "schemaVersion": 1, "languages": results,
            "confirmedMisreadsEstablished": False, "timelineApproved": False, "readyForApp": False}


def priority_and_timeline(report, pilot, source, priority_request_path, priority_result_path, root):
    """Recheck timing independently; never replace timestamped words with blind ASR."""
    readings = {key(row): row for row in pilot["readings"]}
    indexed = index_source(source)
    priority_request, priority_result = load_json(priority_request_path), load_json(priority_result_path)
    clips = read_verified(priority_request, priority_result)
    controls = {name: control_matches(clips[name]["text"], expected) for name, expected in
                (("control-full", CONTROL_FULL), ("control-truncated", CONTROL_FIRST))}
    if not all(controls.values()):
        raise ValueError("German first-chapter controls did not pass")
    timelines = []
    priority = None
    for row in report["readings"]:
        if not row.get("timedASR") or row["timedASR"]["roughPass"]:
            continue
        reading = key(row)
        _, _, metadata, timed, script, pins = source_evidence(readings[reading], indexed[reading], root)
        if pins != row["source"]:
            raise ValueError("Timing audit no longer matches the rough-review inputs")
        result = {"reading": reading, "source": pins, "scriptSHA256": script["scriptSHA256"]}
        try:
            aligned_cues(metadata, timed, script)
        except ValueError as exc:
            result.update(exactCueCoverage=False, reason=str(exc),
                          flaggedChunks=alignment_follow_up(metadata, timed))
        else:
            result.update(exactCueCoverage=True)
        timelines.append(result)
        if reading == PRIORITY:
            chunks = []
            if len(clips) != len(timed["chunks"]) + len(controls):
                raise ValueError("German first-chapter second ASR has unexpected coverage")
            for chunk in timed["chunks"]:
                i = chunk["index"]
                clip = clips[f"chunk-{i:04d}"]
                if clip["sourceSHA256"] != pins["wav"] or clip["sourceFrames"] != chunk["sourceFrames"]:
                    raise ValueError("German first-chapter second ASR refers to different audio")
                expected = chunk["expected"]
                chunks.append({"index": i, "expected": expected, "whisper": chunk["transcript"],
                               "qwen": clip["text"], "sourceFrames": clip["sourceFrames"],
                               "pcmSHA256": clip["pcmSHA256"],
                               "whisperDifferences": word_differences(expected, chunk["transcript"]),
                               "qwenDifferences": word_differences(expected, clip["text"])})
            priority = {"source": pins, "controls": controls, "verifiedClipCount": len(chunks), "chunks": chunks,
                        "output": str(priority_result_path), "outputSHA256": file_sha256(priority_result_path)}
    if priority is None:
        raise ValueError("Missing German first-chapter evidence")
    return {"priorityGermanChapterOneReflection": priority, "timelineRechecks": timelines}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "compare"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--result", action="append", default=[])
    for field in ("book", "core-map", "priority-request", "priority-result"):
        parser.add_argument("--" + field, type=Path)
    args = parser.parse_args()
    if not NAS.is_mount():
        parser.error("Mounted NAS required")
    root = within(args.root, [NAS], "QA root")
    report = load_json(within(args.report, [root], "rough report"))
    pilot = load_json(within(args.pilot, [root], "pilot input"))
    batch, evidence = prepare(report, pilot, root)
    if args.action == "prepare":
        result = batch
    else:
        if not all((args.book, args.core_map, args.priority_request, args.priority_result)):
            parser.error("compare requires --book, --core-map, --priority-request and --priority-result")
        result_paths = {language: within(path, [root], "blind ASR result")
                        for language, path in (arg.split("=", 1) for arg in args.result)}
        result = compare(batch, evidence, result_paths)
        result.update(priority_and_timeline(report, pilot, inventory(args.book, args.core_map, root),
                      within(args.priority_request, [root], "German priority request"),
                      within(args.priority_result, [root], "German priority result"), root))
    write_json(within(args.output, [root], "QA output"), result)


if __name__ == "__main__":
    main()
