"""Read-only custom-domain verification of a complete, already approved R2 plan."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from narration_r2_preflight import IDENTITIES, build_plan, on_volume, reading_identity, release_origin
from production_preflight import identity, load_json, require_hash
from segmented_audio_audit import write_json


CHUNK_LIMIT = 1_048_576
OBJECT_LIMIT = 256 * CHUNK_LIMIT


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def http_transport():
    # No redirects, proxy credentials, cookies, or R2 management tokens.
    opener = build_opener(ProxyHandler({}), NoRedirect())

    def request(req):
        try:
            return opener.open(req, timeout=12)
        except URLError as exc:
            status = getattr(exc, "code", None)
            if hasattr(exc, "close"):
                exc.close()
            raise ValueError(f"{req.get_method()} failed ({status or 'connection error'})") from exc

    return request


def contract_chunks(contract):
    size = contract.get("bytes")
    chunks = contract.get("chunks")
    require_hash(contract.get("sha256"), "object")
    if type(size) is not int or not 0 < size <= OBJECT_LIMIT or not isinstance(chunks, list) \
            or not 1 <= len(chunks) <= OBJECT_LIMIT // CHUNK_LIMIT:
        raise ValueError("Invalid or oversized download contract")
    cursor = 0
    for chunk in chunks:
        if type(chunk.get("offset")) is not int or chunk["offset"] != cursor \
                or type(chunk.get("size")) is not int or not 0 < chunk["size"] <= CHUNK_LIMIT:
            raise ValueError("Download chunks must be contiguous and bounded")
        require_hash(chunk.get("sha256"), "chunk")
        cursor += chunk["size"]
    if cursor != size:
        raise ValueError("Download chunks do not cover the object")
    return chunks


def single_header(response, name, required=True):
    values = response.headers.get_all(name) or []
    if len(values) > 1 or (required and len(values) != 1):
        raise ValueError(f"Missing or duplicate {name}")
    return values[0].strip() if values else None


def check_response(response, url, status, size, content_type):
    if response.status != status or response.geturl() != url:
        raise ValueError(f"Expected direct HTTP {status}")
    content_length = single_header(response, "Content-Length")
    if not re.fullmatch(r"[0-9]{1,12}", content_length) or int(content_length) != size:
        raise ValueError("Unexpected Content-Length")
    if single_header(response, "Content-Type").split(";", 1)[0].strip().lower() != content_type:
        raise ValueError("Unexpected Content-Type")
    if single_header(response, "Content-Encoding", required=False) not in (None, "identity"):
        raise ValueError("Transformed HTTP body cannot prove exact bytes")
    etag = single_header(response, "ETag")
    if not re.fullmatch(r'"[\x21\x23-\x7e]{1,256}"', etag):
        raise ValueError("A strong ETag is required for immutable byte-range verification")
    return etag


def verify_object(url, contract, content_type, send):
    chunks = contract_chunks(contract)
    total = contract["bytes"]
    # Use the same representation preferences as the iOS ranged downloader.
    headers = {"Accept": "application/octet-stream", "Accept-Encoding": "identity"}
    with send(Request(url, headers=headers, method="HEAD")) as response:
        etag = check_response(response, url, 200, total, content_type)

    def get_range(start, count):
        end = start + count - 1
        with send(Request(url, headers={**headers, "Range": f"bytes={start}-{end}"}, method="GET")) as response:
            if check_response(response, url, 206, count, content_type) != etag:
                raise ValueError("ETag changed during download verification")
            if single_header(response, "Content-Range") != f"bytes {start}-{end}/{total}":
                raise ValueError("Unexpected Content-Range")
            try:
                data = response.read(count + 1)
            except OSError as exc:
                raise ValueError("Range response could not be read") from exc
            if len(data) != count:
                raise ValueError("Truncated or oversized range")
            return data

    largest = max(chunks, key=lambda row: row["size"])
    suffix = largest["size"] > 1
    expected_suffix = b""
    digest = sha256()
    for chunk in chunks:
        data = get_range(chunk["offset"], chunk["size"])
        if sha256(data).hexdigest() != chunk["sha256"]:
            raise ValueError("Downloaded range SHA-256 differs from the plan")
        if suffix and chunk is largest:
            expected_suffix = data[chunk["size"] // 2:]
        digest.update(data)
    if digest.hexdigest() != contract["sha256"]:
        raise ValueError("Reconstructed object SHA-256 differs from the plan")

    if suffix:
        start = largest["offset"] + largest["size"] // 2
        if get_range(start, len(expected_suffix)) != expected_suffix:
            raise ValueError("Resumed suffix differs from the already verified range")
    return {"sha256": digest.hexdigest(), "bytes": total, "etag": etag,
            "rangesVerified": len(chunks), "resumeSuffixVerified": suffix}


def edition_objects(plan):
    candidate = plan["catalogCandidate"]
    manifest = candidate["manifest"]
    origin = release_origin(manifest["baseURL"])
    if plan.get("kind") != "narration-r2-offline-plan" or plan.get("readyForApp") is not False \
            or candidate["publicationStatus"] != "pending-r2-readback":
        raise ValueError("A pending approved-assets plan is required")
    rows = plan["objects"]
    objects = {item["objectKey"]: item for item in rows}
    assets = manifest["assets"]
    if len(rows) != 324 or len(objects) != 324 or len(assets) != 162 \
            or {reading_identity(a) for a in assets} != IDENTITIES:
        raise ValueError("Incomplete or duplicate edition delivery plan")
    expected = {}
    for asset in assets:
        for role, content_type, filename in (("audio", "audio/mp4", "audio.m4a"),
                                               ("timeline", "application/json", "cues.json")):
            contract = asset[role]
            contract_chunks(contract)
            key = (f'narration/{manifest["locale"]}/{manifest["contentVersion"]}/'
                   f'ch{asset["chapter"]:02d}-{asset["mode"]}/{contract["sha256"]}/{filename}')
            row = objects.get(key)
            if key in expected or key != contract["path"] or row is None or row["storageClass"] != "Standard" \
                    or row["contentType"] != content_type or row["sha256"] != contract["sha256"] \
                    or row["bytes"] != contract["bytes"] or Path(row["source"]).name != filename:
                raise ValueError("Object contract differs from the approved manifest")
            expected[key] = (row, contract)
    return origin, expected


def verify_edition(plan, send):
    origin, objects = edition_objects(plan)
    results = []
    for key, (row, contract) in objects.items():
        try:
            result = verify_object(f"{origin}/{key}", contract, row["contentType"], send)
        except (ValueError, OSError) as exc:
            raise ValueError(f"{key}: {exc}") from exc
        results.append({"objectKey": key, **result})
    return {"schemaVersion": 1, "kind": "narration-custom-domain-readback",
            "planSHA256": identity(plan), "origin": origin, "objects": results,
            "transportVerified": True, "storageClassVerified": False,
            "readyForApp": False, "networkWritesPerformed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount", required=True, type=Path)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--confirm-edition", required=True, help="Exact locale/contentVersion")
    parser.add_argument("--confirm-origin", required=True, help="Exact custom HTTPS delivery origin")
    args = parser.parse_args()
    mount = args.mount.resolve(strict=True)
    if not mount.is_mount() or mount not in args.output.resolve().parents or args.output.exists():
        parser.error("A fresh report path on the mounted NAS is required")
    request = load_json(on_volume(args.request, mount))
    if args.confirm_edition != f'{request["locale"]}/{request["contentVersion"]}' \
            or release_origin(args.confirm_origin) != release_origin(request["baseURL"]):
        parser.error("Exact edition and origin confirmation required")
    # Revalidate exact approved local packages immediately before any reads.
    report = verify_edition(build_plan(request, mount), http_transport())
    write_json(args.output, report)
    print(json.dumps({"objectsVerified": len(report["objects"]), "storageClassVerified": False,
                      "readyForApp": False}))


if __name__ == "__main__":
    main()
