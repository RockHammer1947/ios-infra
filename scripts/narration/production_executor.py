#!/usr/bin/env python3
"""Prepare, then execute one approved local narration in the managed GPU queue.

Planning never registers/enqueues/starts providers. Rendering remains raw audio
awaiting independent ASR, cues and listening acceptance, not app publication.
Declared runtime dependencies and complete model trees are checked again at
execution; this is not a sandbox or an authentication system for human reviews.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import uuid

from local_tts_runner import validated_payload as qwen_payload
from moss_tts_runner import validated_payload as moss_payload
from production_preflight import (EDITIONS, PinnedJSONReader, acceptance_runtime, build_plan, identity, inventory, job_identity,
    load_json, pin, receipt_decision, require_object, runtime_identity, verified_pin, version_one, within)


ENGINE_RUNNERS = {"qwen": "local_tts_runner.py", "moss": "moss_tts_runner.py"}
QWEN_GUARDED_RUNNER = "guarded_tts_runner.py"
CONTROLLER_DEPENDENCIES = tuple(Path(__file__).with_name(name) for name in (
    "production_executor.py", "production_preflight.py", "validate_editorial_pilots.py",
    "segmented_audio_audit.py", "audit_audio.py", "localize_content.py", "editorial_terminology.py",
    "local_tts_runner.py", "moss_tts_runner.py", "edition_terminology.json"))
INPUT_KEYS = {"book", "coreMap", "acceptance", "executorConfig"}
PAYLOAD_KEYS = {"schemaVersion", "kind", "locale", "chapter", "mode", "jobID",
                "sourceSHA256", "scriptSHA256", "runtimeSHA256", "inputPins"}


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as output:
        json.dump(value, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write("\n")
        output.flush()
        os.fsync(output.fileno())


def config_at(path):
    path = Path(path).resolve(strict=True)
    config = require_object(load_json(path), "executor config")
    version_one(config.get("schemaVersion"), "executor config")
    if config.get("kind") != "narration-production-executor-config":
        raise ValueError("unsupported executor config")
    for key in ("storage_mount", "production_root", "python", "runner_root", "receipts_root"):
        if not isinstance(config.get(key), str) or not Path(config[key]).is_absolute():
            raise ValueError(f"executor {key} must be explicit and absolute")
    roots = config.get("runtime_roots")
    if not isinstance(roots, list) or not roots or any(not isinstance(root, str)
            or not Path(root).is_absolute() for root in roots):
        raise ValueError("explicit runtime roots are required")
    within(config["production_root"], [config["storage_mount"]], "NAS production root")
    within(config["receipts_root"], [config["production_root"]], "NAS receipts root")
    within(path, roots, "executor config")
    within(config["python"], roots, "Python executable")
    within(config["runner_root"], roots, "renderer root")
    timeout = config.get("timeout_seconds")
    if type(timeout) is not int or not 1 <= timeout <= 14400:
        raise ValueError("bounded render timeout is required")
    providers = require_object(config.get("queue_providers"), "queue provider prefixes")
    if set(providers) != set(ENGINE_RUNNERS) or any(not isinstance(value, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]{1,40}", value) for value in providers.values()):
        raise ValueError("explicit task-scoped queue provider prefixes are required")
    return config


def safe_relative(value):
    if not isinstance(value, str) or "\\" in value or not value:
        raise ValueError("invalid model-relative path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in (".", "..") for part in value.split("/")) \
            or str(path) != value or path.parts[0] == ".cache":
        raise ValueError("unsafe model-relative path")
    return path


def verify_model_closure(closure, engine_config, roots):
    """Hash every declared model file, rejecting missing/extra shards and links.

    Only top-level .cache download bookkeeping is excluded. Linked directories
    must explicitly target another complete, separately checked model bundle.
    """
    closure = require_object(closure, "model closure")
    version_one(closure.get("schemaVersion"), "model closure")
    bundles = closure.get("bundles")
    expected = {"model": Path(engine_config["model_path"]).resolve(strict=True)}
    if "tokenizer_path" in engine_config:
        expected["tokenizer"] = Path(engine_config["tokenizer_path"]).resolve(strict=True)
    if closure.get("kind") != "narration-model-closure" or not isinstance(bundles, list) \
            or len(bundles) != len(expected) or any(not isinstance(bundle, dict) for bundle in bundles) \
            or {bundle.get("role") for bundle in bundles} != set(expected):
        raise ValueError("complete model/tokenizer bundles are required")
    checked = 0
    for bundle in bundles:
        role = bundle["role"]
        root = within(bundle.get("root"), roots, "model root")
        if root != expected[role] or not root.is_dir():
            raise ValueError("model bundle root differs from the accepted configuration")
        files, links = bundle.get("files"), bundle.get("links")
        if not isinstance(files, list) or not 1 <= len(files) <= 20000 or not isinstance(links, dict):
            raise ValueError("bounded complete model file/link inventories are required")
        declared = {}
        for entry in files:
            entry = require_object(entry, "model file")
            relative = str(safe_relative(entry.get("path")))
            if set(entry) != {"path", "bytes", "sha256"} or relative in declared:
                raise ValueError("duplicate or invalid model file")
            declared[relative] = entry
        declared_links = {str(safe_relative(name)): str(Path(target).resolve(strict=True))
                          for name, target in links.items()}
        if any(target not in {str(path) for key, path in expected.items() if key != role}
               for target in declared_links.values()):
            raise ValueError("model links must point to a separately verified bundle")
        actual_files, actual_links = set(), {}
        for directory, subdirs, filenames in os.walk(root, followlinks=False):
            parent = Path(directory)
            for name in list(subdirs):
                candidate = parent / name
                if parent == root and name == ".cache":
                    subdirs.remove(name)
                elif candidate.is_symlink():
                    relative = str(candidate.relative_to(root))
                    actual_links[relative] = str(candidate.resolve(strict=True))
                    subdirs.remove(name)
            for name in filenames:
                candidate = parent / name
                # SMB may put a directory symlink in filenames even while
                # Path.is_dir()/resolve confirm its directory target. Classify
                # by the resolved object, then enforce the same explicit link
                # allowlist; never accept file links or arbitrary escape roots.
                if candidate.is_symlink():
                    target = candidate.resolve(strict=True)
                    if not target.is_dir():
                        raise ValueError("unapproved model file symlink")
                    actual_links[str(candidate.relative_to(root))] = str(target)
                    continue
                if not candidate.is_file():
                    raise ValueError("unapproved model file link or non-regular entry")
                actual_files.add(str(candidate.relative_to(root)))
        if actual_files != set(declared) or actual_links != declared_links:
            raise ValueError("model file/link inventory changed")
        for relative, entry in declared.items():
            verified_pin({**entry, "path": str(root / relative)}, [root], "model weights/configuration")
            checked += 1
    return {"bundlesChecked": len(bundles), "filesHashed": checked, "fullSHA256": True}


def renderer(runtime, config, config_path, check_models=False):
    roots, storage = config["runtime_roots"], config["production_root"]
    runtime_hash = runtime_identity(runtime, storage, roots)
    provider = load_json(runtime["provider"]["path"])
    argv = provider["argv"]
    if len(argv) != 8 or argv[2] != "--config" or argv[4:] != ["--request", "{request}", "--output", "{output}"] \
            or argv[0] != config["python"]:
        raise ValueError("only the explicit installed narration renderer protocol is supported")
    runner_root = Path(config["runner_root"]).resolve(strict=True)
    runner = within(argv[1], [runner_root], "renderer")
    guarded_qwen = runner.name == QWEN_GUARDED_RUNNER
    engines = ["qwen"] if guarded_qwen else [
        engine for engine, filename in ENGINE_RUNNERS.items() if runner.name == filename]
    if len(engines) != 1:
        raise ValueError("unrecognized local narration renderer")
    engine = engines[0]
    engine_path = within(argv[3], roots, "renderer config")
    closure_path = within(provider.get("generationClosure"), roots, "model closure")
    dependencies = {str(Path(item["path"]).resolve()) for item in runtime["dependencies"]}
    required = {str(path.resolve()) for path in (runner, engine_path, closure_path, Path(config_path),
                Path(__file__), Path(__file__).with_name("production_preflight.py"), Path(config["python"]))}
    required.update(str(path.resolve()) for path in CONTROLLER_DEPENDENCIES)
    if guarded_qwen:
        # The reviewed guard imports its sibling. Do not substitute an
        # experimental runner or silently fall back to the plain variant.
        sibling = runner.with_name(ENGINE_RUNNERS["qwen"])
        if runner.parent != runner_root or sibling.resolve(strict=True) != sibling \
                or not sibling.is_file() or str(sibling) not in dependencies:
            raise ValueError("guarded Qwen requires the pinned sibling base renderer")
        required.add(str(Path(__file__).with_name(QWEN_GUARDED_RUNNER).resolve(strict=True)))
    virtualenv_config = Path(config["python"]).parent.parent / "pyvenv.cfg"
    if virtualenv_config.is_file():
        required.add(str(virtualenv_config.resolve()))
    if not required <= dependencies:
        raise ValueError("renderer, interpreter, controller/config and model closure must be accepted dependencies")
    engine_config = require_object(load_json(engine_path), "renderer config")
    if Path(engine_config["storage_mount"]).resolve() != Path(config["storage_mount"]).resolve() \
            or Path(engine_config["production_root"]).resolve() != Path(storage).resolve():
        raise ValueError("renderer must write only to the configured NAS root")
    if engine == "qwen" and runtime["voiceID"] not in {"Ryan", "Aiden", "Serena", "Vivian"}:
        raise ValueError("Qwen requires an explicit supported accepted voice")
    if engine == "moss" and (runtime["voiceID"] != "MOSS-Aiden-synthetic-reference"
                            or "reference_audio" not in runtime["assets"]):
        raise ValueError("MOSS requires the accepted synthetic reference identity")
    resources = require_object(provider.get("resources"), "renderer resources")
    reserve = resources.get("min_available_gib")
    if resources.get("device") != "gpu" or isinstance(reserve, bool) \
            or not isinstance(reserve, (int, float)) or not math.isfinite(reserve) or not 4 <= reserve <= 64:
        raise ValueError("the accepted GPU memory reserve must be retained")
    if guarded_qwen and reserve < 24:
        raise ValueError("guarded Qwen requires its reviewed 24 GiB memory reserve or higher")
    if check_models:
        verify_model_closure(load_json(closure_path), engine_config, roots)
    wrapper = {"protocol": 1, "id": config["queue_providers"][engine] + "-" + runtime_hash[:12],
        "label": "Chang Dao approved raw narration · " + engine, "revision": runtime_hash,
        "argv": [config["python"], str(Path(__file__).resolve()),
                 "--config", str(Path(config_path).resolve()), "--request", "{request}", "--output", "{output}"],
        "dependencies": sorted(dependencies | {str(Path(runtime["provider"]["path"]).resolve())}),
        "resources": {"device": "gpu", "min_available_gib": reserve},
        "output": "audio.wav", "output_kind": "audio"}
    return {"engine": engine, "guardedQwen": guarded_qwen, "argv": argv,
            "runtimeSHA256": runtime_hash, "wrapper": wrapper}


def prepare_batches(book, core_map, acceptance_path, config_path, *, pilot_locale=None, edition_locale=None):
    if pilot_locale is not None and (not isinstance(pilot_locale, str) or pilot_locale not in EDITIONS):
        raise ValueError("pilot locale must be one of the six new editions")
    if edition_locale is not None and (not isinstance(edition_locale, str) or edition_locale not in EDITIONS):
        raise ValueError("edition locale must be one of the six new editions")
    if pilot_locale is not None and edition_locale is not None:
        raise ValueError("pilot and edition scopes are mutually exclusive")
    config = config_at(config_path)
    root, roots = config["production_root"], config["runtime_roots"]
    inputs = {"book": pin(book, within(book, roots, "Chinese source").parent),
              "coreMap": pin(core_map, root), "acceptance": pin(acceptance_path, root),
              "executorConfig": pin(config_path, within(config_path, roots, "executor config").parent)}
    approval_reader = PinnedJSONReader()
    try:
        _, approvals = approval_reader.read(acceptance_path, [root], expected=inputs["acceptance"])
    except ValueError as error:
        raise ValueError(f"production acceptance: {error}") from error
    source = inventory(book, core_map, root)
    if source["chineseBook"] != inputs["book"] or source["coreMap"] != inputs["coreMap"]:
        raise ValueError("book or core map changed while planning")
    plan = build_plan(source, approvals, config["receipts_root"], root, roots)
    selected = plan["items"]
    scope = {"kind": "all-approved-readings"}
    if pilot_locale is not None:
        selected = [item for item in selected if item["locale"] == pilot_locale and item["chapter"] == 1]
        scope = {"kind": "first-chapter-pilot", "locale": pilot_locale, "chapter": 1}
    if edition_locale is not None:
        selected = [item for item in selected if item["locale"] == edition_locale]
        scope = {"kind": "one-edition", "locale": edition_locale}
    scope.update(reused=sum(item["action"] == "reuse-render" for item in selected),
                 blocked=sum(item["action"] == "blocked" for item in selected))
    providers, jobs, descriptors = {}, [], {}
    for item in selected:
        if item["action"] != "render-new-attempt":
            continue
        runtime = approvals["editions"][item["locale"]]["runtime"]
        runtime_hash = item["runtimeSHA256"]
        if runtime_hash not in descriptors:
            descriptors[runtime_hash] = renderer(runtime, config, config_path)
        descriptor = descriptors[runtime_hash]
        wrapper = descriptor["wrapper"]
        if wrapper["id"] in providers and providers[wrapper["id"]] != wrapper:
            raise ValueError("conflicting production queue provider identity")
        providers[wrapper["id"]] = wrapper
        payload = {"schemaVersion": 1, "kind": "approved-narration-render", "inputPins": inputs,
                   **{key: item[key] for key in ("locale", "chapter", "mode", "jobID",
                                               "sourceSHA256", "scriptSHA256", "runtimeSHA256")}}
        request = {"schema_version": 1, "provider": wrapper["id"], "profile": "default", "payload": payload,
                   "assets": {key: value["path"] for key, value in inputs.items()}}
        if len(json.dumps(request, ensure_ascii=False).encode()) > 256 * 1024:
            raise ValueError("production request exceeds the queue limit")
        jobs.append({"title": f"Chang Dao · {item['locale']} · ch{item['chapter']:02d} · {item['mode']}",
                     "request": request})
    batches = [{"schema_version": 1, "jobs": jobs[index:index + 500]} for index in range(0, len(jobs), 500)]
    if any(len(json.dumps(batch, ensure_ascii=False).encode()) > 4 * 1024 * 1024 for batch in batches):
        raise ValueError("production batch exceeds the queue byte limit")
    try:
        approval_reader.verify_unchanged()
    except ValueError as error:
        raise ValueError(f"production acceptance: {error}") from error
    scope["planned"] = len(jobs)
    return {"schemaVersion": 1, "kind": "narration-production-prepared-not-submitted", "preflight": plan,
            "renderScope": scope, "batches": batches, "providerManifests": providers,
            "queueSubmitted": False, "readyForApp": False}


def resolve_execution(request, config, config_path):
    spec = require_object(request.get("spec"), "queue attempt spec")
    payload = require_object(spec.get("payload"), "production payload")
    version_one(payload.get("schemaVersion"), "production payload")
    if set(payload) != PAYLOAD_KEYS or payload.get("kind") != "approved-narration-render":
        raise ValueError("only pinned approved-script requests are accepted; no free-text overrides")
    inputs = require_object(payload.get("inputPins"), "execution inputs")
    if set(inputs) != INPUT_KEYS:
        raise ValueError("all production input pins are required")
    storage, roots = config["production_root"], config["runtime_roots"]
    files = {key: verified_pin(value, [storage] if key in ("coreMap", "acceptance") else roots, key)
             for key, value in inputs.items()}
    if files["executorConfig"]["path"] != str(Path(config_path).resolve()) \
            or spec.get("assets") != {key: value["path"] for key, value in files.items()}:
        raise ValueError("attempt assets/config do not match their pinned inputs")
    source = inventory(files["book"]["path"], files["coreMap"]["path"], storage)
    locale = payload.get("locale")
    if locale not in source["editions"]:
        raise ValueError("unknown narration edition")
    approvals = load_json(files["acceptance"]["path"])
    version_one(approvals.get("schemaVersion"), "production acceptance")
    if approvals.get("kind") != "narration-production-acceptance":
        raise ValueError("unsupported production acceptance")
    edition = source["editions"][locale]
    runtime, runtime_hash = acceptance_runtime(edition, approvals.get("editions", {}).get(locale),
                                              locale, storage, roots)
    selected = [item for item in edition["items"] if type(payload.get("chapter")) is int
                and item["chapter"] == payload["chapter"] and item["mode"] == payload.get("mode")]
    if len(selected) != 1:
        raise ValueError("unique canonical chapter/mode is required")
    item = selected[0]
    if payload.get("jobID") != job_identity(item, runtime_hash) or payload.get("runtimeSHA256") != runtime_hash \
            or any(payload.get(key) != item[key] for key in ("sourceSHA256", "scriptSHA256")):
        raise ValueError("queued source/script/runtime identity is stale")
    descriptor = renderer(runtime, config, config_path, check_models=True)
    if spec.get("provider") != descriptor["wrapper"]["id"] \
            or spec.get("manifest") != descriptor["wrapper"]:
        raise ValueError("managed queue wrapper/resources do not match the accepted runtime")
    return item, runtime, descriptor


def copy_new(source_pin, target, root):
    target = Path(target)
    with Path(source_pin["path"]).open("rb") as source, target.open("xb") as output:
        shutil.copyfileobj(source, output, 1024 * 1024)
        output.flush()
        os.fsync(output.fileno())
    actual = pin(target, root)
    if actual["sha256"] != source_pin["sha256"] or actual["bytes"] != source_pin["bytes"]:
        raise ValueError("reused raw render changed while being copied")


def execute_request(request, output, config_path, *, session_target=None, mounted=os.path.ismount, run=subprocess.run):
    config = config_at(config_path)
    if session_target != "h3" or not mounted(config["storage_mount"]):
        raise ValueError("mounted NAS and the managed shared GPU session are required")
    root = config["production_root"]
    output = within(output, [root], "raw output")
    if output.name != "audio.wav":
        raise ValueError("dedicated audio.wav queue output required")
    metadata = output.with_suffix(".narration.json")
    internal_request = output.with_suffix(".production-request.json")
    sidecar = output.with_suffix(".render-receipt.json")
    if any(path.exists() for path in (output, metadata, internal_request, sidecar)):
        raise FileExistsError("attempt already has outputs; preserve it and use a new queue attempt")
    item, runtime, descriptor = resolve_execution(request, config, config_path)
    from production_preflight import find_render
    previous = find_render(config["receipts_root"], item, descriptor["runtimeSHA256"], runtime["voiceID"], root)
    payload = {"locale": item["locale"], "chapter": item["chapter"], "mode": item["mode"],
               "text": "\n".join(item["lines"]), "seed": 42, "voice": runtime["voiceID"],
               "sourceSHA256": item["sourceSHA256"], "scriptSHA256": item["scriptSHA256"],
               "purpose": "production-raw-render-awaiting-independent-audit"}
    (qwen_payload if descriptor["engine"] == "qwen" else moss_payload)(payload)
    if descriptor["guardedQwen"]:
        from guarded_tts_runner import bounded_chunks
        bounded_chunks(payload["text"])
    write_new(internal_request, {"spec": {"payload": payload,
        "assets": {key: value["path"] for key, value in runtime["assets"].items()}}})
    action = "rendered-awaiting-audit"
    if previous["action"] == "reuse-render":
        copy_new(previous["files"]["audio"], output, root)
        copy_new(previous["files"]["metadata"], metadata, root)
        action = "reuse-render"
    else:
        argv = [str(internal_request) if arg == "{request}" else str(output) if arg == "{output}" else arg
                for arg in descriptor["argv"]]
        env = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}
        result = run(argv, check=True, timeout=config["timeout_seconds"], env=env)
        if result.returncode != 0:
            raise subprocess.CalledProcessError(result.returncode, argv)
    # An edit during generation cannot be silently bound to the old approval.
    resolve_execution(request, config, config_path)
    receipt = {"schemaVersion": 1, "kind": "narration-render-receipt", "status": "rendered-awaiting-audit",
        "jobID": job_identity(item, descriptor["runtimeSHA256"]),
        **{key: item[key] for key in ("locale", "chapter", "mode", "sourceSHA256", "scriptSHA256")},
        "runtimeSHA256": descriptor["runtimeSHA256"],
        "files": {"audio": pin(output, root), "metadata": pin(metadata, root)},
        "capturedAt": datetime.now(timezone.utc).isoformat(), "reusedRawRender": action == "reuse-render",
        "contentOrListeningApproved": False, "readyForApp": False}
    check = receipt_decision(receipt, item, descriptor["runtimeSHA256"], runtime["voiceID"], root)
    if check["action"] != "reuse-render":
        raise ValueError("raw narration failed completion checks: " + check["reason"])
    write_new(sidecar, receipt)
    catalog = within(Path(config["receipts_root"]) / receipt["jobID"] / (uuid.uuid4().hex + ".json"),
                     [root], "append-only receipt")
    write_new(catalog, receipt)
    return {"action": action, "receiptPath": str(catalog), "rawOutput": str(output),
            "contentOrListeningApproved": False, "readyForApp": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--request", type=Path)
    mode.add_argument("--plan", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--book", type=Path)
    parser.add_argument("--core-map", type=Path)
    parser.add_argument("--acceptance", type=Path)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--pilot-locale", choices=tuple(EDITIONS),
                       help="plan only chapter 1 Text and Reflection for one accepted region")
    scope.add_argument("--edition-locale", choices=tuple(EDITIONS),
                       help="plan one accepted region's 81 chapters; never enqueue other languages")
    args = parser.parse_args()
    if not args.plan and (args.pilot_locale is not None or args.edition_locale is not None):
        parser.error("Locale scopes are only valid with --plan")
    config = config_at(args.config)
    if not os.path.ismount(config["storage_mount"]):
        raise ValueError("NAS is not mounted; no local fallback")
    if args.plan:
        if not all((args.book, args.core_map, args.acceptance)):
            raise ValueError("planning requires book, core map and acceptance inputs")
        output = within(args.output, [config["production_root"]], "plan output")
        result = prepare_batches(args.book, args.core_map, args.acceptance, args.config,
                                 pilot_locale=args.pilot_locale, edition_locale=args.edition_locale)
        write_new(output, result)
        print(json.dumps({"plan": str(output), "batches": len(result["batches"]),
                          "jobs": sum(len(batch["jobs"]) for batch in result["batches"]),
                          "renderScope": result["renderScope"],
                          "queueSubmitted": False, "readyForApp": False}))
    else:
        print(json.dumps(execute_request(load_json(args.request), args.output, args.config,
              session_target=os.environ.get("LOCAL_MODEL_SESSION_TARGET"))))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        print(f"Production narration failed: {error}", file=sys.stderr)
        sys.exit(1)
