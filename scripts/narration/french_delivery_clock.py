"""Replay French chapter 8/38 diagnostic cues on the exact local delivery encoder."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from french_guarded_audit_handoff import IDS
from french_reflection_clock import native
from package_reading import encode_delivery_audio
from production_executor import write_new
from production_preflight import PinnedJSONReader, inventory, pin, verified_pin, within
from scan_private_qa_cue_pauses import ffmpeg_log, quiet_intervals
from verify_listening_pcm_clock import RATE, match_window, pcm


def compare(reference, decoded, segments):
    findings = []
    for i, segment in enumerate(segments, 1):
        length = segment["end"] - segment["start"]
        # Windows inside the source passage, spread across its audio clock.
        windows = []
        for fraction in (.25, .5, .75) if length >= .7 else (.5,):
            focus = segment["start"] + length * fraction
            try:
                match = match_window(reference, decoded, focus)
            except ValueError as exc:
                windows.append({"focus": focus, "diagnostic": str(exc)})
                continue
            windows.append({"focus": focus, **match})
        strong = [w for w in windows if w.get("correlation", 0) >= .95]
        findings.append({"passage": i, "windows": windows, "strongMatches": len(strong),
                         "offsetConfirmedWithin1ms": bool(strong) and all(abs(w["lagSamples"]) <= RATE/1000 for w in strong)})
    return findings


def run(args):
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mount NAS first")
    root = within(args.storage, [mount], "private project")
    qa = within(args.qa, [root], "calibrated French diagnostics")
    target = within(args.output, [root], "new local result")
    if target.exists() or target.is_symlink() or not target.parent.is_dir():
        raise ValueError("Require a fresh destination directory on NAS")
    reader = PinnedJSONReader()
    cal_dir = qa/"guarded-reflection-clock-v2"
    calibration_pin, calibration = reader.read(cal_dir/"report.json", [root])
    intake_pin, intake = reader.read(qa/"timed-asr-intake-replay-v2/report.json", [root])
    _, handoff = reader.read(qa/"guarded-output-handoff-v1/evidence.json", [root])
    edition = inventory(args.book, args.core_map, root)["editions"]["fr-FR"]
    if calibration["kind"] != "private-french-reflection-pcm-calibration" \
            or calibration["releaseApproved"] is not False or intake["diagnostic"] is not True \
            or intake["editionSHA256"] != edition["editionSHA256"] or handoff["editionSHA256"] != edition["editionSHA256"] \
            or any(len(d[key]) != 2 or {r["chapter"] for r in d[key]} != set(IDS)
                   for d, key in ((calibration, "readings"), (intake, "readings"), (handoff, "tracks"))):
        raise ValueError("Only the exact current chapter-8 and chapter-38 diagnostic data is supported")
    receipts = {r["chapter"]: r for r in handoff["tracks"]}
    audits = {r["chapter"]: r for r in intake["readings"]}
    items = {r["chapter"]: r for r in edition["items"] if r["mode"] == "interpretation" and r["chapter"] in IDS}
    verifier = args.verifier.resolve(strict=True)
    with TemporaryDirectory(dir=target.parent, prefix=".fr-aac-clock-") as tmp:
        out = Path(tmp)/"check"
        out.mkdir(mode=0o700)
        report = []
        for row in calibration["readings"]:
            chapter = row["chapter"]
            recorded = receipts[chapter]
            if row["wav"] != recorded["audio"] or recorded["jobID"] != IDS[chapter] \
                    or audits[chapter]["source"]["wav"] != row["wav"]["sha256"] \
                    or audits[chapter]["source"]["metadata"] != recorded["metadata"]["sha256"] \
                    or audits[chapter]["source"]["script"] != items[chapter]["script"]["sha256"]:
                raise ValueError("Both analyses must bind the exact audio source")
            wav = Path(verified_pin(row["wav"], [root], "source WAV")["path"])
            _, metadata = reader.read(recorded["metadata"]["path"], [root], expected=recorded["metadata"])
            name = f"fr-ch{chapter:02d}-reflection"
            cue_path = cal_dir/name/"candidate-diagnostic.cues.json"
            if row["candidate"]["path"] != str(cue_path.relative_to(cal_dir)):
                raise ValueError("Wrong diagnostic cue path")
            cue_pin, cues = reader.read(cue_path, [root], expected={**row["candidate"], "path": str(cue_path)})
            item = items[chapter]
            _, script = reader.read(item["script"]["path"], [root], expected=item["script"])
            if cues["scriptSHA256"] != item["scriptSHA256"] or metadata["duration"] != cues["duration"] \
                    or [s["text"] for s in cues["segments"]] != script["segments"]:
                raise ValueError("Wrong cue text or WAV duration")
            folder = out/name
            folder.mkdir()
            audio = folder/"diagnostic-audio.m4a"
            encoded_duration = encode_delivery_audio(wav, audio, cues["duration"])
            reference, decoded = pcm(wav), pcm(audio)
            if abs(len(decoded) - len(reference)) > 1024:
                raise ValueError("Decoded clocks differ in length by more than one AAC frame")
            if len(metadata["segments"]) != recorded["passages"] \
                    or len(metadata["segments"]) != audits[chapter]["verifiedPCMClips"]:
                raise ValueError("Source passage count differs from the inspected ASR clips")
            comparison = compare(reference, decoded, metadata["segments"])
            sound = quiet_intervals(ffmpeg_log(audio), cues["duration"])
            quiet_path = folder/"quiet.json"
            write_new(quiet_path, [{"start": start, "end": end} for start, end in sound])
            aac = native(verifier, cue_path, item["script"]["path"], audio, quiet_path)
            if (aac["paragraphs"], aac["wordCues"], aac["zeroDurationWordCues"]) != (
                    row["after"]["paragraphs"], row["after"]["wordCues"], row["after"]["zeroDurationWordCues"]):
                raise ValueError("AAC playback and source checks did not use the same cues")
            if row["wav"] != pin(wav, root):
                raise ValueError("Source WAV changed during the experiment")
            encoded_pin = pin(audio, root)
            report.append({"chapter": chapter, "sourceAudio": row["wav"], "cue": cue_pin,
                           "transportAudio": {**encoded_pin, "path": str(audio.relative_to(out))},
                           "ffprobeDuration": encoded_duration, "decodedWAVFrames": len(reference),
                           "decodedAACFrames": len(decoded), "findings": comparison,
                           "sameClockPassages": sum(r["offsetConfirmedWithin1ms"] for r in comparison),
                           "totalPassages": len(comparison), "nativePlaybackCheck": aac,
                           "WAVQuietEarlyCount": len(row["after"]["early"]), "estimatedTiming": True})
        reader.verify_unchanged()
        write_new(out/"report.json", {"kind": "private-french-aac-clock-diagnostic",
                  "calibration": calibration_pin, "asrIntake": intake_pin, "readings": report,
                  "cueChanged": False, "releaseApproved": False, "readyForApp": False})
        out.rename(target)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("storage", "qa", "book", "core-map", "verifier", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    for row in run(parser.parse_args()):
        print(json.dumps({k: row[k] for k in ("chapter", "sameClockPassages", "totalPassages", "ffprobeDuration")}))
