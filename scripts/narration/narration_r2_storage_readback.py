"""Read-only Cloudflare R2 bucket attestation, separate from byte verification."""

import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlencode, urlsplit
from urllib.request import Request

from narration_r2_preflight import build_plan, on_volume, release_origin
from narration_r2_readback import edition_objects, http_transport
from production_preflight import identity, load_json, parse_json_bytes
from segmented_audio_audit import write_json


API = "https://api.cloudflare.com/client/v4"
PAGE_SIZE = 100
PAGE_LIMIT = 16
API_MAX_BYTES = 2 * 1024 * 1024
JURISDICTIONS = ("default", "eu", "us", "fedramp", "fedramp-high")


def bucket_path(account, bucket):
    if not re.fullmatch(r"[a-f0-9]{32}", account) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}[a-z0-9]", bucket):
        raise ValueError("Explicit valid Cloudflare account and R2 bucket required")
    return f"/accounts/{account}/r2/buckets/{bucket}"


def get_cloudflare(token, jurisdiction):
    if not re.fullmatch(r"[A-Za-z0-9._~-]{20,256}", token or "") or jurisdiction not in JURISDICTIONS:
        raise ValueError("Provide a read-only Cloudflare API token through CLOUDFLARE_R2_READ_TOKEN")
    send = http_transport()

    def get(path, query):
        if not re.fullmatch(r"/accounts/[a-f0-9]{32}/r2/buckets/[a-z0-9-]+/(objects|domains/custom/[a-z0-9.-]+)", path):
            raise ValueError("Unexpected Cloudflare read path")
        url = API + path + ("?" + urlencode(query) if query else "")
        request = Request(url, method="GET", headers={
            "Authorization": f"Bearer {token}", "Accept": "application/json",
            "Accept-Encoding": "identity", "cf-r2-jurisdiction": jurisdiction,
        })
        with send(request) as response:
            if response.status != 200 or response.geturl() != url:
                raise ValueError("Cloudflare read must return direct HTTP 200")
            raw = response.read(API_MAX_BYTES + 1)
            if len(raw) > API_MAX_BYTES:
                raise ValueError("Unexpectedly large Cloudflare response")
        return parse_json_bytes(raw)

    return get


def api_result(response):
    if not isinstance(response, dict) or response.get("success") is not True or response.get("errors") != []:
        raise ValueError("Cloudflare API did not return a successful result")
    return response.get("result")


def http_etag(value):
    if not isinstance(value, str) or not re.fullmatch(r'"[\x21\x23-\x7e]{1,256}"', value):
        raise ValueError("Missing or invalid strong public ETag")
    return value[1:-1]


def transport_etags(plan, report, origin, expected):
    if not isinstance(report, dict) or report.get("kind") != "narration-custom-domain-readback" \
            or type(report.get("schemaVersion")) is not int or report["schemaVersion"] != 1 \
            or report.get("transportVerified") is not True or report.get("networkWritesPerformed") is not False \
            or report.get("planSHA256") != identity(plan) or report.get("origin") != origin:
        raise ValueError("Public transport report is missing, stale or from a different origin")
    rows = report.get("objects")
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Public transport report does not cover the complete edition")
    etags = {}
    for row in rows:
        key = row["objectKey"]
        if key not in expected or key in etags:
            raise ValueError("Unexpected or duplicate public transport key")
        obj, contract = expected[key]
        if type(row["bytes"]) is not int or row["bytes"] != obj["bytes"] or row["sha256"] != obj["sha256"] \
                or type(row["rangesVerified"]) is not int or row["rangesVerified"] != len(contract["chunks"]) \
                or row.get("resumeSuffixVerified") is not any(x["size"] > 1 for x in contract["chunks"]):
            raise ValueError("Public transport evidence differs from the exact plan")
        etags[key] = http_etag(row["etag"])
    return etags


def verify_domain_binding(origin, account, bucket, get):
    path = bucket_path(account, bucket)
    host = urlsplit(origin).hostname
    binding = api_result(get(f"{path}/domains/custom/{host}", {}))
    status = binding.get("status", {}) if isinstance(binding, dict) else {}
    if not isinstance(binding, dict) or binding.get("domain") != host or binding.get("enabled") is not True \
            or status.get("ownership") != "active" or status.get("ssl") != "active":
        raise ValueError("The approved HTTPS domain is not active on this R2 bucket")
    return path


