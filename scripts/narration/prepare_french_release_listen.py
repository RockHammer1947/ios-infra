"""Create a short, pinned and local audition for a decision, never an approval."""

import argparse
from hashlib import sha256
from html import escape
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
import wave

from production_executor import config_at, renderer, write_new
from production_preflight import PinnedJSONReader, inventory, pin, within


def clip(wav, target, frames, expected_pcm=None):
    with wave.open(str(wav), "rb") as src:
        start, end = frames
        rate = src.getframerate()
        if (src.getnchannels(), src.getsampwidth(), rate, src.getcomptype()) != (1, 2, 24_000, "NONE") \
                or not 0 <= start < end <= src.getnframes() or end - start > 60 * rate:
            raise ValueError("The clip must be an exact bounded range of the source PCM")
        src.setpos(start)
        data = src.readframes(end-start)
    digest = sha256(data).hexdigest()
    if len(data) != 2*(end-start) or (expected_pcm is not None and digest != expected_pcm):
        raise ValueError("Clip PCM no longer matches its source review")
    with wave.open(str(target), "wb") as dst:
        dst.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        dst.writeframes(data)
    return {"file": target.name, "seconds": (end-start)/rate, "startSeconds": start/rate,
            "sourceFrames": list(frames), "pcmSHA256": digest}


def run(args):
    cfg = config_at(args.config)
    root = Path(cfg["production_root"]).resolve(strict=True)
    if not Path(cfg["storage_mount"]).is_mount():
        raise ValueError("Mount NAS first")
    qa, output = (within(getattr(args, key), [root], key) for key in ("qa", "output"))
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    reader = PinnedJSONReader()
    _, runtime = reader.read(qa/"current-qwen-runtime-candidates-v2/report.json", [root])
    candidate, = [r for r in runtime["runtimes"] if r["voice"] == "Aiden" and r["variant"] == "guarded"]
    desc = renderer(candidate["runtime"], cfg, args.config)
    if desc["runtimeSHA256"] != candidate["runtimeSHA256"] or not desc["guardedQwen"] \
            or desc["wrapper"]["resources"]["min_available_gib"] < 24:
        raise ValueError("Wrong review candidate or memory reserve")
    source = inventory(args.book, args.core_map, root)
    edition = source["editions"]["fr-FR"]
    manuscript_review = within(args.manuscript_review, [root], "whole book review")
    whole_book = pin(manuscript_review, root)
    _, input_qa = reader.read(qa/"input-six-tracks-v2.json", [root])
    _, handoff = reader.read(qa/"guarded-output-handoff-v1/evidence.json", [root])
    if input_qa["sourceEditions"] != {"fr-FR": edition["editionSHA256"]} \
            or handoff["editionSHA256"] != edition["editionSHA256"]:
        raise ValueError("Stale French audition")
    _, review = reader.read(qa/"ch01-reflection-second-asr-v1/review-only.json", [root])
    _, comparison = reader.read(qa/"ch01-reflection-second-asr-v1/comparison.json", [root])
    _, comparison2 = reader.read(qa/"guarded-followup-v1/comparison.json", [root])
    _, preferred = reader.read(qa/"guarded-local-review-v1/review.json", [root])
    if comparison["kind"] != "private-french-blind-comparison" or len(comparison["controlsAtOrAbove80"]) != 2 \
            or not all(comparison["controlsAtOrAbove80"].values()):
        raise ValueError("Required French ASR controls did not pass")
    first, = [r for r in input_qa["readings"] if r["chapter"] == 1 and r["mode"] == "interpretation"]
    tracks = {r["chapter"]: r for r in handoff["tracks"]}
    p8, = [r for r in preferred["readings"] if r["chapter"] == 8]
    chapter1, = [r for r in runtime["auditions"] if (r["locale"], r.get("chapter"), r.get("mode"),
                r["voice"], r["matchingCandidateRendererInputs"]) == ("fr-FR", 1, "interpretation", "Aiden", "guarded")]
    lead = [("sample-voice", first["audio"], chapter1["audioSHA256"], [48_000, 480_000], None,
             "样本：第 1 章解读开头", None)]
    check = [(name, first["audio"], ref["sourceSHA256"], ref["sourceFrames"], ref["pcmSHA256"],
              "第 1 章 · 两套识别器均提示", ref["expected"]) for name, ref in review.items()
             if comparison["comparisons"].get(name, {}).get("outcome") == "both-engines-flag-same-change-listen"]
    flagged, = [r for r in comparison2["tracks"] if r["id"] == "ch38-chunk-28-context"]
    check.append((flagged["id"], tracks[38]["audio"]["path"], flagged["sourceSHA256"], flagged["sourceFrames"],
                  flagged["pcmSHA256"], "第 38 章 · 标题及上下文", flagged["expected"]))
    if len(check) != 4 or p8["wav"] != tracks[8]["audio"]:
        raise ValueError("Review points changed; do not silently use a different shortlist")
    with TemporaryDirectory(prefix=".fr-approval-listen-", dir=output.parent) as tmp:
        dest = Path(tmp)/"listen"
        dest.mkdir(mode=0o700)
        pinned, records = {}, []
        for name, path, file_digest, frames, pcm_digest, title, expected in lead+check:
            wav = within(path, [root], "review WAV")
            if wav not in pinned:
                pinned[wav] = pin(wav, root)
            if pinned[wav]["sha256"] != file_digest:
                raise ValueError("Original WAV has changed or was misidentified")
            result = clip(wav, dest/(name+".wav"), frames, pcm_digest)
            records.append({**result, "title": title, "expected": expected, "source": pinned[wav]})
        if any(pin(wav, root) != value for wav, value in pinned.items()) or pin(manuscript_review, root) != whole_book:
            raise ValueError("Review input changed")
        reader.verify_unchanged()
        href = quote(os.path.relpath(manuscript_review, output), safe="/")
        blocks = []
        for row in records:
            t = row["startSeconds"]
            blocks.append(f'<h2>{escape(row["title"])} · {int(t)//60}:{t%60:05.2f}</h2>'
                          f'<audio controls preload="none" src="{escape(row["file"])}"></audio>')
            if row["expected"]:
                blocks.append(f'<details><summary>显示法语稿件</summary><p lang="fr">{escape(row["expected"])}</p></details>')
        (dest/"index.html").write_text(
            '<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width,initial-scale=1"><title>Chang Dao · 法语声音最后核听</title>'
            '<style>body{max-width:46rem;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui}'
            'audio{width:100%}h2{margin-top:1.9rem;font-size:1.1rem}</style>'
            '<h1>法语上线前 · Aiden 核听</h1>'
            '<p>先听声音样本，再听优先排查的四段。展开「显示法语稿件」后对照。'
            '识别器分歧不等于误读；没有改变录音，也没有上传。</p>'
            f'<p><a href="{escape(href, quote=True)}">审读法语全书 81 章</a></p>'
            + "".join(blocks)
            + '<p>请分别决定这版文稿是否定稿、是否采用 Aiden。'
              '音色偏好和口音质量不是同一项；对口音没把握可以明确保留待核验。</p></html>\n',
            encoding="utf-8")
        write_new(dest/"manifest.json", {"kind": "private-french-release-decision-listening",
                "editionSHA256": edition["editionSHA256"], "runtimeSHA256": desc["runtimeSHA256"],
                "manuscriptReview": whole_book, "clips": records,
                "editorialApproved": False, "narratorApproved": False, "timingApproved": False})
        dest.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("config", "book", "core-map", "qa", "manuscript-review", "output"):
        parser.add_argument("--"+field, required=True, type=Path)
    run(parser.parse_args())
