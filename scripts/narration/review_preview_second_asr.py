"""Read back blind local ASR, accepting evidence only for the exact PCM clips."""

import argparse
import json
from pathlib import Path

from package_reading import file_sha256
from production_preflight import load_json, within
from screen_preview_intelligibility import edit_distance, tokens


def heading_prefix(heading, words):
    prefix = ""
    for word in words:
        prefix += word
        if len(prefix) >= len(heading):
            return prefix == heading
    return False


def review(expected, transcripts):
    rows = {}
    for doc in transcripts:
        if doc.get("schemaVersion") != 1 or doc.get("offline") is not True \
                or doc.get("expectedTextProvidedToASR") is not False \
                or Path(doc.get("model", "")).name != "Qwen3-ASR-0.6B-4bit":
            raise ValueError("Expected blind offline Qwen second-engine evidence")
        for item in doc["clips"]:
            identifier = item["id"]
            if identifier in rows or identifier not in expected:
                raise ValueError("Unexpected or duplicate second-engine clip")
            reference = expected[identifier]
            for field in ("sourceSHA256", "sourceFrames", "pcmSHA256"):
                if reference[field] != item[field]:
                    raise ValueError(f"{identifier}: blind result does not identify the exact PCM")
            words, heard = tokens(reference["expected"]), tokens(item["text"])
            edits = edit_distance(words, heard)
            rows[identifier] = {**reference, "secondASR": item["text"], "wordEdits": edits,
                                "referenceWords": len(words), "textMatches": words == heard,
                                "charactersMatchWithoutSpaces": "".join(words) == "".join(heard)}
            if "expectedHeading" in reference:
                heading = "".join(tokens(reference["expectedHeading"]))
                if reference["role"] != "heading-context" or not heading or not heading_prefix(heading, words):
                    raise ValueError("Invalid heading reference")
                rows[identifier]["contextStartsWithExpectedHeading"] = heading_prefix(heading, heard)
    if set(rows) != set(expected):
        raise ValueError("Missing second-engine clip")
    controls = {row["locale"]: row["wordEdits"] * 5 <= row["referenceWords"]
                for row in rows.values() if row["role"] == "control"}
    for identifier, row in rows.items():
        if row["role"] != "heading":
            continue
        context = rows.get(identifier + "-context")
        row["contextStartsWithExpectedHeading"] = (
            tokens(context["secondASR"])[:row["referenceWords"]] == tokens(row["expected"])) if context else None
        if not controls[row["locale"]]:
            row["diagnostic"] = "second-engine-control-below-screen"
        elif row["charactersMatchWithoutSpaces"]:
            row["diagnostic"] = "second-engine-supports-source-text"
        elif row["contextStartsWithExpectedHeading"]:
            row["diagnostic"] = "second-engine-context-supports-source-text"
        else:
            row["diagnostic"] = "unresolved-not-confirmed-misread"
    return {"schemaVersion": 1, "kind": "private-preview-blind-local-asr-followup", "controlsAtOrAbove80": controls,
            "clips": rows, "confirmedMisreadCount": None, "timingAccepted": False, "readyForApp": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--storage-root", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--transcript", type=Path, required=True, action="append")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mounted NAS required")
    storage = within(args.storage_root, [mount], "narration storage")
    reference = within(args.reference, [storage], "review reference")
    paths = [within(p, [storage], "blind transcript") for p in args.transcript]
    output = within(args.output, [storage], "review report")
    report = review(load_json(reference), [load_json(p) for p in paths])
    report["inputSHA256"] = {str(p): file_sha256(p) for p in [reference, *paths]}
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    for identifier, row in report["clips"].items():
        if row["role"] == "heading":
            print(f"{identifier}: {row['diagnostic']}")


if __name__ == "__main__":
    main()
