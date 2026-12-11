"""Compare a blinded second recognizer with the original chunk audit.

This creates evidence about words only, never timelines or publication approval.
"""

import argparse
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re

from independent_qwen_asr import NAS, read_clip
from package_reading import symbols
from production_preflight import load_json, within


CONTROL_FIRST = "Die Bibliothek schließt heute um sechs Uhr."
CONTROL_FULL = CONTROL_FIRST + " Am Eingang steht ein kleiner Tisch mit einer Lampe."


def control_matches(text, expected):
    # The single known number in the controls can be written as a digit.
    # Do not apply this or any name aliases to the production narration.
    return symbols(re.sub(r"\b6\b", "sechs", text)) == symbols(expected)


def word_differences(expected, heard):
    def tokens(text):
        return [s for word in text.split() if (s := symbols(word))]
    a, b = tokens(expected), tokens(heard)
    if "".join(a) == "".join(b):
        return []
    return [{"expected": " ".join(a[i:j]), "heard": " ".join(b[k:l])}
            for op, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
            if op != "equal"]


def read_verified(request, output, language="German"):
    if output.get("offline") is not True or output.get("expectedTextProvidedToASR") is not False \
            or output.get("wordTimestamps") is not False or output.get("language") != language:
        raise ValueError(f"Expected offline blind {language} transcription without a timeline")
    clips = output["clips"]
    by_id = {row["id"]: row for row in clips}
    expected = {clip["id"]: clip for clip in request["payload"]["clips"]}
    if len(by_id) != len(clips) or set(by_id) != set(expected):
        raise ValueError("Unexpected or duplicated independent transcript")
    hashes = {}
    for name, clip in expected.items():
        audio = within(request["assets"][clip["asset"]], [NAS], "audio")
        if audio not in hashes:
            with audio.open("rb") as file:
                hashes[audio] = hashlib.file_digest(file, "sha256").hexdigest()
        first = clip.get("firstFrame", 0)
        rate, last, pcm = read_clip(audio, first, clip.get("endFrame"))
        row = by_id[name]
        if row["sourceFrames"] != [first, last] or row["sourceSHA256"] != hashes[audio] \
                or row["pcmSHA256"] != hashlib.sha256(pcm).hexdigest() \
                or abs(row["duration"] - (last-first)/rate) > 1e-8:
            raise ValueError("Independent transcript is not bound to the pinned PCM")
    return by_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("request", "transcripts", "original-audit", "repair-review", "output"):
        parser.add_argument("--" + key, required=True, type=Path)
    args = parser.parse_args()
    if not NAS.is_mount():
        raise ValueError("Mounted NAS required")
    for path in vars(args).values():
        within(path, [NAS], "independent review artifact")
    request = load_json(args.request)
    by_id = read_verified(request, load_json(args.transcripts))
    controls = {key: {"transcript": by_id[key]["text"],
                      "matches": control_matches(by_id[key]["text"], expected)}
                for key, expected in (("control-full", CONTROL_FULL),
                                      ("control-truncated", CONTROL_FIRST))}
    controls_passed = all(x["matches"] for x in controls.values())
    prior = load_json(args.original_audit)
    if prior.get("expectedTextProvidedToASR") is not False:
        raise ValueError("Prior audit used expected text")
    original = next(row for row in prior["samples"] if row["audio"] == request["assets"]["baseline"])
    merged = load_json(within(original["transcriptFile"], [NAS], "original Whisper transcript"))
    unresolved = [row for row in load_json(args.repair_review)["chunks"]
                  if not row["exactSpokenSymbols"]]
    rows = []
    for row in unresolved:
        index = row["sourceChunk"]
        chunk = merged["chunks"][index]
        expected = chunk["expected"]
        base, alt = by_id[f"original-{index:02d}"], by_id[f"variant-{index:02d}"]
        if (base["sourceFrames"] != chunk["sourceFrames"] or base["sourceSHA256"] != original["audioSHA256"]
                or alt["sourceSHA256"] != row["sha256"]):
            raise ValueError("Comparison points at a different original or replacement")
        rows.append({"sourceChunk": index, "original": word_differences(expected, base["text"]),
                     "variant": word_differences(expected, alt["text"]),
                     "originalWhisper": word_differences(expected, chunk["transcript"]),
                     "variantWhisper": row["nonidenticalWords"]})
    exact = sum(not row["original"] or not row["variant"] for row in rows) if controls_passed else 0
    report = {"schemaVersion": 1, "controls": controls, "controlsPassed": controls_passed,
              "comparedChunks": len(rows), "exactSecondRecognizer": exact,
              "transcripts": str(args.transcripts), "chunks": rows,
              "timelineApproved": False, "perceptualAcceptanceEstablished": False, "readyForApp": False}
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, ensure_ascii=False)
    print(json.dumps({"controlsPassed": controls_passed, "comparedChunks": len(rows),
                      "exactSecondRecognizer": exact, "report": str(args.output)}))


if __name__ == "__main__":
    main()
