"""Create a local listening sheet from the exact cue file delivered to the QA app."""

import argparse
from html import escape
import json
import os
from pathlib import Path

from package_reading import file_sha256, symbols
from production_preflight import load_json, within
from segmented_audio_audit import write_json


READING = ("de-DE", 1, "interpretation")


def surface(segment, cue):
    raw = segment["text"].encode("utf-16-le")
    start = cue["utf16Offset"] * 2
    end = start + cue["utf16Length"] * 2
    if not 0 <= start < end <= len(raw):
        raise ValueError("Invalid installed cue offsets")
    return raw[start:end].decode("utf-16-le")


def compare(calibration, onset, followup, cues):
    anchors = {(r["chunk"], r["word"], r["ctcStart"]): r for r in onset["rows"]}
    brackets = {(r["chunk"], r["word"], r["ctcStart"]): r.get("sustainedWaveformStartBracket")
                for r in followup["onsetFindings"]}
    spoken = [(surface(segment, w), segment["text"], w)
              for segment in cues["segments"] for w in segment["words"]]
    items = []
    for chunk in calibration["rows"]:
        if chunk["control"]:
            continue
        for word in chunk["wordCandidates"]:
            if word["comparison"] not in ("timingDisagreement", "unmatchedText"):
                continue
            i = (chunk["index"], word["text"], word["candidateStart"])
            anchor = anchors.get(i, {})
            # Match a lexical occurrence in the live QA cue file, not the
            # research transcript. If there are multiple nearby matches do
            # not choose a different occurrence of a common word by accident.
            target = anchor.get("whisperStart", word["candidateStart"])
            nearby = [item for item in spoken if symbols(item[0]) == symbols(word["text"])
                      and abs(item[2]["start"] - target) <= .75]
            exact = [item for item in nearby if abs(item[2]["start"] - target) < .00001]
            match = exact[0] if len(exact) == 1 else nearby[0] if len(nearby) == 1 else None
            bracket = brackets.get(i)
            if not bracket and anchor.get("supportsCTCOnset") and len(anchor.get("isolatedOnsetCandidates", [])) == 1:
                center = anchor["isolatedOnsetCandidates"][0]
                bracket = [center-.01, center+.01]
            state = "waveform-onset-supported" if bracket else (
                "text-or-pronunciation-open" if word["comparison"] == "unmatchedText" else "start-open")
            items.append({"chunk": i[0], "word": i[1], "state": state,
                          "qaStart": match[2]["start"] if match else None,
                          "qaEnd": match[2]["end"] if match else None,
                          "excerpt": match[1] if match else None,
                          "ctcStart": i[2], "waveformBracket": bracket})
    return sorted(items, key=lambda row: row["ctcStart"])


def clock(value):
    if value is None:
        return "—"
    minute, second = divmod(value, 60)
    return f"{int(minute):02d}:{second:05.2f}"


def page(items, relative_audio):
    rows = []
    for row in items:
        start, ctc, span = row["qaStart"], row["ctcStart"], row["waveformBracket"]
        flag = {"waveform-onset-supported": "波形支持较晚的起点", "start-open": "起点仍待核听",
                "text-or-pronunciation-open": "词形或读音待核听"}[row["state"]]
        rows.append(
            f'<tr><td><button data-time="{max(0, min(start if start is not None else ctc, ctc)-2):.3f}">'
            f'{clock(start if start is not None else ctc)}</button></td><td>{escape(row["word"])}'
            f'<small>{escape(row["excerpt"] or "")}</small></td><td>{clock(start)}</td><td>{clock(ctc)}</td>'
            f'<td>{escape(flag)}{("：" + "–".join(map(clock, span))) if span else ""}</td></tr>')
    return """<!doctype html><html lang="zh-Hans"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chang Dao QA · 德语第 1 章解读核听</title>
<style>body{font:16px/1.55 system-ui,sans-serif;margin:2rem auto;padding:0 1rem;max-width:65rem}
header{position:sticky;top:0;padding:.4rem 0;background:#fff}audio{width:100%}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid #ccc;padding:.45rem;text-align:left;vertical-align:top}
small{display:block;color:#444}button{padding:.25rem .45rem;cursor:pointer;white-space:nowrap}
</style><header><h1>德语第 1 章 · Deutung</h1>
<p>使用手机 QA 包下载的同一份音频。按左列可跳到疑点前约 2 秒。这是对照表，不是已修复时间轴。</p>
<audio id="audio" controls preload="metadata" src="__AUDIO_FILE__"></audio></header>
<table><thead><tr><th>跳听</th><th>词</th><th>手机 QA 高亮</th><th>声学候选</th><th>备注</th></tr>
</thead><tbody>""" .replace("__AUDIO_FILE__", escape(relative_audio, quote=True)) + "\n".join(rows) + """</tbody></table>
<script>const audio=document.getElementById('audio');
for(const button of document.querySelectorAll('[data-time]')) button.onclick=()=>{
  audio.currentTime=Number(button.dataset.time);
  audio.play().catch(()=>{});
};</script></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "stage", "calibration", "onset", "followup", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not Path("/Volumes/local").is_mount() or not root.is_relative_to(Path("/Volumes/local")):
        raise ValueError("The listening source must stay on the mounted NAS")
    stage, output = (within(p, [root], "QA data") for p in (args.stage, args.output))
    plan, receipt = (load_json(stage / name) for name in ("preview-plan.json", "cloudflare-receipt.json"))
    reading = next(row for row in plan["readings"] if (row["locale"], row["chapter"], row["mode"]) == READING)
    received = {r["path"]: r for r in receipt["objects"]}
    if receipt["readyForAppStore"] is not False:
        raise ValueError("Not a private listening receipt")
    for asset in (reading["audio"], reading["timeline"]):
        row = received[asset["path"]]
        if row["rangeReadback"] != 206 or row["sha256"] != asset["sha256"] or (
                file_sha256(within(stage/asset["path"], [root], "installed QA asset")) != asset["sha256"]):
            raise ValueError("Local asset does not match the read-back QA build")
    calibration, onset, followup = (load_json(within(p, [root], "acoustic evidence"))
                                    for p in (args.calibration, args.onset, args.followup))
    if not all(x["source"] == reading["source"] for x in (calibration, onset, followup)):
        raise ValueError("Acoustic data and the installed QA take do not match")
    cues = load_json(stage / reading["timeline"]["path"])
    if cues["scriptSHA256"] != reading["scriptSHA256"]:
        raise ValueError("Installed cue sheet uses a different script")
    items = compare(calibration, onset, followup, cues)
    output.mkdir()
    write_json(output/"checkpoints.json", {"source": reading["source"], "reading": READING,
               "audioSHA256": reading["audio"]["sha256"], "qaCueSHA256": reading["timeline"]["sha256"],
               "items": items, "releaseApproved": False})
    with (output/"index.html").open("x", encoding="utf-8") as stream:
        stream.write(page(items, os.path.relpath(stage/reading["audio"]["path"], output)))
    print(json.dumps({"checkpoints": len(items),
                      "installedCueMatches": sum(r["qaStart"] is not None for r in items),
                      "waveformSupported": sum(r["waveformBracket"] is not None for r in items)}))


if __name__ == "__main__":
    main()
