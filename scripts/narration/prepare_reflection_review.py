#!/usr/bin/env python3
"""Export an offline listening packet, not a narration approval or timeline."""

import argparse
from hashlib import sha256
from html import escape
from pathlib import Path
import secrets
import wave

from independent_qwen_asr import NAS, read_clip
from package_reading import file_sha256, verify_source
from production_preflight import load_json, within
from segmented_audio_audit import write_json


def bind_clip(root, path, file_digest, start, end, pcm_digest, *, verified_files=None):
    path = within(path, [root], "review audio")
    verified_files = {} if verified_files is None else verified_files
    if path not in verified_files:
        verified_files[path] = file_sha256(path)
    if verified_files[path] != file_digest:
        raise ValueError("Review source WAV identity changed")
    rate, _, pcm = read_clip(path, start, end)
    if sha256(pcm).hexdigest() != pcm_digest:
        raise ValueError("Review PCM differs from the independently audited frames")
    return rate, pcm


def review_html(cases):
    sections = []
    for case in cases:
        takes = "".join(
            f'<p>Take {escape(take["label"])}<br><audio controls preload="none" '
            f'src="{escape(take["path"], quote=True)}"></audio></p>' for take in case["takes"]
        )
        sections.append(f'<section><h2>Segment {case["index"]:02d}</h2>'
                        f'<p lang="de">{escape(case["text"])}</p>{takes}</section>')
    return ('<!doctype html><html lang="en"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>German Reflection — Chapter 1 blind review</title>'
            '<style>body{max-width:44rem;margin:2rem auto;padding:0 1rem;font:1rem/1.65 system-ui}'
            'section{padding:.5rem 0;border-bottom:1px solid #888}audio{max-width:100%}</style>'
            '<h1>German Reflection — Chapter 1 blind review</h1>'
            '<p>For each take, record exact wording, acceptable spoken variation, a confirmed '
            'misreading, or uncertain. Quote what you hear and the approximate timestamp. '
            'Mark German and pinyin pronunciation separately; use uncertain if outside '
            'your language expertise. For a pair, record whether either take is usable and '
            'why. Assess only the supplied clips; this is not approval of the chapter.</p>'
            '<p>Segment numbers are zero-based. Keep the source key closed while listening.</p>'
            + "".join(sections) + '</html>\n')


def prepare(root, output, audio, timed_path, blind_path, report_path, alternates):
    verified = {}

    def read(path):
        return load_json(within(path, [root], "review evidence"))

    timed, blind, report = map(read, (timed_path, blind_path, report_path))
    audio = within(audio, [root], "chapter audio")
    metadata = within(audio.with_suffix(".narration.json"), [root], "chapter metadata")
    meta, _ = verify_source(audio, metadata, timed)
    if meta["locale"] != "de-DE" or report["audioSHA256"] != timed["sourceAudioSHA256"] \
            or file_sha256(timed_path) != report["timedSHA256"] \
            or file_sha256(blind_path) != report["secondSHA256"] or not all(report["controls"].values()):
        raise ValueError("Review requires the pinned German chapter and both passed controls")
    if report["controls"] != {"control-full": True, "control-truncated": True} \
            or blind["expectedTextProvidedToASR"] is not False:
        raise ValueError("Independent ASR provenance is required")
    chunks = {row["index"]: row for row in timed["chunks"]}
    flagged = [row["index"] for row in report["chunks"] if row["exact"] is False]
    if not flagged or len(set(flagged)) != len(flagged) or not set(flagged) <= chunks.keys():
        raise ValueError("No valid difference set")
    clips = {row["id"]: row for row in blind["clips"]}
    cases, pending = {}, {}

    def add(index, source, row, role):
        start, end = row["sourceFrames"]
        rate, pcm = bind_clip(root, source, row["sourceSHA256"], start, end, row["pcmSHA256"],
                              verified_files=verified)
        pending.setdefault(index, []).append((rate, pcm, {
            "role": role, "source": str(source), "sourceSHA256": row["sourceSHA256"],
            "sourceFrames": [start, end], "pcmSHA256": row["pcmSHA256"]}))

    for index in flagged:
        chunk, row = chunks[index], clips[f"chunk-{index:04}"]
        if row["sourceFrames"] != chunk["sourceFrames"] or row["sourceSHA256"] != report["audioSHA256"]:
            raise ValueError("Chapter clip range does not match both audits")
        cases[index] = {"index": index, "text": chunk["expected"], "takes": []}
        add(index, audio, row, "current")
    for index, alternate_report, alternate_blind in alternates:
        decision, recognition = read(alternate_report), read(alternate_blind)
        if index not in cases or len(pending[index]) != 1 \
                or file_sha256(alternate_blind) != decision["secondSHA256"] \
                or decision["controls"] != report["controls"] \
                or recognition["expectedTextProvidedToASR"] is not False:
            raise ValueError("Alternate must be a new, audited take for a flagged segment")
        sample, = [row for row in decision["samples"] if row["chunkIndex"] == index]
        source = within(sample["audio"], [root], "alternate")
        request = read(source.parent.parent / "request.json")["spec"]["payload"]
        if request["sourceChunk"] != index or request["text"] != cases[index]["text"]:
            raise ValueError("Alternate does not speak the exact locked script")
        row, = [r for r in recognition["clips"] if r["sourceSHA256"] == sample["audioSHA256"]]
        with wave.open(str(source), "rb") as wav:
            if row["sourceFrames"] != [0, wav.getnframes()]:
                raise ValueError("Alternate must include the entire audited take")
        add(index, source, row, "alternate")

    output = within(output, [root], "packet output")
    output.mkdir(exist_ok=False)
    listening = output / "listen"
    (listening / "clips").mkdir(parents=True)
    for index, takes in pending.items():
        if len(takes) == 2 and secrets.randbelow(2):
            takes.reverse()
        for label, (rate, pcm, evidence) in zip("AB", takes):
            relative = f"clips/{index:02d}-{label}.wav"
            with (listening / relative).open("xb") as handle, wave.open(handle, "wb") as wav:
                wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
                wav.writeframes(pcm)
            evidence.update(label=label, path=relative, packetWAVSHA256=file_sha256(listening / relative))
            cases[index]["takes"].append(evidence)
    rows = [cases[index] for index in sorted(cases)]
    with (listening / "index.html").open("x", encoding="utf-8") as page:
        page.write(review_html(rows))
    write_json(output / "source-key.json", {
        "schemaVersion": 1, "locale": "de-DE", "chapter": 1, "reading": "interpretation",
        "chapterSHA256": report["audioSHA256"], "reviewReportSHA256": file_sha256(report_path),
        "readyForApp": False, "timelineApproved": False, "cases": rows,
    })
    return len(rows), sum(len(row["takes"]) for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "audio", "timed", "blind", "report"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--alternate", action="append", nargs=3, default=[],
                        metavar=("INDEX", "REVIEW_JSON", "BLIND_JSON"))
    args = parser.parse_args()
    if not NAS.is_mount():
        raise SystemExit("Mounted NAS required")
    count, clips = prepare(NAS, args.output, args.audio, args.timed, args.blind, args.report,
                           [(int(i), Path(r), Path(b)) for i, r, b in args.alternate])
    print(f"Prepared {count} segments and {clips} WAV clips: {args.output / 'listen/index.html'}")


if __name__ == "__main__":
    main()
