"""Build a bounded, text-blind second ASR pass on existing French WAVs."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import wave

from french_guarded_audit_handoff import IDS, LOCALE
from package_reading import verify_source
from prepare_preview_second_asr import PROVIDER
from production_preflight import load_json, pin, within
from screen_preview_intelligibility import summarize, tokens
from segmented_audio_audit import write_json


def prepare(storage, review, handoff):
    if review["kind"] != "private-french-guarded-local-review" or handoff["kind"] != "private-french-guarded-handoff" \
            or {r["chapter"] for r in review["readings"]} != set(IDS) or len(review["readings"]) != len(IDS):
        raise ValueError("Use the exact ch08/ch38 blind and handoff records")
    request = {"schema_version": 1, "provider": PROVIDER, "profile": "default",
               "assets": {}, "payload": {"language": "French", "clips": []}}
    evidence = {}
    tracks = {r["chapter"]: r for r in handoff["tracks"]}
    for row in review["readings"]:
        chapter = row["chapter"]
        track = tracks[chapter]
        if track["jobID"] != IDS[chapter] or row["locale"] != LOCALE or row["mode"] != "interpretation":
            raise ValueError("Wrong render or reading")
        label = f"ch{chapter:02d}"
        wav, metadata, timed = [within(p, [storage], label) for p in (
            track["audio"]["path"], track["metadata"]["path"], row["transcript"])]
        if (pin(wav, storage), pin(metadata, storage), pin(timed, storage)["sha256"]) != (
                track["audio"], track["metadata"], row["pins"]["transcript"]):
            raise ValueError("Follow-up sources do not match the previous pass")
        transcript = load_json(timed)
        _, ranges = verify_source(wav, metadata, transcript)
        score = summarize(transcript)
        if score != row["blindASR"]:
            raise ValueError("Lexical review changed")
        request["assets"][label] = str(wav)
        suspect = {x["sourceChunk"] for x in row["alignmentFollowUp"]}
        exact = next(c for c in ranges if c["index"] not in suspect and len(tokens(c["text"])) >= 12)
        wanted = [(f"{label}-control", exact["index"], exact["index"], "control")]
        for flag in score["belowScreenChunks"]:
            i = flag["chunk"]
            wanted += [(f"{label}-chunk-{i+1:02d}", i, i, "low-agreement"),
                       (f"{label}-chunk-{i+1:02d}-context", i, min(i+1, len(ranges)-1), "following-context")]
        wanted += [(f"{label}-long-{p['passage']:02d}", p["passage"]-1, p["passage"]-1, "check-complete-long-sentence")
                   for p in track["longPassages"]]
        with wave.open(os.fspath(wav), "rb") as source:
            rate = source.getframerate()
            for name, i, j, role in wanted:
                first, last = ranges[i]["startFrame"], ranges[j]["endFrame"]
                if not 0 < (last - first) / rate <= 60:
                    raise ValueError("Follow-up clip exceeds safe duration")
                source.setpos(first)
                raw = source.readframes(last - first)
                if len(raw) != 2 * (last - first):
                    raise ValueError("Truncated input")
                request["payload"]["clips"].append({"id": name, "asset": label, "firstFrame": first, "endFrame": last})
                evidence[name] = {"chapter": chapter, "role": role, "sourceFrames": [first, last],
                                  "sourceSHA256": track["audio"]["sha256"], "pcmSHA256": sha256(raw).hexdigest(),
                                  "startSeconds": first / rate,
                                  "expected": " ".join(c["text"] for c in ranges[i:j+1])}
    return request, evidence


def verify(compare_path, evidence):
    from screen_preview_intelligibility import edit_distance
    document = load_json(compare_path)
    if (document["language"], document["offline"], document["expectedTextProvidedToASR"], document["wordTimestamps"]) \
            != ("French", True, False, False) or Path(document["model"]).name != "Qwen3-ASR-0.6B-4bit":
        raise ValueError("Wrong ASR or a non-blind run")
    clips = {row["id"]: row for row in document["clips"]}
    if set(clips) != set(evidence) or len(clips) != len(document["clips"]):
        raise ValueError("Wrong clip list")
    out = []
    for name, ref in evidence.items():
        clip = clips[name]
        if any(clip[f] != ref[f] for f in ("sourceFrames", "sourceSHA256", "pcmSHA256")):
            raise ValueError("Clip source or PCM changed")
        expected = tokens(ref["expected"])
        diffs = edit_distance(expected, tokens(clip["text"]))
        out.append({**ref, "id": name, "transcript": clip["text"], "edits": diffs,
                    "wordAgreement": round(1 - diffs/len(expected), 4)})
    if len([c for c in out if c["role"] == "control" and c["wordAgreement"] >= .8]) != 2:
        raise ValueError("The two blind ASR controls did not clear 80%")
    return {"kind": "private-french-guarded-second-asr", "tracks": out, "confirmedMisreadCount": None,
            "timingApproved": False, "releaseApproved": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--storage", type=Path, required=True)
    p.add_argument("--review", type=Path)
    p.add_argument("--handoff", type=Path)
    p.add_argument("--transcript", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mount NAS first")
    root = within(args.storage, [mount], "French project")
    out = within(args.output, [root], "private follow-up")
    if args.transcript:
        result = verify(within(args.transcript, [root], "blind ASR"),
                        load_json(within(out / "review-only.json", [root], "reference")))
        if (out / "comparison.json").exists():
            raise FileExistsError(out / "comparison.json")
        write_json(out / "comparison.json", result)
    else:
        inputs = prepare(root, load_json(within(args.review, [root], "local review")),
                         load_json(within(args.handoff, [root], "render handoff")))
        out.mkdir(mode=0o700)
        for name, body in zip(("request.json", "review-only.json"), inputs, strict=True):
            write_json(out / name, body)
