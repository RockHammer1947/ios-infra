"""Acoustically align flagged German chunks. Output is diagnostic, never app cues."""

import argparse
from difflib import SequenceMatcher
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from german_ctc_contrast import encode, greedy_decode
from independent_qwen_asr import NAS, read_clip
from package_reading import canonical_text, file_sha256, symbols, verify_source
from production_preflight import load_json, within
from segmented_audio_audit import write_json


PROVIDER = "changdao-de-cue-calibration-ctc-cpu-v1"
READING = ("de-DE", 1, "interpretation")
CONTROLS = (3, 4, 26)
MAX_DELTA_SECONDS = .250


def viterbi(logp, tokens, blank):
    """Exact CTC path; a repeated label must traverse an intervening blank."""
    import numpy as np

    states = np.full(2 * len(tokens) + 1, blank, dtype=int)
    states[1::2] = tokens
    skip = np.zeros(len(states), dtype=bool)
    skip[2:] = (states[2:] != blank) & (states[2:] != states[:-2])
    cost = np.full(len(states), -np.inf)
    cost[0] = 0
    trace = np.zeros((len(logp), len(states)), dtype=np.uint8)
    for time, row in enumerate(logp):
        step = np.full((3, len(states)), -np.inf)
        step[0] = cost
        step[1, 1:] = cost[:-1]
        step[2, 2:] = np.where(skip[2:], cost[:-2], -np.inf)
        trace[time] = step.argmax(axis=0)
        cost = step.max(axis=0) + row[states]
    index = len(states) - 1 - int(cost[-2] > cost[-1])
    if not np.isfinite(cost[index]):
        raise ValueError("No finite CTC path for this audio and text")
    path = [[] for _ in tokens]
    for time in range(len(logp) - 1, -1, -1):
        if index % 2:
            path[index // 2].append(time)
        index -= int(trace[time, index])
    if any(not positions for positions in path):
        raise ValueError("CTC path skipped a target token")
    return [positions[::-1] for positions in path]


def calibrated_words(text, vocab, logp, stride, center, duration):
    labels = encode(text, vocab)
    positions = viterbi(logp, labels, vocab["<pad>"])
    result, group = [], []
    for i, label in enumerate(labels + [vocab["|"]]):
        if label != vocab["|"]:
            group.append(i)
        elif group:
            first, last = positions[group[0]][0], positions[group[-1]][-1]
            result.append({
                "start": max(0., (first * stride + center - stride / 2) / 16000),
                "end": min(duration, (last * stride + center + stride / 2) / 16000),
                "minPeakPosterior": min(float(max(logp[t, labels[j]] for t in positions[j]))
                                        for j in group),
            })
            group = []
    import math
    for word in result:
        word["minPeakPosterior"] = math.exp(word["minPeakPosterior"])
    return result


def word_groups(text, vocab):
    # Match source surface words to CTC groups, including the compound hyphen.
    import re
    parts = re.findall(r"[^\W_]+(?:[’'\-][^\W_]+)*", text)
    encoded = [encode(part, vocab) for part in parts]
    delim = vocab["|"]
    if [label for i, part in enumerate(encoded) for label in ([delim] if i else []) + part] != encode(text, vocab):
        raise ValueError("CTC and source word boundaries differ")
    return parts


def compare_anchors(parts, timed, ctc_words, offset):
    matcher = SequenceMatcher(None, list(map(symbols, parts)),
                              [symbols(word["word"]) for word in timed], autojunk=False)
    rows = []
    for i, j, size in matcher.get_matching_blocks():
        for k in range(size):
            left, right = ctc_words[i+k], timed[j+k]
            start_delta = left["start"] + offset - right["start"]
            end_delta = left["end"] + offset - right["end"]
            rows.append({"wordIndex": i+k, "startDelta": start_delta, "endDelta": end_delta,
                         "within250ms": max(abs(start_delta), abs(end_delta)) <= MAX_DELTA_SECONDS})
    return rows


def run_model(args):
    spec = load_json(args.request)["spec"]
    if not NAS.is_mount() or args.output.exists() or not args.output.resolve().is_relative_to(NAS):
        raise ValueError("Fresh mounted NAS output required")
    cases = spec["payload"]["cases"]
    if not 1 <= len(cases) <= 16 or len({row["index"] for row in cases}) != len(cases):
        raise ValueError("Expected a bounded set of distinct audio windows")
    audio = within(spec["assets"]["wav"], [NAS], "source WAV")
    digest = file_sha256(audio)
    if digest != spec["payload"]["source"]["wav"]:
        raise ValueError("Source WAV changed")
    for var in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[var] = "1"
    import numpy as np
    import torch
    from transformers import Wav2Vec2ForCTC

    torch.set_num_threads(6)
    model, loading = Wav2Vec2ForCTC.from_pretrained(
        str(args.model), local_files_only=True, weights_only=True, output_loading_info=True)
    if any(loading.get(key) for key in ("missing_keys", "mismatched_keys", "error_msgs")):
        raise ValueError("Incomplete local acoustic checkpoint")
    model.eval()
    vocab = load_json(args.model / "vocab.json")
    blank = vocab["<pad>"]
    if model.config.pad_token_id != blank or model.config.vocab_size != len(vocab):
        raise ValueError("Acoustic vocabulary mismatch")
    stride, receptive = 1, 1
    for step, kernel in zip(model.config.conv_stride, model.config.conv_kernel, strict=True):
        receptive += (kernel - 1) * stride
        stride *= step
    rows = []
    with torch.inference_mode():
        for row in cases:
            start, end = row["frames"]
            rate, _, pcm = read_clip(audio, start, end)
            duration = (end - start) / rate
            raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "s16le", "-ar", str(rate),
                                  "-ac", "1", "-i", "pipe:0", "-ar", "16000", "-f", "f32le", "pipe:1"],
                                 input=pcm, capture_output=True, check=True).stdout
            wave = np.frombuffer(raw, dtype="<f4").copy()
            wave = (wave-wave.mean()) / np.sqrt(wave.var()+1e-7)
            logits = model(torch.from_numpy(wave)[None]).logits[0]
            logp = logits.log_softmax(-1).numpy()
            parts = word_groups(row["expected"], vocab)
            words = calibrated_words(row["expected"], vocab, logp, stride, (receptive-1)/2, duration)
            if len(parts) != len(words):
                raise ValueError("Unexpected CTC word coverage")
            anchors = compare_anchors(parts, row["timedWords"], words, start / rate)
            rows.append({"index": row["index"], "control": row["control"], "sourceFrames": [start, end],
                         "pcmSHA256": sha256(pcm).hexdigest(), "unpromptedCTC": greedy_decode(
                             logits.argmax(-1).tolist(), vocab, blank), "timingAnchorChecks": anchors,
                         "wordCandidates": [{"text": part, **word} for part, word in zip(parts, words)]})
            print(json.dumps({"index": row["index"], "words": len(words), "anchors": len(anchors)}), flush=True)
    if file_sha256(audio) != digest:
        raise ValueError("WAV changed during acoustic calibration")
    write_json(args.output, {"schemaVersion": 1, "kind": "german-acoustic-timing-diagnostics",
                             "source": spec["payload"]["source"], "model": str(args.model),
                             "forcedTextProvided": True, "offline": True, "rows": rows,
                             "timelineApproved": False, "readyForApp": False})


