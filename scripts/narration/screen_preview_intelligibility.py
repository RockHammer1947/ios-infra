"""Screen exact private previews using retained local ASR, never grant approval."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import unicodedata

from batch_narration_qa import index_attempts, index_source, key, source_evidence
from production_preflight import inventory, load_json, within


def tokens(value):
    value = unicodedata.normalize("NFC", value).casefold().replace("’", "'")
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", value)


def edit_distance(reference, observed):
    previous = list(range(len(observed) + 1))
    for i, expected in enumerate(reference, 1):
        row = [i]
        for j, heard in enumerate(observed, 1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j - 1] + (expected != heard)))
        previous = row
    return previous[-1]


def summarize(transcript):
    # Use transcript segment text for lexical agreement, not the timed word list
    # (missing word timestamps are a separate alignment fault).
    by_chunk = defaultdict(list)
    for segment in transcript["segments"]:
        by_chunk[segment["narrationChunk"]].append(segment["text"])
    rows, total_words, total_edits = [], 0, 0
    for chunk in transcript["chunks"]:
        expected = chunk["expected"]
        heard = " ".join(by_chunk[chunk["index"]])
        reference, observed = tokens(expected), tokens(heard)
        if not reference:
            raise ValueError("Source chunk has no words")
        words = len(reference)
        edits = edit_distance(reference, observed)
        total_words += words
        total_edits += edits
        if edits * 5 > words:
            rows.append({"chunk": chunk["index"], "startSeconds": chunk["timeOffset"],
                         "expected": expected, "recognized": heard, "referenceWords": words, "wordEdits": edits})
    if not total_words:
        raise ValueError("No transcript chunks")
    return {"referenceWords": total_words, "wordEdits": total_edits,
            "lexicalAgreement": round(max(0, 1 - total_edits / total_words), 4),
            "clearsWholeReadingScreen": total_edits * 5 <= total_words,
            "belowScreenChunks": rows}


def report(source, attempts, preview, storage):
    if preview.get("kind") != "private-listening-qa-only" or preview.get("readyForAppStore") is not False:
        raise ValueError("An exact private preview plan is required")
    items, candidates = index_source(source), index_attempts(attempts, source)
    results, seen = [], set()
    for reading in preview["readings"]:
        k = key(reading)
        if k in seen or k not in candidates or reading["scriptSHA256"] != items[k]["scriptSHA256"]:
            raise ValueError(f"{k}: stale or missing private preview")
        seen.add(k)
        _, _, metadata, transcript, _, pins = source_evidence(candidates[k], items[k], storage)
        if pins != reading["source"]:
            raise ValueError(f"{k}: ASR evidence is from a different take")
        results.append({"locale": k[0], "chapter": k[1], "mode": k[2], "source": pins,
                        "scriptSHA256": reading["scriptSHA256"], "voice": metadata["voice"],
                        **summarize(transcript)})
    if not results:
        raise ValueError("No private previews")
    return {"schemaVersion": 1, "kind": "private-preview-local-asr-word-screen",
            "threshold": 0.8, "method": "one retained independent ASR per exact WAV; per-chunk word edit distance",
            "readings": results, "confirmedMisreadCount": None, "timingAccepted": False,
            "contentAccepted": False, "readyForApp": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "core-map", "storage-root", "mount", "attempts", "preview", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    mount = args.mount.resolve(strict=True)
    if not mount.is_mount():
        raise ValueError("Mounted NAS required")
    storage = within(args.storage_root, [mount], "narration storage")
    output = within(args.output, [storage], "screen output")
    result = report(inventory(args.book, args.core_map, storage),
                    load_json(within(args.attempts, [storage], "ASR attempts")),
                    load_json(within(args.preview, [storage], "private plan")), storage)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"readings": len(result["readings"]),
                      "clearedScreen": sum(r["clearsWholeReadingScreen"] for r in result["readings"]),
                      "flaggedChunks": sum(len(r["belowScreenChunks"]) for r in result["readings"])}))


if __name__ == "__main__":
    main()
