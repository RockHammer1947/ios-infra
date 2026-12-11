"""Local-only verification and object planning for complete recorded editions.

This command never issues a network request, uploads a file, or creates an
approved app catalog. Release approvals must already exist outside this tool.
"""

import argparse
from hashlib import sha256
import ipaddress
import json
import math
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from delivery_pcm_check import check_delivery_pcm
from package_reading import aligned_cues, file_contract, file_sha256, verify_source
from production_preflight import MAX_JSON_BYTES, identity as canonical_hash, parse_json_bytes, require_hash
from segmented_audio_audit import write_json


LOCALES = {"de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR"}
MODES = ("original", "interpretation")
IDENTITIES = {f"{chapter}.{mode}" for chapter in range(1, 82) for mode in MODES}


def read(path):
    return json.loads(path.read_bytes())


def on_volume(value, mount):
    path = Path(value)
    if not path.is_absolute():
        raise ValueError("Inputs must remain on the designated NAS volume")
    resolved = path.resolve(strict=True)
    if mount.resolve() not in resolved.parents:
        raise ValueError("Inputs must remain on the designated NAS volume")
    return resolved


def release_origin(value):
    if not isinstance(value, str) or any(ch.isspace() for ch in value):
        raise ValueError("An explicit custom HTTPS origin is required")
    parts = urlsplit(value)
    host = parts.hostname or ""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if (parts.scheme != "https" or address is not None or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host)
            or host.endswith((".r2.dev", ".r2.cloudflarestorage.com", ".local", ".localhost"))
            or parts.netloc != host or parts.path not in ("", "/") or parts.query or parts.fragment
            or value not in (f"https://{host}", f"https://{host}/")):
        raise ValueError("Use a custom HTTPS origin without credentials or an object path")
    return f"https://{host}"


def reading_identity(reading):
    chapter, mode = reading["chapter"], reading["mode"]
    if type(chapter) is not int or not 1 <= chapter <= 81 or mode not in MODES:
        raise ValueError("Invalid chapter or reading mode")
    return f"{chapter}.{mode}"


def checked_package(directory, mount):
    """Re-derive the current cue contract from the exact NAS WAV and ASR."""
    directory = on_volume(directory, mount)
    audit_path = on_volume(directory / "package-audit.json", mount)
    audit = read(audit_path)
    reading = read(on_volume(directory / "reading.json", mount))
    identity = reading_identity(reading)
    locale, voice = audit["locale"], audit["voice"]
    if locale not in LOCALES or not isinstance(voice, str) or not voice.strip() \
            or audit["reading"] != reading or audit.get("decodeCheck") != "passed":
        raise ValueError("Invalid or changed reading package")
    pinned = {}
    for field, digest in (("sourceAudio", "sourceSHA256"), ("sourceMetadata", "sourceMetadataSHA256"),
                          ("sourceTranscript", "sourceTranscriptSHA256"), ("appScript", "appScriptFileSHA256")):
        path = on_volume(audit[field], mount)
        if file_sha256(path) != audit[digest]:
            raise ValueError(f"Pinned package evidence changed: {field}")
        pinned[field] = path
    if pinned["sourceAudio"].suffix.lower() != ".wav":
        raise ValueError("Original WAV must stay on NAS")
    script = read(pinned["appScript"])
    transcript = read(pinned["sourceTranscript"])
    metadata, passages = verify_source(pinned["sourceAudio"], pinned["sourceMetadata"], transcript)
    if metadata["locale"] != locale or metadata["voice"] != voice or script["locale"] != locale \
            or reading_identity(script) != identity or script["scriptSHA256"] != reading["scriptSHA256"]:
        raise ValueError("Package source, app script and reading identities differ")
    audio = on_volume(directory / "audio.m4a", mount)
    timeline = on_volume(directory / "cues.json", mount)
    cues = aligned_cues(metadata, transcript, script)
    if cues != read(timeline) or cues["duration"] != reading["duration"]:
        raise ValueError("Timeline is not the independently timed app script")
    prefix = f"diagnostic/{locale}/ch{reading['chapter']:02d}-{reading['mode']}"
    for field, path in (("audio", audio), ("timeline", timeline)):
        if file_contract(path, f"{prefix}/{path.name}") != reading[field]:
            raise ValueError(f"{field} bytes or resume chunk digest changed")
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(audio)], timeout=15))
    streams = probe["streams"]
    duration = float(probe["format"]["duration"])
    if len(streams) != 1 or streams[0]["codec_type"] != "audio" or streams[0]["codec_name"] != "aac" \
            or streams[0]["sample_rate"] != "24000" or streams[0]["channels"] != 1 \
            or not math.isfinite(duration) or abs(duration - cues["duration"]) > .1:
        raise ValueError("AAC encoding or duration no longer matches the package contract")
    pcm_check = None
    if locale == "fr-FR":
        pcm_check = check_delivery_pcm(pinned["sourceAudio"], audio, passages)
        if file_sha256(pinned["sourceAudio"]) != audit["sourceSHA256"] \
                or file_sha256(audio) != reading["audio"]["sha256"]:
            raise ValueError("Audio changed during PCM delivery verification")
    model = metadata.get("model")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Package must name the retained local model")
    return {"locale": locale, "voice": voice, "model": model, "reading": reading,
            "segmentSequenceSHA256": canonical_hash([segment["text"] for segment in cues["segments"]]),
            "packageAuditSHA256": file_sha256(audit_path), "status": audit["status"],
            "deliveryPCMCheck": pcm_check, "readyForApp": False}


