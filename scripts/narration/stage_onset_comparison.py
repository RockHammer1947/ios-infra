"""Produce a local, non-publishable comparison of old and waveform-supported starts."""

import argparse
from copy import deepcopy
from html import escape
import json
import math
import os
from pathlib import Path

from listening_qa_checkpoints import READING, clock, surface
from package_reading import canonical_text, file_sha256, symbols
from production_preflight import load_json, within
from segmented_audio_audit import write_json


def candidate(original, checkpoints):
    revised = deepcopy(original)
    applied = []
    for row in checkpoints:
        bracket = row.get("waveformBracket")
        if row["state"] != "waveform-onset-supported" or bracket is None:
            continue
        left, right = bracket
        before = row["qaStart"]
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (left, right, before)):
            raise ValueError("Invalid acoustic bracket")
        if not before < left <= right or right-left > .05:
            raise ValueError("Require a bounded later onset")
        matching = [(si, wi) for si, s in enumerate(original["segments"]) if s["text"] == row["excerpt"]
                    for wi, w in enumerate(s["words"]) if w["start"] == before and w["end"] == row["qaEnd"]
                    and symbols(surface(s, w)) == symbols(row["word"])]
        if len(matching) != 1:
            raise ValueError("Cannot identify one exact source cue")
        si, wi = matching[0]
        word = revised["segments"][si]["words"][wi]
        start = (left+right)/2
        if word["start"] != before or right >= word["end"]:
            raise ValueError("Duplicate correction or candidate consumes the original word")
        word["start"] = start
        applied.append({"segment": si, "wordIndex": wi, "text": row["word"], "chunk": row["chunk"],
                        "before": before, "after": start, "end": word["end"], "bracket": bracket})
    if not applied:
        raise ValueError("No supported onset corrections")
    return revised, applied


