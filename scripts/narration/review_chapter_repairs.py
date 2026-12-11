"""Build a diagnostic chapter splice from same-narrator, double-ASR repairs."""

import argparse
import json
from pathlib import Path
import re
import wave

from independent_qwen_asr import NAS
from package_reading import aligned_cues, canonical_text, file_sha256, verify_source
from reading_second_pass import compare_chunks
from review_independent_asr import CONTROL_FIRST, CONTROL_FULL, control_matches, read_verified, word_differences
from segmented_audio_audit import write_json


def choose_repairs(rows, expected):
    """One choice per target. Never choose a clipped or singly-verified take."""
    if not expected or {row["chunkIndex"] for row in rows} != set(expected):
        raise ValueError("The batch does not cover the exact intended chunk set")
    choices = {}
    for row in rows:
        if row["timedExact"] is True and row["blindExact"] is True \
                and type(row["clippedFraction"]) in (int, float) and row["clippedFraction"] == 0:
            previous = choices.get(row["chunkIndex"])
            if previous is None or row["audioSHA256"] < previous["audioSHA256"]:
                choices[row["chunkIndex"]] = row
    return [choices[i] for i in sorted(choices)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("base-audio", "base-timed", "base-blind", "timed-audit", "second-request",
                "second-result", "report", "assembly-plan"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--target", action="append", type=int)
    args = parser.parse_args()
    if not NAS.is_mount() or any(NAS not in path.resolve().parents for path in vars(args).values()
                                 if isinstance(path, Path)):
        raise ValueError("Mounted NAS inputs and output required")

    def read(path):
        return json.loads(Path(path).read_bytes())

    base_timed = read(args.base_timed)
    base_metadata = args.base_audio.with_suffix(".narration.json")
    base, _ = verify_source(args.base_audio, base_metadata, base_timed)
    blind = read(args.base_blind)
    if base["locale"] != "de-DE" or blind["audioSHA256"] != base_timed["sourceAudioSHA256"] \
            or blind["timedSHA256"] != file_sha256(args.base_timed):
        raise ValueError("The baseline blind report belongs to another reading")
    flagged = {row["index"] for row in blind["chunks"] if row["exact"] is False}
    targets = flagged if args.target is None else set(args.target)
    if not targets <= flagged:
        raise ValueError("Only baseline flagged chunks can enter this batch review")
    request = read(args.second_request)
    second = read_verified(request.get("spec", request), read(args.second_result))
    controls = {name: control_matches(second[name]["text"], expected) for name, expected in
                (("control-full", CONTROL_FULL), ("control-truncated", CONTROL_FIRST))}
    if not all(controls.values()):
        raise ValueError("The blind controls did not pass")
    audit = read(args.timed_audit)
    if audit.get("expectedTextProvidedToASR") is not False:
        raise ValueError("The timed audit must be independent")
    rows, used_ids = [], set()
    for sample in audit["samples"]:
        audio, metadata = Path(sample["audio"]).resolve(), Path(sample["metadata"]).resolve()
        if NAS not in audio.parents or NAS not in metadata.parents:
            raise ValueError("The sample must remain on NAS")
        key = Path(sample["transcriptFile"]).parent.name
        if not re.fullmatch(r"sample[0-9]{2,3}", key) or key in used_ids:
            raise ValueError("Missing or duplicate timed-audit sample")
        used_ids.add(key)
        attempt = read(audio.parent.parent / "request.json")
        payload = attempt["spec"]["payload"]
        index = payload["sourceChunk"]
        if type(index) is not int or index not in targets:
            raise ValueError("Sample is not a targeted baseline chunk")
        expected = base_timed["chunks"][index]["expected"]
        timed = read(args.timed_audit.parent / key / "merged.asr.json")
        meta, _ = verify_source(audio, metadata, timed)
        if sample["audioSHA256"] != timed["sourceAudioSHA256"] \
                or sample["metadataSHA256"] != timed["sourceMetadataSHA256"] \
                or any(meta[k] != base[k] for k in ("locale", "voice", "model", "sampleRate")) \
                or canonical_text([s["text"] for s in meta["segments"]]) != expected \
                or canonical_text([payload["text"]]) != expected:
            raise ValueError("Sample changed locked text, locale, narrator, model or format")
        with wave.open(str(audio), "rb") as wav:
            frames = wav.getnframes()
        blind_result = compare_chunks([{"index": index, "expected": expected, "sourceFrames": [0, frames]}],
                                      {f"chunk-{index:04}": second[key]}, timed["sourceAudioSHA256"])[0]
        try:
            aligned_cues(meta, timed)
            timed_exact, timed_error = True, None
        except ValueError as error:
            timed_exact, timed_error = False, str(error)
        rows.append({"chunkIndex": index, "audio": str(audio), "metadata": str(metadata),
                     "audioSHA256": timed["sourceAudioSHA256"], "metadataSHA256": timed["sourceMetadataSHA256"],
                     "clippedFraction": sample["clippedFraction"], "timedExact": timed_exact,
                     "timedError": timed_error, "timedDifferences": word_differences(expected, sample["transcript"]),
                     "blindExact": blind_result["exact"], "blindDifferences": blind_result["differences"]})
    if used_ids != set(second) - {"control-full", "control-truncated"}:
        raise ValueError("Timed and blind audits did not cover the same sample IDs")
    choices = choose_repairs(rows, targets)
    report = {"schemaVersion": 1, "baseSHA256": base_timed["sourceAudioSHA256"],
              "timedAuditSHA256": file_sha256(args.timed_audit), "secondSHA256": file_sha256(args.second_result),
              "controls": controls, "samples": rows, "selectedChunks": [row["chunkIndex"] for row in choices],
              "perceptualAcceptanceEstablished": False, "readyForApp": False}
    write_json(args.report, report)
    if choices:
        plan = {"schemaVersion": 1, "preserveChunkBoundaries": True,
                "base": {"audio": str(args.base_audio), "metadata": str(base_metadata),
                         "audioSHA256": base_timed["sourceAudioSHA256"],
                         "metadataSHA256": base_timed["sourceMetadataSHA256"]},
                "repairs": [{key: row[key] for key in ("chunkIndex", "audio", "metadata", "audioSHA256",
                                                      "metadataSHA256")} for row in choices],
                "selectionReportSHA256": file_sha256(args.report)}
        write_json(args.assembly_plan, plan)
    print(json.dumps({key: report[key] for key in ("selectedChunks", "readyForApp")}))


if __name__ == "__main__":
    main()
