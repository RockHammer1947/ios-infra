#!/usr/bin/env python3
"""Calibrated, single-recording acoustic observations from the local Omni model.

This is a model-based diagnostic, not human approval. Empty/control-token-only
answers fail the job instead of being mistaken for a successful listening gate.
"""

import argparse
import gc
import json
import os
from pathlib import Path
import time


def analysis_generation_options():
    return {"max_tokens": 768, "prefill_step_size": 256, "temperature": 0, "verbose": False}


def prepare_text_analysis_model(model):
    disable = getattr(model, "disable_talker", None)
    if not callable(disable):
        raise ValueError("Pinned acoustic model lacks its text-only memory reduction API")
    disable()
    if getattr(model, "has_talker", True):
        raise ValueError("Speech-output branches are still resident")


def assessment_prompt(locale):
    language = {"de": "German", "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese"}.get(locale.split("-")[0])
    if language is None:
        raise ValueError("Unsupported acoustic assessment language")
    return (
        "Listen to this speech recording. Report the actual sound, not assumptions about a model. "
        f"The intended language is {language}. "
        "First transcribe the first twelve words you hear. Then assess whether the pace is slow, "
        "comfortable or fast for an audiobook, whether phrasing is smooth, and any audible distortion. "
        "Describe audible problems before assigning scores. Use the full one-to-five range; "
        "do not rate harsh, muffled, noisy or distorted speech as perfectly natural. "
        "If the regional accent is uncertain say so. Do not call silence fluent speech. "
        "Return one JSON object only, without reasoning or chat markers: heardWords (string), "
        "pace (slow/comfortable/fast), naturalness (1-5), pronunciation (1-5), phrasing (1-5), "
        "observations (specific audible details), regionalAccent and accentConfidence (low/medium/high)."
    )


def parse_assessment(raw):
    text = raw.split("</think>")[-1]
    start = text.find("{")
    if start < 0:
        raise ValueError("The audio model returned no assessment")
    result, _ = json.JSONDecoder().raw_decode(text[start:])
    if not isinstance(result, dict) or result.get("pace") not in {"slow", "comfortable", "fast"}:
        raise ValueError("Missing acoustic pace observation")
    if not isinstance(result.get("heardWords"), str) or not result["heardWords"].strip():
        raise ValueError("Missing evidence of recognized speech")
    for key in ("naturalness", "pronunciation", "phrasing"):
        if type(result.get(key)) is not int or result[key] not in range(1, 6):
            raise ValueError("Invalid acoustic score")
    for key in ("observations", "regionalAccent"):
        if not isinstance(result.get(key), str) or not result[key].strip():
            raise ValueError("Missing specific audible observations or accent uncertainty")
    if result.get("accentConfidence") not in {"low", "medium", "high"}:
        raise ValueError("Missing accent confidence")
    return result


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
    if not args.output.resolve().is_relative_to(Path(config["storage_mount"]).resolve()):
        raise SystemExit("Acoustic assessment outputs must remain on the NAS")
    if os.environ.get("LOCAL_MODEL_SESSION_TARGET") != "h3":
        raise SystemExit("Use the compute queue's managed GPU session")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from mlx_vlm import load, generate
    from mlx_vlm.prompt_utils import apply_chat_template
    import mlx.core as mx

    model, processor = load(config["model_path"], trust_remote_code=False)
    before = mx.get_active_memory()
    prepare_text_analysis_model(model)
    gc.collect()
    mx.clear_cache()
    generation = analysis_generation_options()
    runtime = {"speechOutputDisabled": True, "activeMemoryBeforeBytes": before,
               "activeMemoryAfterBytes": mx.get_active_memory(), "generation": generation,
               "protectionOverrides": False}
    args.output.with_name("runtime-audit.json").write_text(json.dumps(runtime, indent=2) + "\n")
    print(json.dumps({"phase": "analysis-ready", **runtime}), flush=True)
    reports = []
    for recording in request["payload"]["recordings"]:
        path = request["assets"][recording["asset"]]
        prompt = assessment_prompt(recording["locale"])
        # The installed Omni adapter defaults to its native generation prompt.
        # Instruct weights produced control tokens with the forced empty-think
        # suffix used by the first comparison. Do not patch shared model files.
        formatted = apply_chat_template(processor, model.config, prompt, num_audios=1)
        args.output.with_name(recording["id"] + ".prompt.txt").write_text(formatted)
        started = time.monotonic()
        result = generate(model, processor, formatted, audio=[path], **generation)
        raw = result.text
        args.output.with_name(recording["id"] + ".raw.txt").write_text(raw + "\n")
        try:
            assessment = parse_assessment(raw)
            if result.finish_reason == "length":
                raise ValueError("Truncated acoustic observation is not a completed assessment")
            status = "model-observation-requires-calibration-and-editor-audit"
        except (ValueError, TypeError, KeyError) as error:
            assessment = {"error": str(error)}
            status = "invalid-model-observation"
        reports.append({"id": recording["id"], "locale": recording["locale"], "audio": path,
                        "method": "local-audio-understanding-model", "humanListening": False,
                        "regionAndVoiceLabelsHiddenFromObserver": True,
                        "model": config["model_path"], "status": status, "assessment": assessment,
                        "seconds": time.monotonic() - started, "generation": generation,
                        "finishReason": result.finish_reason, "peakMemoryGB": result.peak_memory,
                        "promptTokens": result.prompt_tokens, "generationTokens": result.generation_tokens})
        args.output.write_text(json.dumps({"schemaVersion": 1, "recordings": reports}, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps({"id": recording["id"], "status": status, "seconds": reports[-1]["seconds"]}), flush=True)
        gc.collect()
        mx.clear_cache()
    if any(row["status"] == "invalid-model-observation" for row in reports):
        raise SystemExit("Acoustic observation failed; retained raw outputs are not a listening approval")


if __name__ == "__main__":
    main()
