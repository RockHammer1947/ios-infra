#!/usr/bin/env python3
"""Blind acoustic comparison using a local audio-understanding model.

This supplements ASR and is recorded explicitly as model-based listening, not
human approval. Model weights and all reports are kept on the mounted NAS.
"""

import argparse
import json
import os
from pathlib import Path
import re
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    request = json.loads(args.request.read_text())["spec"]
    if not os.path.ismount(config["storage_mount"]):
        raise SystemExit("NAS unavailable; no local fallback")
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise SystemExit("Use the compute queue's managed GPU session")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from mlx_vlm import load, generate
    from mlx_vlm.prompt_utils import apply_chat_template

    model, processor = load(config["model_path"], trust_remote_code=False)
    reports = []
    for comparison in request["payload"]["comparisons"]:
        paths = [request["assets"][key] for key in comparison["assets"]]
        prompt = (
            f"Listen to these two audiobook recordings, A first and B second. Target locale: {comparison['locale']}. "
            "Evaluate the actual sound you hear, not the written transcript or the reputation of a model. "
            "Compare naturalness, comfortable long-form pace, clear pronunciation, smooth phrasing, "
            "audible artifacts and the requested regional accent. Portuguese of Portugal and of Brazil "
            "must not be treated as interchangeable. State uncertainty about accent if you cannot tell. "
            "Do not infer that either file is good just because its words are intelligible. "
            "Return only JSON: A and B each contain scores (naturalness, pronunciation, phrasing, accentFit; "
            "integers 1–5), concrete observed issues, and accentConfidence (low/medium/high). "
            "Also return preferred (A/B/neither) and reason. Scores must reflect listening evidence."
        )
        formatted = apply_chat_template(processor, model.config, prompt, num_audios=2, enable_thinking=False)
        started = time.monotonic()
        result = generate(model, processor, formatted, audio=paths, max_tokens=1800,
                          temperature=0.1, verbose=False)
        raw = result.text
        args.output.with_name(comparison["locale"] + ".listening.txt").write_text(raw + "\n")
        try:
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
            assessment = json.loads(cleaned)
            status = "model-assessed-awaiting-editor-review"
        except ValueError:
            assessment = {"raw": raw}
            status = "unstructured-model-assessment"
        row = {"locale": comparison["locale"], "status": status,
               "method": "local-audio-understanding-model", "humanListening": False,
               "model": config["model_path"], "seconds": time.monotonic() - started,
               "assets": paths, "labels": comparison["labels"], "assessment": assessment}
        reports.append(row)
        args.output.write_text(json.dumps({"schemaVersion": 1, "comparisons": reports}, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({"locale": comparison["locale"], "status": status, "seconds": row["seconds"]}), flush=True)


if __name__ == "__main__":
    main()
