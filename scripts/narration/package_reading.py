#!/usr/bin/env python3
"""Build an auditable AAC/cue/chunk-contract specimen on the mounted NAS.

This command deliberately produces diagnostic specimens only. Publication still
requires approved text, calibrated listening review and a complete book catalog.
"""

import argparse
from bisect import bisect_right
import hashlib
import json
import math
import numbers
import os
from pathlib import Path
import re
import subprocess
import unicodedata
import wave

from segmented_audio_audit import chunk_ranges


def canonical_text(lines):
    return " ".join(" ".join(lines).split())


def symbols(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def german_joined_word_conflict(expected_text, word_lengths):
    """Reject a token that straddles a source space and starts/ends inside a word.

    An ASR split wholly inside one source word ("Nicht sein") stays valid,
    while "nichts einlesen" must not match "Nichtsein lesen".
    """
    boundaries = [0]
    for part in expected_text.split():
        if length := len(symbols(part)):
            boundaries.append(boundaries[-1] + length)
    boundary_set = set(boundaries)
    cursor = 0
    for count in word_lengths:
        end = cursor + count
        next_boundary = bisect_right(boundaries, cursor)
        if next_boundary < len(boundaries) and boundaries[next_boundary] < end \
                and (cursor not in boundary_set or end not in boundary_set):
            return True
        cursor = end
    return False


def finite_number(value):
    return isinstance(value, numbers.Real) and not isinstance(value, bool) and math.isfinite(value)


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while block := stream.read(1_048_576):
            digest.update(block)
    return digest.hexdigest()


def checked_timing(item, duration):
    start, end = item.get("start"), item.get("end")
    if not finite_number(start) or not finite_number(end) or start < 0 or end < start or end > duration + 0.05:
        raise ValueError("Invalid or non-finite narration timing")
    return float(start), float(end)


def verify_source(audio, metadata_path, transcript):
    """Bind independent timestamps to the exact PCM source before making cues."""
    if not isinstance(transcript, dict) or transcript.get("expectedTextProvidedToASR") is not False \
            or transcript.get("timestampMethod") != "exact-source-frame-offset-only":
        raise ValueError("Independent source-chunk ASR with explicit timestamp provenance is required")
    if transcript.get("sourceAudioSHA256") != file_sha256(audio) \
            or transcript.get("sourceMetadataSHA256") != file_sha256(metadata_path):
        raise ValueError("ASR source audio or metadata hash does not match")
    metadata = json.loads(Path(metadata_path).read_bytes())
    if not isinstance(metadata, dict) or type(metadata.get("schemaVersion")) is not int or metadata["schemaVersion"] != 1 \
            or not all(isinstance(metadata.get(key), str) and metadata[key].strip() for key in ("locale", "voice")) \
            or transcript.get("language") != metadata["locale"].split("-")[0]:
        raise ValueError("Narration schema, voice or ASR language does not match")
    with wave.open(str(audio), "rb") as stream:
        frames, rate = stream.getnframes(), stream.getframerate()
    if type(metadata.get("sampleRate")) is not int or metadata["sampleRate"] != rate:
        raise ValueError("Narration sample rate does not match the source WAV")
    ranges = chunk_ranges(metadata, frames, rate)
    chunks = transcript.get("chunks")
    if not isinstance(chunks, list) or len(chunks) != len(ranges):
        raise ValueError("Every source chunk needs pinned independent ASR")
    for expected, actual in zip(ranges, chunks):
        source_frames = actual.get("sourceFrames")
        if type(actual.get("index")) is not int or actual["index"] != expected["index"] \
                or not isinstance(source_frames, list) or not all(type(value) is int for value in source_frames) \
                or source_frames != [expected["startFrame"], expected["endFrame"]] \
                or actual.get("expected") != expected["text"] \
                or not finite_number(actual.get("timeOffset")) or not finite_number(actual.get("duration")) \
                or abs(actual["timeOffset"] - expected["start"]) > 0.5 / rate \
                or abs(actual["duration"] - expected["duration"]) > 0.5 / rate:
            raise ValueError("ASR chunk identity or source-frame range does not match")
    segments = transcript.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ValueError("Source-chunk ASR has no timed segments")
    seen = set()
    for segment in segments:
        index = segment.get("narrationChunk")
        if type(index) is not int or not 0 <= index < len(ranges) or not isinstance(segment.get("words"), list):
            raise ValueError("ASR segment has no valid source-chunk identity")
        chunk = ranges[index]
        seen.add(index)
        for item in [segment] + segment["words"]:
            start, end = checked_timing(item, metadata["duration"])
            if start < chunk["start"] - 0.05 or end > chunk["start"] + chunk["duration"] + 0.05:
                raise ValueError("ASR word or segment timing falls outside its pinned source chunk")
    if seen != set(range(len(ranges))):
        raise ValueError("ASR is missing one or more source chunks")
    return metadata, ranges


GERMAN_THOUSANDS = ("", "eintausend", "zweitausend", "dreitausend", "viertausend", "fünftausend",
                    "sechstausend", "siebentausend", "achttausend", "neuntausend")


def german_thousands_span(observed, expected, locations, source, cursor):
    """Accept exact thousands notation, not arbitrary number or word substitutions."""
    numeral = re.fullmatch(r"([1-9])\.?000[,!?;:]?", observed.strip())
    if not numeral:
        return None
    spelling = GERMAN_THOUSANDS[int(numeral[1])]
    if not expected.startswith(spelling, cursor):
        return None
    first, last = locations[cursor], locations[cursor + len(spelling) - 1]
    if first[0] != last[0]:
        return None
    text = source[first[0]]["text"]
    begin, end = first[1], last[1] + 1
    if text[begin:end].casefold() != spelling:
        return None
    if begin and not (text[begin - 1].isspace() or text[begin - 1] in "(\"„»«‘‚"):
        return None
    if end < len(text) and not (text[end].isspace() or text[end] in ".,!?;:)\"“»«’"):
        return None
    return len(spelling), {"kind": "exact-german-thousands-notation", "observed": observed,
                           "sourceText": text[begin:end], "segmentIndex": first[0],
                           "utf16Offset": first[2], "utf16Length": last[2] + last[3] - first[2]}


FRENCH_CARDINALS = {"2": "deux", "3": "trois", "4": "quatre", "5": "cinq", "6": "six", "7": "sept",
                    "8": "huit", "9": "neuf"}


def french_cardinal_span(observed, expected, locations, source, cursor):
    # Single, unambiguous cardinal, not a sign, decimal, compound or ordinal.
    match = re.fullmatch(r"([2-9])[,!?;:]?", observed.strip())
    if not match:
        return None
    spelling = FRENCH_CARDINALS[match[1]]
    if not expected.startswith(spelling, cursor):
        return None
    first, last = locations[cursor], locations[cursor + len(spelling) - 1]
    if first[0] != last[0]:
        return None
    text = source[first[0]]["text"]
    begin, end = first[1], last[1] + 1
    if text[begin:end].casefold() != spelling:
        return None
    if begin and not (text[begin-1].isspace() or text[begin-1] in '«“"('):
        return None
    if end < len(text) and not (text[end].isspace() or text[end] in '.,!?;:»”")'):
        return None
    # Reject compounds written with spaces, e.g. « sept cent » or « vingt et sept ».
    numeric_neighbors = set(FRENCH_CARDINALS.values()) | {
        "un", "une", "dix", "onze", "douze", "seize", "vingt", "vingts", "trente", "quarante",
        "cinquante", "soixante", "cent", "cents", "mille", "million", "millions",
        "milliard", "milliards", "virgule", "moins", "plus", "et",
    }
    left = re.search(r"([^\W\d_]+)\s+$", text[:begin])
    right = re.match(r"\s+([^\W\d_]+)", text[end:])
    if re.match(r"\s+[+\-−]?\d", text[end:]) or re.search(r"[+\-−]?\d\s+$", text[:begin]):
        return None
    if any(m and m[1].casefold() in numeric_neighbors for m in (left, right)):
        return None
    return len(spelling), {"kind": "exact-french-cardinal-notation", "observed": observed,
                           "sourceText": text[begin:end], "segmentIndex": first[0],
                           "utf16Offset": first[2], "utf16Length": last[2] + last[3] - first[2]}


def aligned_cues(metadata, transcript, script=None, *, alignment_observations=None):
    if not isinstance(metadata, dict) or not finite_number(metadata.get("duration")) or metadata["duration"] <= 0:
        raise ValueError("A positive finite narration duration is required")
    source = metadata.get("segments")
    if not isinstance(source, list) or not source:
        raise ValueError("Nonempty narration source segments are required")
    for segment in source:
        if not isinstance(segment, dict) or not isinstance(segment.get("text"), str) or not segment["text"].strip():
            raise ValueError("Narration source text is missing")
        start, end = checked_timing(segment, metadata["duration"])
        if end <= start:
            raise ValueError("A source chunk must have positive duration")
    if script is not None:
        source_text = canonical_text([segment["text"] for segment in source])
        if script.get("schemaVersion") != 1 or canonical_text(script["lines"]) != source_text \
                or canonical_text(script["segments"]) != source_text \
                or script["scriptSHA256"] != hashlib.sha256(source_text.encode()).hexdigest():
            raise ValueError("App speech script and synthesized text differ")
        source = [{"text": text, "start": 0, "end": metadata["duration"]} for text in script["segments"]]
    expected, locations = [], []
    for index, segment in enumerate(source):
        text = segment["text"]
        if text != unicodedata.normalize("NFC", text):
            raise ValueError("Narration source must use NFC Unicode before synthesis")
        utf16 = 0
        for character_index, character in enumerate(text):
            for symbol in symbols(character):
                expected.append(symbol)
                locations.append((index, character_index, utf16, len(character.encode("utf-16-le")) // 2))
            utf16 += len(character.encode("utf-16-le")) // 2
    words = []
    for segment in transcript["segments"]:
        for word in segment.get("words", []):
            if not isinstance(word, dict) or not isinstance(word.get("word"), str):
                raise ValueError("Invalid ASR word text")
            checked_timing(word, metadata["duration"])
            if symbols(word["word"]):
                words.append(word)
    expected = "".join(expected)
    mismatch = "ASR does not exactly cover the narration; review before making a word timeline"
    observations = []
    counts, cursor = [], 0
    for word in words:
        observed = word["word"]
        normalized = symbols(observed)
        count = len(normalized)
        if not expected.startswith(normalized, cursor):
            alternate = {"de-DE": german_thousands_span, "fr-FR": french_cardinal_span}.get(metadata.get("locale"))
            match = alternate(observed, expected, locations, source, cursor) if alternate else None
            if match is None:
                raise ValueError(mismatch)
            count, observation = match
            observations.append(observation)
        counts.append(count)
        cursor += count
    if cursor != len(expected):
        raise ValueError(mismatch)
    if metadata.get("locale") == "de-DE" and german_joined_word_conflict(
            canonical_text([segment["text"] for segment in source]), counts):
        raise ValueError("ASR crosses German word boundaries; review before making a word timeline")
    result = [{"text": s["text"], "start": s["start"], "end": s["end"], "words": []} for s in source]
    cursor = 0
    previous_end = 0.0
    for word, count in zip(words, counts):
        first, last = locations[cursor], locations[cursor + count - 1]
        if first[0] != last[0]:
            raise ValueError("One ASR word crosses a narration segment boundary")
        segment = result[first[0]]
        start, end = float(word["start"]), float(word["end"])
        if start < previous_end - 0.03 or start < segment["start"] - 0.05 or end > segment["end"] + 0.05 or end < start:
            raise ValueError("Non-monotonic or out-of-segment word timing")
        start, end = max(start, previous_end, segment["start"]), min(end, segment["end"])
        if end < start:
            raise ValueError("Invalid word duration after timestamp rounding")
        # Include punctuation immediately following this word, but not spaces.
        source_end = last[1] + 1
        while source_end < len(segment["text"]):
            character = segment["text"][source_end]
            if character.isspace() or symbols(character):
                break
            source_end += 1
        end_units = len(segment["text"][:source_end].encode("utf-16-le")) // 2
        segment["words"].append({"utf16Offset": first[2], "utf16Length": end_units - first[2], "start": start, "end": end})
        previous_end = end
        cursor += count
    if any(not segment["words"] for segment in result):
        raise ValueError("A source segment has no speech timing")
    if script is not None:
        for segment in result:
            segment["start"] = segment["words"][0]["start"]
            segment["end"] = segment["words"][-1]["end"]
            if segment["end"] <= segment["start"]:
                raise ValueError("A UI segment has no positive speech duration")
    if alignment_observations is not None:
        alignment_observations.extend(observations)
    return {"schemaVersion": 1, "scriptSHA256": hashlib.sha256(canonical_text([s["text"] for s in source]).encode()).hexdigest(),
            "duration": metadata["duration"], "segments": result}


def file_contract(path, relative_path):
    digest, chunks, offset = hashlib.sha256(), [], 0
    with path.open("rb") as handle:
        while block := handle.read(1_048_576):
            digest.update(block)
            chunks.append({"offset": offset, "size": len(block), "sha256": hashlib.sha256(block).hexdigest()})
            offset += len(block)
    if not offset:
        raise ValueError("Empty asset")
    return {"path": relative_path, "bytes": offset, "sha256": digest.hexdigest(), "chunks": chunks}


def encode_delivery_audio(source, audio, duration):
    """Encode exactly the same local AAC transport for diagnostic and release QA."""
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n", "-i", str(source),
                    "-vn", "-c:a", "aac", "-b:a", "48k", "-ar", "24000", "-ac", "1",
                    "-movflags", "+faststart", str(audio)], check=True)
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(audio)]))
    streams = [stream for stream in probe["streams"] if stream["codec_type"] == "audio"]
    encoded_duration = float(probe["format"]["duration"])
    if len(streams) != 1 or streams[0]["codec_name"] != "aac" or streams[0].get("sample_rate") != "24000" \
            or streams[0].get("channels") != 1 or not math.isfinite(encoded_duration) \
            or abs(encoded_duration - duration) > 0.1:
        raise ValueError("Encoded audio failed codec/duration verification")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(audio), "-f", "null", "-"], check=True)
    return encoded_duration


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--asr", type=Path, required=True)
    parser.add_argument("--script", type=Path, required=True, help="Script exported by the app's Swift SpeechScript implementation")
    parser.add_argument("--mount", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--chapter", type=int, required=True)
    parser.add_argument("--mode", choices=("original", "interpretation"), required=True)
    args = parser.parse_args()
    if not os.path.ismount(args.mount) or args.mount.resolve() not in args.output.resolve().parents:
        raise SystemExit("Mounted NAS output is required; no local fallback")
    if not all(path.resolve().is_file() and path.resolve().is_relative_to(args.mount.resolve())
               for path in (args.audio, args.metadata, args.asr, args.script)):
        raise SystemExit("Pinned audio, metadata, ASR and app script must all remain on the mounted NAS")
    if not 1 <= args.chapter <= 81 or args.output.exists():
        raise SystemExit("Use a valid chapter and a new output directory")
    transcript_bytes = args.asr.read_bytes()
    transcript_sha256 = hashlib.sha256(transcript_bytes).hexdigest()
    transcript = json.loads(transcript_bytes)
    metadata, _ = verify_source(args.audio, args.metadata, transcript)
    script_bytes = args.script.read_bytes()
    script = json.loads(script_bytes)
    if script["locale"] != metadata["locale"] or type(script["chapter"]) is not int \
            or script["chapter"] != args.chapter or script["mode"] != args.mode:
        raise SystemExit("Script identity does not match this reading")
    alignment_observations = []
    cues = aligned_cues(metadata, transcript, script, alignment_observations=alignment_observations)
    args.output.mkdir(parents=True)
    audio = args.output / "audio.m4a"
    encode_delivery_audio(args.audio, audio, metadata["duration"])
    if file_sha256(args.audio) != transcript["sourceAudioSHA256"] \
            or file_sha256(args.metadata) != transcript["sourceMetadataSHA256"] \
            or file_sha256(args.asr) != transcript_sha256 \
            or file_sha256(args.script) != hashlib.sha256(script_bytes).hexdigest():
        raise SystemExit("A pinned source changed during encoding; no reading contract was published")
    timeline = args.output / "cues.json"
    timeline.write_text(json.dumps(cues, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    prefix = f"diagnostic/{metadata['locale']}/ch{args.chapter:02d}-{args.mode}"
    reading = {"chapter": args.chapter, "mode": args.mode, "duration": cues["duration"],
               "scriptSHA256": cues["scriptSHA256"], "audio": file_contract(audio, prefix + "/audio.m4a"),
               "timeline": file_contract(timeline, prefix + "/cues.json")}
    (args.output / "reading.json").write_text(json.dumps(reading, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    report = {"schemaVersion": 1, "status": "diagnostic-only-not-approved-for-publication", "humanListening": False,
              "sourceAudio": str(args.audio), "sourceSHA256": transcript["sourceAudioSHA256"],
              "sourceMetadata": str(args.metadata), "sourceMetadataSHA256": transcript["sourceMetadataSHA256"],
              "sourceTranscript": str(args.asr), "sourceTranscriptSHA256": transcript_sha256,
              "appScriptFileSHA256": hashlib.sha256(script_bytes).hexdigest(),
              "timestampMethod": transcript["timestampMethod"], "expectedTextProvidedToASR": False,
              "alignmentObservations": alignment_observations,
              "locale": metadata["locale"], "voice": metadata["voice"], "words": sum(len(s["words"]) for s in cues["segments"]),
              "originalBytes": args.audio.stat().st_size, "encodedBytes": audio.stat().st_size, "reading": reading,
              "decodeCheck": "passed", "appScript": str(args.script) if args.script else None,
              "knownLimits": ["ASR timing is not forced-alignment accuracy proof", "Narrator naturalness and regional accent are not approved"]}
    (args.output / "package-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    print(json.dumps({"output": str(args.output), "status": report["status"], "encodedBytes": audio.stat().st_size,
                      "duration": cues["duration"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