def object_pages(get, path, prefix):
    cursors, cursor = set(), None
    for page in range(1, PAGE_LIMIT + 1):
        query = {"prefix": prefix, "per_page": PAGE_SIZE}
        if cursor is not None:
            query["cursor"] = cursor
        response = get(f"{path}/objects", query)
        rows = api_result(response)
        info = response.get("result_info")
        if not isinstance(rows, list) or len(rows) > PAGE_SIZE or not isinstance(info, dict) \
                or type(info.get("is_truncated")) is not bool or info.get("delimited") not in (None, []):
            raise ValueError("Cloudflare listing has no unambiguous pagination state")
        cursor = info.get("cursor")
        if not info["is_truncated"]:
            if cursor not in (None, ""):
                raise ValueError("Terminal R2 listing unexpectedly includes a continuation cursor")
            yield page, rows
            return
        if not isinstance(cursor, str) or not 1 <= len(cursor) <= 2048 or cursor in cursors or not rows:
            raise ValueError("Missing, repeated or non-advancing R2 continuation cursor")
        cursors.add(cursor)
        yield page, rows
    raise ValueError("R2 listing exceeded the bounded pagination limit")


def verify_storage(plan, report, account, bucket, get, *, jurisdiction="default"):
    origin, expected = edition_objects(plan)
    etags = transport_etags(plan, report, origin, expected)
    path = verify_domain_binding(origin, account, bucket, get)
    manifest = plan["catalogCandidate"]["manifest"]
    prefix = f'narration/{manifest["locale"]}/{manifest["contentVersion"]}/'
    verified = {}
    for page, rows in object_pages(get, path, prefix):
        for row in rows:
            key = row.get("key")
            if key not in expected or key in verified or not key.startswith(prefix):
                raise ValueError("Unexpected or duplicate object in the versioned prefix")
            obj, _ = expected[key]
            mime = (row.get("http_metadata") or {}).get("contentType")
            if row.get("storage_class") != "Standard" or type(row.get("size")) is not int \
                    or row["size"] != obj["bytes"] or row.get("etag") != etags[key] \
                    or not isinstance(mime, str) or mime.split(";", 1)[0].strip().lower() != obj["contentType"]:
                raise ValueError(f"{key}: R2 class, size, ETag or media type differs from verified delivery")
            verified[key] = {"objectKey": key, "storageClass": "Standard", "bytes": row["size"],
                             "etag": row["etag"], "sha256": obj["sha256"]}
    if set(verified) != set(expected):
        raise ValueError("R2 listing omitted objects from the approved edition")
    return {"schemaVersion": 1, "kind": "narration-r2-storage-readback",
            "planSHA256": identity(plan), "transportReportSHA256": identity(report),
            "bucket": bucket, "account": account, "origin": origin, "jurisdiction": jurisdiction,
            "pages": page, "objectsVerified": len(verified), "storageClassVerified": True,
            "objects": [verified[key] for key in expected], "readyForApp": False, "networkWritesPerformed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mount", "request", "transport-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("confirm-edition", "confirm-origin", "account", "bucket"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--jurisdiction", choices=JURISDICTIONS, default="default")
    args = parser.parse_args()
    mount = args.mount.resolve(strict=True)
    if not mount.is_mount() or mount not in args.output.resolve().parents or args.output.exists():
        parser.error("A fresh report path on the mounted NAS is required")
    request = load_json(on_volume(args.request, mount))
    if args.confirm_edition != f'{request["locale"]}/{request["contentVersion"]}' \
            or release_origin(args.confirm_origin) != release_origin(request["baseURL"]):
        parser.error("Exact edition and origin confirmation required")
    plan = build_plan(request, mount)
    transport = load_json(on_volume(args.transport_report, mount))
    report = verify_storage(plan, transport, args.account, args.bucket,
                            get_cloudflare(os.environ.get("CLOUDFLARE_R2_READ_TOKEN"), args.jurisdiction),
                            jurisdiction=args.jurisdiction)
    write_json(args.output, report)
    print(json.dumps({key: report[key] for key in ("objectsVerified", "pages", "storageClassVerified", "readyForApp")}))


if __name__ == "__main__":
    main()