def build_plan(request, mount):
    locale, version = request["locale"], request["contentVersion"]
    if type(request.get("schemaVersion")) is not int or request["schemaVersion"] != 1 \
            or locale not in LOCALES or not isinstance(version, str) \
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version) \
            or request.get("storageClass") != "Standard":
        raise ValueError("Expected a versioned new narration locale using R2 Standard")
    base_url = release_origin(request["baseURL"])
    items = request["packages"]
    if not isinstance(items, list) or len(items) != len(IDENTITIES):
        raise ValueError("A complete book requires both readings for all 81 chapters")
    paths = [on_volume(path, mount) for path in items]
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate narration package")

    approval_pin = request["approval"]
    approval_path = on_volume(approval_pin["path"], mount)
    with approval_path.open("rb") as stream:
        approval_raw = stream.read(MAX_JSON_BYTES + 1)
    if len(approval_raw) > MAX_JSON_BYTES:
        raise ValueError("The approval record exceeds the metadata size limit")
    approval_sha = sha256(approval_raw).hexdigest()
    if approval_sha != approval_pin["sha256"]:
        raise ValueError("The approval record does not match its pin")
    decision = parse_json_bytes(approval_raw)
    if type(decision.get("schemaVersion")) is not int or decision["schemaVersion"] != 1 \
            or decision.get("decision") != "approve-exact-narration-assets" \
            or (decision["locale"], decision["contentVersion"]) != (locale, version) \
            or decision.get("contentAccepted") is not True or decision.get("listeningAccepted") is not True \
            or set(decision["readings"]) != IDENTITIES \
            or not all(isinstance(decision.get(key), str) and decision[key].strip()
                       for key in ("voiceID", "voiceName", "sourceVoice", "sourceModel")):
        raise ValueError("An existing exact edition approval is required")
    require_hash(decision.get("editorialBookSHA256"), "approved editorial book")
    approved_layout = require_hash(decision.get("speechLayoutSHA256"), "accepted speech layout")

    rows, layout = {}, {}
    for path in paths:
        package = checked_package(path, mount)
        identity = reading_identity(package["reading"])
        if identity in rows or package["locale"] != locale or package["voice"] != decision["sourceVoice"] \
                or package["model"] != decision["sourceModel"] \
                or decision["readings"][identity] != package["packageAuditSHA256"]:
            raise ValueError("Approval does not cover the exact packaged reading, model and narrator")
        rows[identity] = (path, package["reading"])
        layout[identity] = require_hash(package.get("segmentSequenceSHA256"), "exact cue segments")
    if canonical_hash(layout) != approved_layout:
        raise ValueError("Packaged cues differ from the accepted speech layout")

    objects, assets = [], []
    for chapter in range(1, 82):
        for mode in MODES:
            directory, reading = rows[f"{chapter}.{mode}"]
            asset = {key: reading[key] for key in ("chapter", "mode", "scriptSHA256", "duration")}
            for field, name, content_type in (("audio", "audio.m4a", "audio/mp4"),
                                              ("timeline", "cues.json", "application/json")):
                contract = reading[field]
                key = f"narration/{locale}/{version}/ch{chapter:02d}-{mode}/{contract['sha256']}/{name}"
                asset[field] = {**contract, "path": key}
                objects.append({"objectKey": key, "source": str(directory / name), "storageClass": "Standard",
                                "contentType": content_type, "bytes": contract["bytes"], "sha256": contract["sha256"]})
            assets.append(asset)
    manifest = {"schemaVersion": 1, "contentVersion": version, "locale": locale, "voiceID": decision["voiceID"],
                "voiceName": decision["voiceName"], "baseURL": base_url, "assets": assets}
    return {"schemaVersion": 1, "kind": "narration-r2-offline-plan", "approvalSHA256": approval_sha,
            "speechLayoutSHA256": approved_layout,
            "objects": objects, "catalogCandidate": {"publicationStatus": "pending-r2-readback", "manifest": manifest},
            "requiresR2Readback": True, "readyForApp": False, "networkWritesPerformed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount", required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--package", type=Path)
    source.add_argument("--request", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    mount = args.mount.resolve(strict=True)
    if not mount.is_mount():
        raise ValueError("Mounted NAS required")
    if args.package:
        checked = checked_package(args.package, mount)
        print(json.dumps({key: checked[key] for key in ("locale", "voice", "status", "deliveryPCMCheck", "readyForApp")}))
        return
    if not args.output or mount not in args.output.resolve().parents:
        raise ValueError("A fresh output path on the mounted NAS is required")
    plan = build_plan(read(on_volume(args.request, mount)), mount)
    write_json(args.output, plan)
    print(json.dumps({"objects": len(plan["objects"]), "requiresR2Readback": True, "readyForApp": False}))


if __name__ == "__main__":
    main()