def prepare(args):
    pilot, report, core = map(load_json, (args.pilot, args.report, args.core_map))
    def matches(row):
        return (row["locale"], row["chapter"], row["mode"]) == READING
    source = next(row for row in pilot["readings"] if matches(row))
    target = next(row for row in report["timelineRechecks"] if tuple(row["reading"]) == READING)
    script_row = next(row for row in core["files"] if row["key"] == "scripts/de-DE/chapter-01-interpretation.script.json")
    paths = {key: within(source[key], [NAS], key) for key in ("audio", "metadata", "transcript")}
    paths["script"] = within(script_row["currentPath"], [NAS], "current app script")
    pins = target["source"]
    if any(file_sha256(path) != pins["wav" if key == "audio" else key] for key, path in paths.items()):
        raise ValueError("Current artifacts differ from the rough-review pins")
    timed, script = load_json(paths["transcript"]), load_json(paths["script"])
    _, chunks = verify_source(paths["audio"], paths["metadata"], timed)
    if not matches(script) or script["scriptSHA256"] != target["scriptSHA256"] or canonical_text(script["lines"]) != (
            canonical_text([row["text"] for row in chunks])):
        raise ValueError("App script does not match the current chapter WAV")
    flagged = {row["sourceChunk"] for row in target["flaggedChunks"]}
    if len(flagged) != 12 or flagged.intersection(CONTROLS):
        raise ValueError("Expected the 12 current mismatches and separate controls")
    cases = []
    for index in sorted(flagged | set(CONTROLS)):
        chunk = chunks[index]
        words = [word for segment in timed["segments"] if segment["narrationChunk"] == index
                 for word in segment["words"] if symbols(word["word"])]
        if index in CONTROLS and symbols(" ".join(word["word"] for word in words)) != symbols(chunk["text"]):
            raise ValueError("Timing control transcript differs from the reference")
        cases.append({"index": index, "control": index in CONTROLS, "expected": chunk["text"],
                      "frames": [chunk["startFrame"], chunk["endFrame"]], "timedWords": words})
    write_json(args.output, {"schema_version": 1, "provider": PROVIDER, "assets": {"wav": str(paths["audio"])},
                             "payload": {"source": pins, "cases": cases}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build, worker = sub.add_parser("prepare"), sub.add_parser("run")
    for command, fields in ((build, ("pilot", "report", "core-map", "output")), (worker, ("model", "request", "output"))):
        for field in fields:
            command.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    if not NAS.is_mount() or not args.output.resolve().is_relative_to(NAS):
        raise ValueError("Use the mounted NAS")
    (prepare if args.action == "prepare" else run_model)(args)


if __name__ == "__main__":
    main()
