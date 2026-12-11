"""Deliver a sparse QA stage to the private, dedicated Chang Dao bucket only."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from production_preflight import load_json
from segmented_audio_audit import write_json

ORIGIN = "https://changdao-narration-qa.blurjin.workers.dev"
BUCKET = "changdao-narration-qa"
ALLOWED = re.compile(r"v1/(de-DE|es-ES|fr-FR|it-IT|pt-PT|pt-BR)/ch\d{2}-(original|interpretation)/(audio\.m4a|cues\.json)")


def get(url, headers=None):
    try:
        with urlopen(Request(url, headers={"User-Agent": "ChangDao-QA/1", **(headers or {})}), timeout=30) as r:
            if r.url != url:
                raise ValueError("Unexpected QA redirect")
            return r.status, dict(r.headers), r.read(10_000_001)
    except HTTPError as err:
        if err.code == 404:
            return 404, {}, b""
        raise RuntimeError(f"QA HTTPS status {err.code}") from None


def transfer(node, wrangler, cfg, source, base, contract):
    key = contract["path"]
    if not ALLOWED.fullmatch(key):
        raise ValueError("Invalid QA object path")
    file = source / key
    blob = file.read_bytes()
    if len(blob) != contract["bytes"] or hashlib.sha256(blob).hexdigest() != contract["sha256"]:
        raise ValueError(f"{key}: source integrity failed")
    status, _, data = get(f"{base}/{key}")
    uploaded = False
    if status == 404:
        command = [node, wrangler, "r2", "object", "put", f"{BUCKET}/{key}", "--remote",
                   "--storage-class", "Standard", "--content-type",
                   "audio/mp4" if key.endswith(".m4a") else "application/json", "--file", str(file),
                   "--config", cfg]
        result = subprocess.run(command, capture_output=True, env={**os.environ, "WRANGLER_SEND_METRICS": "false"})
        if result.returncode:
            raise RuntimeError(f"{key}: Cloudflare upload exited {result.returncode}")
        uploaded = True
        status, _, data = get(f"{base}/{key}")
    if status != 200 or data != blob:
        raise ValueError(f"{key}: Cloudflare full readback failed; no overwrite")
    status, headers, data = get(f"{base}/{key}", {"Range": "bytes=1-8"})
    if status != 206 or headers.get("Content-Range", headers.get("content-range")) != f"bytes 1-8/{len(blob)}" \
            or data != blob[1:9]:
        raise ValueError(f"{key}: Cloudflare byte range verification failed")
    if get(f"{ORIGIN}/qa/{'0'*64}/{key}")[0] != 404:
        raise ValueError(f"{key}: Cloudflare authorization probe did not reject the request")
    return {"path": key, "sha256": contract["sha256"], "bytes": len(blob),
            "uploaded": uploaded, "rangeReadback": 206, "unauthorized": 404}


def stage(source, output, plan, base):
    output.mkdir(mode=0o700)
    app, content = output/"app", output/"content"
    app.mkdir()
    content.mkdir()
    groups = defaultdict(list)
    for reading in plan["readings"]:
        groups[reading["locale"]].append({k: reading[k] for k in
                 ("chapter", "mode", "duration", "scriptSHA256", "audio", "timeline")})
    write_json(content/"content-manifest.json", {"editions": [
        {"locale": locale, "speech": {"quotePrefix": prefix}} for locale, prefix in plan["prefixes"].items()
    ]})
    for locale, assets in groups.items():
        shutil.copyfile(source/f"chapters-{locale}.json", content/f"chapters-{locale}.json")
        file = app/f"narration-qa-{locale}.json"
        write_json(file, {"publicationStatus": "private-listening-qa-only", "manifest": {
            "schemaVersion": 1, "contentVersion": "private-qa-20261109-v1", "locale": locale,
            "voiceID": "diagnostic-pilots", "voiceName": "Provisional narration",
            "baseURL": base, "assets": assets}})
        file.chmod(0o600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "secrets", "stage", "receipt"):
        parser.add_argument("--"+key, type=Path, required=True)
    for key in ("node", "wrangler", "config"):
        parser.add_argument("--"+key, required=True)
    args = parser.parse_args()
    if not args.source.resolve(strict=True).is_relative_to(Path("/Volumes/local")) or not Path("/Volumes/local").is_mount():
        raise ValueError("Source must stay on the mounted NAS")
    plan = load_json(args.source/"preview-plan.json")
    key = load_json(args.secrets)["QA_KEY"]
    if not re.fullmatch("[0-9a-f]{64}", key) or plan["kind"] != "private-listening-qa-only" \
            or plan["readyForAppStore"] is not False:
        raise ValueError("Invalid diagnostic plan")
    base = f"{ORIGIN}/qa/{key}"
    if not args.stage.exists():
        stage(args.source, args.stage, plan, base)
    if args.receipt.exists():
        raise ValueError("Use a fresh QA receipt output")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(transfer, args.node, args.wrangler, args.config, args.source, base, asset)
                   for asset in plan["assets"]]
        results = [future.result() for future in futures]
    write_json(args.receipt, {"schemaVersion": 1, "kind": "private-listening-qa-transport",
                              "bucket": BUCKET, "objects": results, "readyForAppStore": False})
    print(f"Verified {len(results)} private QA objects ({sum(r['uploaded'] for r in results)} new).")


if __name__ == "__main__":
    main()
