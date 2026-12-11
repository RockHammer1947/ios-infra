"""Assemble a same-voice diagnostic WAV without re-encoding unchanged PCM."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import wave

from package_reading import canonical_text, file_sha256
from segmented_audio_audit import load_source, write_json


def pinned_source(spec, root):
    audio, metadata = (Path(spec[key]).resolve(strict=True) for key in ("audio", "metadata"))
    if not all(path.is_relative_to(root) for path in (audio, metadata)):
        raise ValueError("Repair inputs must be stored on the designated volume")
    if file_sha256(audio) != spec["audioSHA256"] or file_sha256(metadata) != spec["metadataSHA256"]:
        raise ValueError("A repair source does not match its pinned hashes")
    data, ranges, params = load_source(audio, metadata, root)
    return audio, data, ranges, params


def assemble(plan, root, output):
    root, output = Path(root).resolve(strict=True), Path(output).resolve()
    if root not in output.parents or output.exists():
        raise ValueError("Use a new candidate directory on the designated volume")
    if type(plan.get("schemaVersion")) is not int or plan["schemaVersion"] != 1:
        raise ValueError("Unsupported repair plan")
    preserve_boundaries = plan.get("preserveChunkBoundaries", False)
    if type(preserve_boundaries) is not bool:
        raise ValueError("preserveChunkBoundaries must be a boolean")
    items = plan["repairs"]
    if not isinstance(items, list) or not items:
        raise ValueError("An explicit repair list is required")
    original, base, ranges, params = pinned_source(plan["base"], root)
    if not isinstance(base.get("model"), str) or not base["model"] or not base["voice"]:
        raise ValueError("An explicit model and narrator are required")
    repairs = {}
    for item in items:
        index = item["chunkIndex"]
        if type(index) is not int or not 0 <= index < len(ranges) or index in repairs:
            raise ValueError("Unique source chunk indices are required")
        audio, data, boundaries, alt_params = pinned_source(item, root)
        if any(data.get(key) != base[key] for key in ("locale", "voice", "model", "sampleRate")) \
                or alt_params[:3] != params[:3]:
            raise ValueError("Repair cannot change locale, model, voice or PCM format")
        if canonical_text([seg["text"] for seg in boundaries]) != canonical_text([ranges[index]["text"]]):
            raise ValueError("Repair cannot change the canonical spoken text")
        repairs[index] = (audio, boundaries, item)

    output.mkdir()
    wav = output / "audio.wav"
    segments, applied = [], []
    output_frame = input_frame = 0
    rate = params.framerate

    with ExitStack() as stack:
        source = stack.enter_context(wave.open(str(original), "rb"))
        dest = stack.enter_context(wave.open(str(wav), "wb"))
        dest.setparams((1, 2, rate, 0, "NONE", "not compressed"))

        def copy_frames(stream, first, last):
            stream.setpos(first)
            while first < last:
                count = min(last - first, 131072)
                pcm = stream.readframes(count)
                if len(pcm) != 2 * count:
                    raise ValueError("A pinned source contains truncated PCM")
                dest.writeframesraw(pcm)
                first += count

        def append_segments(boundaries, offset):
            for segment in boundaries:
                segments.append({"index": len(segments), "text": segment["text"],
                                 "start": (segment["startFrame"] + offset) / rate,
                                 "end": (segment["endFrame"] + offset) / rate})

        for segment in ranges:
            index, first, last = segment["index"], segment["startFrame"], segment["endFrame"]
            copy_frames(source, input_frame, first)
            output_frame += first - input_frame
            if index in repairs:
                audio, boundaries, item = repairs[index]
                start, end = boundaries[0]["startFrame"], boundaries[-1]["endFrame"]
                with wave.open(str(audio), "rb") as alternate:
                    copy_frames(alternate, start, end)
                if preserve_boundaries:
                    append_segments([{"text": segment["text"], "startFrame": start, "endFrame": end}],
                                    output_frame - start)
                else:
                    append_segments(boundaries, output_frame - start)
                applied.append({"chunkIndex": index, "inputFrames": [first, last],
                                "replacementFrames": [start, end],
                                "outputFrames": [output_frame, output_frame + end - start],
                                "replacement": item})
                output_frame += end - start
            else:
                copy_frames(source, first, last)
                append_segments([segment], output_frame - first)
                output_frame += last - first
            input_frame = last
        copy_frames(source, input_frame, params.nframes)
        output_frame += params.nframes - input_frame

    for spec in (plan["base"], *items):
        pinned_source(spec, root)
    if canonical_text([s["text"] for s in ranges]) != canonical_text([s["text"] for s in segments]):
        raise ValueError("Assembled chapter differs from the pinned text")
    meta = {key: base[key] for key in ("schemaVersion", "locale", "voice", "model", "sampleRate")}
    meta.update(duration=output_frame / rate, segments=segments, contentAcceptanceEstablished=False,
                status="assembled-diagnostic-requires-fresh-audit")
    sidecar = output / "audio.narration.json"
    write_json(sidecar, meta)
    load_source(wav, sidecar, root)
    report = {"schemaVersion": 1, "base": plan["base"], "repairs": applied, "sampleRate": rate,
              "preserveChunkBoundaries": preserve_boundaries,
              "duration": meta["duration"], "audio": str(wav), "audioSHA256": file_sha256(wav),
              "metadata": str(sidecar), "metadataSHA256": file_sha256(sidecar),
              "requiresFreshIndependentAudit": True, "readyForApp": False}
    write_json(output / "assembly.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("plan", "mount", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    root = args.mount.resolve(strict=True)
    if not root.is_mount() or (args.plan != Path("/dev/stdin") and root not in args.plan.resolve(strict=True).parents):
        raise ValueError("Mounted NAS plan and output required")
    report = assemble(json.loads(args.plan.read_bytes()), root, args.output)
    print(json.dumps({key: report[key] for key in ("audio", "duration", "readyForApp")}))


if __name__ == "__main__":
    main()
