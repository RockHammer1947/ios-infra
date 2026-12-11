"""Dry-run or conditionally create one fully approved R2 narration edition."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from narration_r2_preflight import LOCALES, build_plan, on_volume
from narration_r2_readback import edition_objects
from narration_r2_storage_readback import (
    bucket_path, get_cloudflare, object_pages, verify_domain_binding,
)
from production_preflight import MAX_JSON_BYTES, identity, load_json, parse_json_bytes, require_hash
from segmented_audio_audit import write_json


CACHE_CONTROL = "public, max-age=31536000, immutable, no-transform"
S3_JURISDICTIONS = ("default", "eu", "us", "fedramp")


class S3Failure(ValueError):
    def __init__(self, operation, status):
        self.status = status
        super().__init__(f"R2 {operation} did not succeed (HTTP {status or 'unavailable'})")


def target_identity(account, bucket, jurisdiction, origin):
    bucket_path(account, bucket)
    if jurisdiction not in S3_JURISDICTIONS:
        raise ValueError("Explicit supported R2 jurisdiction required")
    return {"account": account, "bucket": bucket, "jurisdiction": jurisdiction, "origin": origin}


def delivery_intent(request, mount, account, bucket, jurisdiction):
    plan = build_plan(request, mount)
    origin, expected = edition_objects(plan)
    approval = on_volume(request["approval"]["path"], mount)
    if approval.stat().st_size > MAX_JSON_BYTES:
        raise ValueError("Approval record exceeds the bounded size")
    raw = approval.read_bytes()
    if sha256(raw).hexdigest() != plan["approvalSHA256"]:
        raise ValueError("Approval changed after package verification")
    record = parse_json_bytes(raw)
    for name in ("sourceEditionSHA256", "runtimeSHA256"):
        require_hash(record.get(name), f"delivery approval {name}")
    manifest = plan["catalogCandidate"]["manifest"]
    target = target_identity(account, bucket, jurisdiction, origin)
    return plan, expected, target, {
        "schemaVersion": 1, "kind": "narration-r2-upload-intent",
        "planSHA256": identity(plan), "targetSHA256": identity(target), "target": target,
        "locale": manifest["locale"], "contentVersion": manifest["contentVersion"],
        "storageClass": "Standard", "objects": len(expected),
        "bytes": sum(row["bytes"] for row, _ in expected.values()),
        "networkWritesPerformed": False, "readyForApp": False,
    }


def require_confirmation(intent, plan_sha, target_sha):
    if plan_sha != intent["planSHA256"] or target_sha != intent["targetSHA256"]:
        raise ValueError("Execution requires exact plan and target SHA-256 from the dry run")


def object_bytes(row, mount):
    path = on_volume(row["source"], mount)
    if path.suffix not in (".m4a", ".json") or path.stat().st_size != row["bytes"]:
        raise ValueError("Approved local object size/type changed")
    with path.open("rb") as stream:
        payload = stream.read(row["bytes"] + 1)
    if len(payload) != row["bytes"] or sha256(payload).hexdigest() != row["sha256"]:
        raise ValueError("Approved local object bytes changed")
    return payload


def existing_bytes(s3, bucket, row):
    try:
        reply = s3("get_object", Bucket=bucket, Key=row["objectKey"])
    except S3Failure as exc:
        if exc.status == 404:
            return False
        raise
    body = reply["Body"]
    try:
        content_type = reply.get("ContentType")
        if reply.get("ContentLength") != row["bytes"] or not isinstance(content_type, str) \
                or content_type.split(";", 1)[0].strip().lower() != row["contentType"] \
                or reply.get("StorageClass") not in (None, "STANDARD") \
                or reply.get("ContentEncoding") not in (None, "identity"):
            raise ValueError("Existing object has conflicting size, media type or storage class")
        digest = sha256()
        remaining = row["bytes"]
        while remaining:
            chunk = body.read(min(remaining, 1_048_576))
            if not chunk or len(chunk) > remaining:
                raise ValueError("Existing object length differs from the approved bytes")
            digest.update(chunk)
            remaining -= len(chunk)
        if body.read(1) or digest.hexdigest() != row["sha256"]:
            raise ValueError("Existing object digest differs; no overwrite permitted")
    finally:
        body.close()
    return True


def execute_delivery(plan, target, mount, s3, get_binding):
    origin, expected = edition_objects(plan)
    manifest = plan["catalogCandidate"]["manifest"]
    if manifest["locale"] not in LOCALES:
        raise ValueError("This path never uploads the English model or its files")
    bucket = target["bucket"]
    if target != target_identity(target["account"], bucket, target["jurisdiction"], origin):
        raise ValueError("Upload target differs from the approved delivery origin")
    path = verify_domain_binding(origin, target["account"], bucket, get_binding)
    prefix = f'narration/{manifest["locale"]}/{manifest["contentVersion"]}/'
    listed = set()
    for _, records in object_pages(get_binding, path, prefix):
        for record in records:
            key = record["key"]
            if key not in expected or key in listed:
                raise ValueError("The version prefix contains unexpected or duplicate objects; no writes made")
            row, _ = expected[key]
            if record.get("storage_class") != "Standard" or record.get("size") != row["bytes"]:
                raise ValueError("A listed object does not match the approved size or R2 Standard class")
            listed.add(key)
    rows = list(expected.values())
    present = set()
    # Resolve every preexisting conflict before the first attempted write.
    for row, _ in rows:
        key = row["objectKey"]
        try:
            if existing_bytes(s3, bucket, row):
                present.add(key)
            elif key in listed:
                raise ValueError("Listing and authenticated object read disagree")
        except (ValueError, OSError) as exc:
            raise ValueError(f"{key}: {exc}") from exc
    results, attempted = [], 0
    for row, _ in rows:
        key = row["objectKey"]
        action = "verified-existing"
        if key not in present:
            try:
                body = object_bytes(row, mount)
                attempted += 1
                try:
                    s3("put_object", Bucket=bucket, Key=key, Body=body, IfNoneMatch="*",
                       ContentType=row["contentType"], CacheControl=CACHE_CONTROL,
                       StorageClass="STANDARD")
                    action = "conditionally-created"
                except S3Failure as exc:
                    if exc.status not in (409, 412) or not existing_bytes(s3, bucket, row):
                        raise
                    action = "verified-concurrent-create"
            except (ValueError, OSError) as exc:
                raise ValueError(f"{key}: {exc}; stopped after {len(results)} objects; "
                                 "recheck the same plan before retrying") from exc
        results.append({"objectKey": key, "sha256": row["sha256"], "bytes": row["bytes"], "action": action})
    return {"schemaVersion": 1, "kind": "narration-r2-upload-receipt",
            "planSHA256": identity(plan), "targetSHA256": identity(target), "target": target,
            "objects": results, "conditionalPutsAttempted": attempted,
            "networkWritesPerformed": attempted > 0, "requiresR2Readback": True,
            "storageClassVerified": False, "readyForApp": False}


def s3_adapter(target):
    """No default AWS credentials, redirects, bucket creation or unconditional writes."""
    access = os.environ.get("CHANGDAO_R2_ACCESS_KEY_ID", "")
    secret = os.environ.get("CHANGDAO_R2_SECRET_ACCESS_KEY", "")
    if not re.fullmatch(r"[A-Za-z0-9]{16,128}", access) or not re.fullmatch(r"[A-Za-z0-9/+_-]{32,256}", secret):
        raise ValueError("Load the scoped R2 S3 credentials through the documented environment variables")
    try:
        import boto3
        from botocore.config import Config
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError as exc:
        raise ValueError("A release environment with a recent boto3/botocore installation is required") from exc
    jurisdiction = target["jurisdiction"]
    endpoint = target["account"] + ("" if jurisdiction == "default" else f".{jurisdiction}")
    client = boto3.client("s3", endpoint_url=f"https://{endpoint}.r2.cloudflarestorage.com", region_name="auto",
                          aws_access_key_id=access, aws_secret_access_key=secret,
                          config=Config(signature_version="s3v4", s3={"addressing_style": "path",
                                                                      "payload_signing_enabled": True},
                                        retries={"total_max_attempts": 1}, connect_timeout=10, read_timeout=60,
                                        proxies={}, request_checksum_calculation="when_required",
                                        response_checksum_validation="when_required"))
    put = client.meta.service_model.operation_model("PutObject")
    if "IfNoneMatch" not in put.input_shape.members:
        raise ValueError("Installed S3 client does not support conditional PutObject")
    # Do not carry S3 credentials to any endpoint chosen by a redirect handler.
    trusted_host = f"{endpoint}.r2.cloudflarestorage.com"
    def guard(request, **_):
        url = urlsplit(request.url)
        if url.scheme != "https" or url.netloc != trusted_host:
            raise ValueError("S3 request left the exact approved R2 endpoint")

    client.meta.events.register("before-send.s3", guard)

    def send(operation, **arguments):
        if operation not in ("get_object", "put_object") or arguments.get("Bucket") != target["bucket"] \
                or (operation == "put_object" and arguments.get("IfNoneMatch") != "*"):
            raise ValueError("Only exact-target reads and conditional creates are permitted")
        try:
            result = getattr(client, operation)(**arguments)
            status = result.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if status != 200:
                if operation == "get_object" and result.get("Body") is not None:
                    result["Body"].close()
                raise S3Failure(operation, status)
            return result
        except ClientError as exc:
            raise S3Failure(operation, exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")) from None
        except BotoCoreError:
            raise S3Failure(operation, None) from None

    return send


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    for field in ("account", "bucket"):
        parser.add_argument("--" + field, required=True)
    parser.add_argument("--jurisdiction", choices=S3_JURISDICTIONS, default="default")
    parser.add_argument("--confirm-plan-sha256")
    parser.add_argument("--confirm-target-sha256")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        mount = args.mount.resolve(strict=True)
        if not mount.is_mount():
            raise ValueError("A mounted NAS is required")
        request = load_json(on_volume(args.request, mount))
        plan, _, target, intent = delivery_intent(request, mount, args.account, args.bucket, args.jurisdiction)
        if not args.execute:
            if args.receipt or args.confirm_plan_sha256 or args.confirm_target_sha256:
                raise ValueError("Execution options require --execute")
            print(json.dumps(intent, ensure_ascii=False))
            return
        require_confirmation(intent, args.confirm_plan_sha256, args.confirm_target_sha256)
        if args.receipt is None:
            raise ValueError("Execution requires a fresh NAS receipt path")
        receipt = args.receipt.resolve()
        if mount not in receipt.parents or not receipt.parent.is_dir() or receipt.exists():
            raise ValueError("Execution requires a fresh NAS receipt path")
        get_binding = get_cloudflare(os.environ.get("CLOUDFLARE_R2_READ_TOKEN"), args.jurisdiction)
        report = execute_delivery(plan, target, mount, s3_adapter(target), get_binding)
        write_json(receipt, report)
        print(json.dumps({k: report[k] for k in ("conditionalPutsAttempted", "requiresR2Readback", "readyForApp")}))
    except (KeyError, AttributeError, TypeError, ValueError, OSError) as exc:
        parser.exit(1, f"Narration R2 delivery stopped: {exc}\n")


if __name__ == "__main__":
    main()
