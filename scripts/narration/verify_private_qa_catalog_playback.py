"""Verify the private UI playback matrix and the simulator's actual cache bytes."""

import argparse
from collections import Counter
from pathlib import Path
import re

from package_reading import file_sha256
from production_preflight import load_json
from segmented_audio_audit import write_json


PASS = re.compile(r"^CHANGDAO_PRIVATE_QA_READING_PASS ([a-z]{2}-[A-Z]{2}) (\d+) (original|interpretation)$", re.M)


def verify(plan, receipt, logs, caches):
    readings = {(r["locale"], r["chapter"], r["mode"]) for r in plan["readings"]}
    observations = Counter((locale, int(chapter), mode) for log in logs
                           for locale, chapter, mode in PASS.findall(log))
    if len(readings) != len(plan["readings"]) or observations != Counter(readings):
        raise ValueError(f"Playback matrix differs: missing={sorted(readings-observations.keys())}, "
                         f"extra={sorted(observations.keys()-readings)}, "
                         f"duplicates={sorted(key for key, n in observations.items() if n != 1)}")
    if plan["kind"] != "private-listening-qa-only" or plan["readyForAppStore"] is not False or (
            receipt["kind"], receipt["readyForAppStore"]) != ("private-listening-qa-transport", False):
        raise ValueError("This verifier accepts only private diagnostic evidence")
    assets = {entry["path"]: entry for entry in receipt["objects"]}
    plan_assets = {entry["path"]: entry for entry in plan["assets"]}
    if assets.keys() != plan_assets.keys() or len(assets) != len(receipt["objects"]) \
            or len(plan_assets) != len(plan["assets"]):
        raise ValueError("Private plan and Cloudflare receipt have different coverage")
    found, files = set(), []
    for row in plan["readings"]:
        for role in ("audio", "timeline"):
            expected = row[role]
            key, digest, byte_count = (expected[k] for k in ("path", "sha256", "bytes"))
            if re.fullmatch("[a-f0-9]{64}", digest) is None:
                raise ValueError("Invalid cache digest")
            for candidate in (assets[key], plan_assets[key]):
                if (digest, byte_count) != (candidate["sha256"], candidate["bytes"]):
                    raise ValueError("Asset mismatch in the pinned plan or receipt")
            if (assets[key]["rangeReadback"], assets[key]["unauthorized"]) != (206, 404):
                raise ValueError("Private Cloudflare receipt lacks transport verification")
            matches = [root/f"asset-{digest}"/"asset" for root in caches]
            installed = [path for path in matches if path.is_file()]
            if not installed or any(path.stat().st_size != byte_count or file_sha256(path) != digest
                                    for path in installed):
                raise ValueError(f"Installed cache bytes do not match: {key}")
            found.add(key)
            files.append({"locale": row["locale"], "chapter": row["chapter"], "mode": row["mode"],
                          "role": role, "path": key, "sha256": digest, "bytes": byte_count})
    if found != assets.keys():
        raise ValueError("Playback evidence does not cover all planned private assets")
    return {"verifiedReadings": len(readings), "verifiedObjects": len(found), "assets": files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("plan", "receipt", "output"):
        parser.add_argument("--"+key, type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True, action="append")
    parser.add_argument("--log", type=Path, required=True, action="append")
    args = parser.parse_args()
    data = verify(load_json(args.plan), load_json(args.receipt), [p.read_text() for p in args.log], args.cache)
    write_json(args.output, {"kind": "private-qa-catalog-playback-readback", "schemaVersion": 1,
        "previewPlanSHA256": file_sha256(args.plan), "cloudflareReceiptSHA256": file_sha256(args.receipt),
        "logSHA256s": [file_sha256(p) for p in args.log], "releaseApproved": False, **data})
    print(f"{data['verifiedReadings']} played; {data['verifiedObjects']} installed files matched the receipt.")


if __name__ == "__main__":
    main()