def page(audio, original, revised, applied, *, title="德语第 1 章", description=None,
         base_label="A · 手机上现有时间轴"):
    data = []
    for item in applied:
        si = item["segment"]
        a, b = original["segments"][si], revised["segments"][si]
        data.append({**item, "old": a, "new": b})
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    buttons = "".join(f'<button type="button" data-i="{i}">{clock(x["before"])} · {escape(x["text"])}</button> '
                      for i, x in enumerate(applied))
    return """<!doctype html><html lang="zh-Hans"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chang Dao QA · __TITLE__ · 高亮 A/B</title>
<style>body{font:16px/1.55 system-ui,sans-serif;margin:2rem auto;padding:0 1rem;max-width:54rem}
audio{width:100%;margin:.8rem 0}button{margin:.25rem;padding:.35rem .55rem}
section{border:1px solid #aaa;padding:.8rem 1rem;margin:.6rem 0}mark{background:#ffe489;color:#202020}
</style><h1>__TITLE__ · 高亮 A/B</h1>
<p>两行共用同一份 QA 音频和播放时钟。点击一个词，音频从约两秒前开始。__DESCRIPTION__</p>
<audio id="player" controls preload="metadata" src="__AUDIO__"></audio>
<p id="caption"></p><section><strong>__BASE_LABEL__</strong><div id="old"></div></section>
<section><strong>B · 本地候选</strong><div id="new"></div></section><p>__BUTTONS__</p>
<script id="data" type="application/json">__DATA__</script>
<script>
const rows=JSON.parse(document.getElementById("data").textContent), player=document.getElementById("player");
let active=0;
function renderSegment(id, s, t){
  let end=0;
  if(t>=s.end) end=s.text.length;
  else for(const w of s.words) if(t>=w.start) {
    const p=Math.max(0,Math.min(1,(t-w.start)/Math.max(.001,w.end-w.start)));
    end=Math.max(end,w.utf16Offset+Math.floor(w.utf16Length*p));
  }
  const mark=document.createElement("mark"); mark.textContent=s.text.slice(0,end);
  document.getElementById(id).replaceChildren(mark,document.createTextNode(s.text.slice(end)));
}
function frame(){
  const row=rows[active], t=player.currentTime;
  renderSegment("old",row.old,t);renderSegment("new",row.new,t);
}
function choose(i,play){
  active=i;const row=rows[i];
  document.getElementById("caption").textContent=row.text+"： "+row.before.toFixed(2)+" s → "+row.after.toFixed(2)+" s";
  if(play){player.currentTime=Math.max(0,row.before-2);player.play().catch(()=>{});}
  frame();
}
document.querySelectorAll("[data-i]").forEach(b=>b.onclick=()=>choose(Number(b.dataset.i),true));
player.addEventListener("timeupdate",frame);player.addEventListener("seeked",frame);choose(0,false);
let tick=0;
function refresh(){frame();tick=player.paused||player.ended?0:requestAnimationFrame(refresh);}
player.addEventListener("play",()=>{if(!tick)tick=requestAnimationFrame(refresh);});
</script></html>""".replace("__TITLE__", escape(title)).replace("__DESCRIPTION__", escape(
        description or "此页只比较有波形依据的起点，不代表正式修复。"
    )).replace("__BASE_LABEL__", escape(base_label)).replace("__AUDIO__", escape(audio, quote=True)
    ).replace("__BUTTONS__", buttons).replace("__DATA__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "stage", "checkpoints", "script", "output"):
        parser.add_argument("--"+field, type=Path, required=True)
    args = parser.parse_args()
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    root = within(args.root, ["/Volumes/local"], "NAS project")
    stage, checkpoints, script, output = (within(getattr(args, key), [root], key)
                                          for key in ("stage", "checkpoints", "script", "output"))
    doc = load_json(checkpoints)
    plan = load_json(stage/"preview-plan.json")
    receipt = load_json(stage/"cloudflare-receipt.json")
    reading = next(r for r in plan["readings"] if (r["locale"], r["chapter"], r["mode"]) == READING)
    if tuple(doc["reading"]) != READING or doc["releaseApproved"] is not False or doc["source"] != reading["source"] \
            or doc["qaCueSHA256"] != reading["timeline"]["sha256"] or doc["audioSHA256"] != reading["audio"]["sha256"]:
        raise ValueError("Checkpoint data does not match the exact installed reading")
    received = {r["path"]: r for r in receipt["objects"]}
    audio, cues = (within(stage/reading[key]["path"], [root], key) for key in ("audio", "timeline"))
    for key, path in (("audio", audio), ("timeline", cues)):
        entry = reading[key]
        r = received[entry["path"]]
        if r["rangeReadback"] != 206 or file_sha256(path) != entry["sha256"] or r["sha256"] != entry["sha256"]:
            raise ValueError("QA asset was not verified at Cloudflare")
    actual, pinned = load_json(cues), load_json(script)
    if file_sha256(script) != reading["source"]["script"] or actual["scriptSHA256"] != pinned["scriptSHA256"] \
            or canonical_text([s["text"] for s in actual["segments"]]) != canonical_text(pinned["segments"]):
        raise ValueError("Different app script")
    revised, applied = candidate(actual, doc["items"])
    output.mkdir()
    write_json(output/"candidate-cues.json", revised)
    write_json(output/"review.json", {"kind": "local-onset-comparison", "reading": READING,
                "baseCueSHA256": doc["qaCueSHA256"], "audioSHA256": doc["audioSHA256"],
                "candidateCueSHA256": file_sha256(output/"candidate-cues.json"), "scriptSHA256": actual["scriptSHA256"],
                "applied": applied, "releaseApproved": False, "installedOrUploaded": False})
    with (output/"index.html").open("x", encoding="utf-8") as stream:
        stream.write(page(os.path.relpath(audio, output), actual, revised, applied))
    print(f"{len(applied)} start times changed; no edits to neighboring cues or audio.")


if __name__ == "__main__":
    main()
