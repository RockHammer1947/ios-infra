"""Build and review blind independent German ASR for an entire pinned WAV."""

import argparse
import json
from pathlib import Path

from independent_qwen_asr import NAS
from package_reading import aligned_cues, file_sha256, german_joined_word_conflict, symbols, verify_source
from review_independent_asr import CONTROL_FIRST, CONTROL_FULL, control_matches, read_verified, word_differences
from segmented_audio_audit import write_json


def chunk_id(chunk):
    return f"chunk-{chunk['index']:04}"


def build_request(audio, chunks, template):
    if not 1 <= len(chunks) <= 46:
        raise ValueError("One German reading must fit the 46-clip batch plus two controls")
    controls = [clip for clip in template["payload"]["clips"] if clip["id"] in ("control-full", "control-truncated")]
    if len(controls) != 2 or {clip["id"] for clip in controls} != {"control-full", "control-truncated"} \
            or any(clip["asset"] != "control" for clip in controls):
        raise ValueError("Both controls must refer to the pinned shared calibration source")
    return {"schema_version": 1, "provider": "changdao-de-independent-qwen-asr-24gib-v1", "profile": "default",
            "assets": {"control": template["assets"]["control"], "reading": str(audio)},
            "payload": {"clips": controls + [
                {"id": chunk_id(chunk), "asset": "reading", "firstFrame": chunk["sourceFrames"][0],
                 "endFrame": chunk["sourceFrames"][1]} for chunk in chunks]}}


def compare_chunks(chunks, observed, audio_hash):
    rows = []
    for chunk in chunks:
        row = observed[chunk_id(chunk)]
        if row["sourceSHA256"] != audio_hash or row["sourceFrames"] != chunk["sourceFrames"]:
            raise ValueError("Independent transcript source hash or frames differ from the timed audit")
        same_symbols = symbols(chunk["expected"]) == symbols(row["text"])
        boundary_conflict = same_symbols and german_joined_word_conflict(
            chunk["expected"], [len(symbols(word)) for word in row["text"].split()])
        differences = word_differences(chunk["expected"], row["text"])
        if boundary_conflict:
            differences.append({"expected": chunk["expected"], "heard": row["text"],
                                "reason": "crossed-german-word-boundary"})
        rows.append({"index": chunk["index"], "exact": same_symbols and not boundary_conflict,
                     "differences": differences})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("request", "report"))
    for key in ("audio", "metadata", "timed", "output"):
        parser.add_argument("--" + key, required=True, type=Path)
    for key in ("template", "request", "second"):
        parser.add_argument("--" + key, type=Path)
    args = parser.parse_args()
    if not NAS.is_mount() or any(NAS not in path.resolve().parents for path in vars(args).values()
                                 if isinstance(path, Path)):
        raise ValueError("Mounted NAS evidence and output paths required")

    def read(path):
        return json.loads(path.read_bytes())

    timed = read(args.timed)
    meta, _ = verify_source(args.audio, args.metadata, timed)
    if meta["locale"] != "de-DE":
        raise ValueError("This verifier is calibrated only for German")
    chunks = timed["chunks"]
    if args.action == "request":
        if not args.template:
            parser.error("request needs --template")
        if any(chunk["duration"] > 60 for chunk in chunks):
            raise ValueError("Independent ASR clip exceeds 60 seconds")
        write_json(args.output, build_request(args.audio, chunks, read(args.template)))
        return
    if not args.request or not args.second:
        parser.error("report needs --request and --second")
    request = read(args.request)
    by_id = read_verified(request.get("spec", request), read(args.second))
    controls = {key: control_matches(by_id[key]["text"], expected)
                for key, expected in (("control-full", CONTROL_FULL), ("control-truncated", CONTROL_FIRST))}
    if not all(controls.values()):
        raise ValueError("Blind second-recognizer controls failed")
    rows = compare_chunks(chunks, by_id, timed["sourceAudioSHA256"])
    try:
        aligned_cues(meta, timed)
        timed_coverage = True
    except ValueError:
        timed_coverage = False
    report = {"schemaVersion": 1, "audioSHA256": timed["sourceAudioSHA256"],
              "timedSHA256": file_sha256(args.timed), "secondSHA256": file_sha256(args.second),
              "requestSHA256": file_sha256(args.request), "controls": controls, "timedCoverage": timed_coverage,
              "secondExactChunks": sum(row["exact"] for row in rows), "chunks": rows,
              "perceptualAcceptanceEstablished": False, "readyForApp": False}
    write_json(args.output, report)
    print(json.dumps({k: report[k] for k in ("timedCoverage", "secondExactChunks", "readyForApp")}))


if __name__ == "__main__":
    main()
