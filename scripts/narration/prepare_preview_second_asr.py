"""Prepare text-blind second-engine inputs for the exact preview screen flags."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import wave

from batch_narration_qa import key
from package_reading import file_sha256, verify_source
from production_preflight import load_json, within
from screen_preview_intelligibility import tokens


PROVIDER = "changdao-multilingual-independent-qwen-asr-24gib-v1"
LANGUAGES = {"de-DE": "German", "fr-FR": "French", "pt-PT": "Portuguese"}


def prepare(screen, attempts, storage, *, followup=None):
    if screen.get("kind") != "private-preview-local-asr-word-screen" or screen.get("readyForApp") is not False:
        raise ValueError("Require the exact private ASR screen")
    rows = {key(row): row for row in attempts["readings"]}
    unresolved = None
    if followup is not None:
        if followup.get("kind") != "private-preview-blind-local-asr-followup" or followup.get("readyForApp") is not False:
            raise ValueError("Require the previous verified blind review")
        unresolved = {identifier: row for identifier, row in followup["clips"].items()
                      if row.get("diagnostic") == "unresolved-not-confirmed-misread"}
        if not unresolved:
            raise ValueError("No unresolved headings to follow up")
    selected = set()
    jobs, review = {}, {}
    for reading in screen["readings"]:
        locale, chapter, mode = k = key(reading)
        asset = f"ch{chapter:02d}-{mode}"
        flags = [(f"{locale}-{asset}-{flag['chunk']:02d}", flag) for flag in reading["belowScreenChunks"]]
        if unresolved is not None:
            flags = [(identifier, flag) for identifier, flag in flags if identifier in unresolved]
        if not flags:
            continue
        candidate = rows[k]
        paths = {field: within(candidate[field], [storage], field) for field in ("audio", "metadata", "transcript")}
        timed = load_json(paths["transcript"])
        metadata, ranges = verify_source(paths["audio"], paths["metadata"], timed)
        if metadata["locale"] != locale or {"wav": timed["sourceAudioSHA256"],
                "metadata": timed["sourceMetadataSHA256"], "transcript": file_sha256(paths["transcript"])} \
                != {field: reading["source"][field] for field in ("wav", "metadata", "transcript")}:
            raise ValueError(f"{k}: second-engine input is from a different take")
        job = jobs.setdefault(locale, {"schema_version": 1, "provider": PROVIDER, "profile": "default",
                                     "assets": {}, "payload": {"language": LANGUAGES[locale], "clips": []}})
        spoken = defaultdict(list)
        for segment in timed["segments"]:
            spoken[segment["narrationChunk"]].append(segment["text"])
        job["assets"][asset] = str(paths["audio"])

        def add(first, last, identifier, reference, role):
            with wave.open(str(paths["audio"]), "rb") as stream:
                rate = stream.getframerate()
                stream.setpos(first)
                pcm = stream.readframes(last - first)
                if len(pcm) != 2 * (last - first) or not 0.1 <= (last - first) / rate <= 60:
                    raise ValueError("Invalid blind clip")
            job["payload"]["clips"].append({"id": identifier, "asset": asset, "firstFrame": first, "endFrame": last})
            review[identifier] = {"locale": locale, "chapter": chapter, "mode": mode, "expected": reference,
                                  "role": role, "sourceSHA256": reading["source"]["wav"],
                                  "sourceFrames": [first, last], "pcmSHA256": sha256(pcm).hexdigest()}

        if unresolved is None and not any(row["locale"] == locale and row["role"] == "control" for row in review.values()):
            control = next(chunk for chunk in ranges if len(tokens(chunk["text"])) >= 8
                           and tokens(chunk["text"]) == tokens(" ".join(spoken[chunk["index"]])))
            add(control["startFrame"], control["endFrame"], f"{locale}-control", control["text"], "control")
        for identifier, flag in flags:
            index = flag["chunk"]
            chunk = ranges[index]
            if chunk["text"] != flag["expected"]:
                raise ValueError(f"{k}: the flagged chunk moved")
            if unresolved is not None:
                previous = unresolved[identifier]
                if previous.get("role") != "heading" or previous.get("sourceSHA256") != reading["source"]["wav"] \
                        or previous.get("sourceFrames") != [chunk["startFrame"], chunk["endFrame"]] \
                        or previous.get("expected") != chunk["text"] or index + 1 >= len(ranges):
                    raise ValueError(f"{identifier}: previous evidence or context does not match")
                following = ranges[index + 1]
                add(chunk["startFrame"], following["endFrame"], identifier + "-context",
                    f"{chunk['text']} {following['text']}", "heading-context")
                review[identifier + "-context"]["expectedHeading"] = chunk["text"]
                selected.add(identifier)
                continue
            add(chunk["startFrame"], chunk["endFrame"], identifier, chunk["text"], "heading")
            if locale == "pt-PT" and chunk["text"] == "No dia a dia" and index + 1 < len(ranges):
                following = ranges[index + 1]
                add(chunk["startFrame"], following["endFrame"], identifier + "-context",
                    f"{chunk['text']} {following['text']}", "heading-context")
    if unresolved is not None and selected != set(unresolved):
        raise ValueError("Could not map all unresolved headings to their exact source")
    return {"schema_version": 1, "jobs": [
        {"title": f"Chang Dao private QA · {locale} heading ASR", "request": job} for locale, job in jobs.items()]}, review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("screen", "attempts", "storage-root", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    parser.add_argument("--follow-up", type=Path)
    args = parser.parse_args()
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    storage = within(args.storage_root, [Path("/Volumes/local")], "narration storage")
    output = within(args.output, [storage], "diagnostic output")
    batch, review = prepare(load_json(within(args.screen, [storage], "ASR screen")),
                            load_json(within(args.attempts, [storage], "ASR attempts")), storage,
                            followup=load_json(within(args.follow_up, [storage], "previous review"))
                            if args.follow_up else None)
    output.mkdir(exist_ok=False)
    for filename, value in (("batch.json", batch), ("review-only.json", review)):
        with (output / filename).open("x", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
    print(json.dumps({"jobs": len(batch["jobs"]), "clips": len(review)}))


if __name__ == "__main__":
    main()
