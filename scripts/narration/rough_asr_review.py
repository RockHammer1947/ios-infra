"""Score existing blind ASR against current narration scripts, without release approval."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from audit_audio import words
from batch_narration_qa import EVIDENCE_ERROR, index_attempts, index_source, source_evidence
from independent_qwen_asr import read_clip
from package_reading import aligned_cues
from production_preflight import inventory, load_json, within
from segmented_audio_audit import write_json


def score(expected, observed):
    a, b = words(expected), words(observed)
    if not a:
        raise ValueError("No reference words")
    matrix = [list(range(len(b) + 1))]
    for i, left in enumerate(a, 1):
        row = [i]
        for j, right in enumerate(b, 1):
            row.append(min(row[-1] + 1, matrix[-1][j] + 1, matrix[-1][j - 1] + (left != right)))
        matrix.append(row)
    i, j = len(a), len(b)
    edits, matches = matrix[i][j], 0
    deletions, streak = [], []
    while i or j:
        if i and j and matrix[i][j] == matrix[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] == b[j - 1]:
                matches += 1
            if streak:
                deletions.append(streak[::-1])
                streak = []
            i, j = i - 1, j - 1
        elif i and matrix[i][j] == matrix[i - 1][j] + 1:
            streak.append(a[i - 1])
            i -= 1
        else:
            j -= 1
    if streak:
        deletions.append(streak[::-1])
    return {"referenceWords": len(a), "editCount": edits, "matchedWords": matches,
            "score": max(0, 1 - edits / len(a)),
            "possibleOmissions": [" ".join(run) for run in deletions[::-1] if len(run) >= 4]}


def summarize(chunks):
    total = sum(row["referenceWords"] for row in chunks)
    errors = sum(row["editCount"] for row in chunks)
    flagged = [row["index"] for row in chunks if 5 * row["editCount"] > row["referenceWords"]
               or not row["matchedWords"] or row["possibleOmissions"]]
    return {"wordErrorRate": errors / total, "score": max(0, 1 - errors / total),
            "readingMeets80": 5 * errors <= total, "roughPass": 5 * errors <= total and not flagged,
            "flaggedChunks": flagged, "chunks": chunks}


def run(source, request, storage, second):
    current = index_source(source)
    # The pilot input may predate an editorial overlay; check the current exact script
    # for each audio candidate instead of excluding the entire pilot batch.
    if set(request["sourceEditions"]) != set(source["editions"]):
        raise ValueError("Pilot and current locales differ")
    attempts = index_attempts(request, {"editions": {locale: {"editionSHA256": digest}
                              for locale, digest in request["sourceEditions"].items()}})
    rows = []
    for key, candidate in sorted(attempts.items()):
        item = current[key]
        row = {"locale": key[0], "chapter": key[1], "mode": key[2], "scriptSHA256": item["scriptSHA256"]}
        rows.append(row)
        try:
            _, paths, metadata, timed, script, pins = source_evidence(candidate, item, storage)
        except EVIDENCE_ERROR as exc:
            row.update(invalidEvidence=str(exc))
            continue
        segments = defaultdict(list)
        for segment in timed["segments"]:
            segments[segment["narrationChunk"]].append(segment["text"])
        row.update(source=pins, timedASR=summarize([
            {"index": chunk["index"], **score(chunk["expected"], " ".join(segments[chunk["index"]]))}
            for chunk in timed["chunks"]]))
        try:
            aligned_cues(metadata, timed, script)
        except EVIDENCE_ERROR as exc:
            row.update(exactCueCoverage=False, cueReason=str(exc))
        else:
            row["exactCueCoverage"] = True
        if key == ("de-DE", 1, "interpretation") and second is not None:
            if second["expectedTextProvidedToASR"] is not False or second["offline"] is not True \
                    or second["language"] != "German":
                raise ValueError("Expected blind offline German second ASR")
            clips = {clip["id"]: clip for clip in second["clips"] if clip["id"].startswith("chunk-")}
            if len(clips) != len(timed["chunks"]):
                raise ValueError("Second ASR chunk coverage differs")
            stats = []
            for chunk in timed["chunks"]:
                i = chunk["index"]
                clip = clips[f"chunk-{i:04d}"]
                first, last = chunk["sourceFrames"]
                if clip["sourceFrames"] != [first, last] or clip["sourceSHA256"] != pins["wav"] \
                        or sha256(read_clip(paths["audio"], first, last)[2]).hexdigest() != clip["pcmSHA256"]:
                    raise ValueError("Second ASR PCM identity differs")
                stats.append({"index": i, **score(chunk["expected"], clip["text"])})
            row["secondASR"] = {"model": second["model"], **summarize(stats)}
    counts = Counter()
    for row in rows:
        if "invalidEvidence" in row:
            counts["invalidEvidence"] += 1
            continue
        counts["validEvidence"] += 1
        for key in ("readingMeets80", "roughPass"):
            counts[key] += row["timedASR"][key]
        counts["exactCueCoverage"] += row["exactCueCoverage"]
    return {"schemaVersion": 1, "kind": "rough-local-asr-review", "scope": len(current),
            "counts": dict(counts), "withoutCandidate": len(current) - len(rows), "readings": rows,
            "readyForApp": False, "timelineApproved": False, "networkWritesPerformed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("book", "core-map", "mount", "storage-root", "request", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    parser.add_argument("--second-asr", type=Path)
    args = parser.parse_args()
    mount = args.mount.resolve(strict=True)
    if not mount.is_mount():
        parser.error("Mounted NAS required")
    storage = within(args.storage_root, [mount], "narration storage")
    report = run(inventory(args.book, args.core_map, storage),
                 load_json(within(args.request, [storage], "pilot input")), storage,
                 load_json(within(args.second_asr, [storage], "second ASR")) if args.second_asr else None)
    write_json(within(args.output, [storage], "rough review report"), report)
    print(report["counts"])


if __name__ == "__main__":
    main()
