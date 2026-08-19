#!/usr/bin/env python3
"""Shared validation primitives for versioned remote model releases."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any, Dict, List, Tuple
from urllib.parse import urlsplit


READ_BUFFER_BYTES = 1024 * 1024
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
IDENTIFIER_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{0,127}$")
BUCKET_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$")

TOP_LEVEL_KEYS = {
    "schemaVersion",
    "release",
    "engine",
    "locale",
    "baseURL",
    "files",
    "installedSize",
}
FILE_KEYS = {"name", "object", "size", "sha256", "chunks"}
CHUNK_KEYS = {"offset", "size", "sha256"}


class ManifestValidationError(ValueError):
    """A manifest or one of its referenced files is invalid."""


def _reject_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ManifestValidationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _require_object(value: Any, location: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise ManifestValidationError(f"{location} must be an object")
    return value


def _require_exact_keys(value: Dict[str, Any], expected: set, location: str) -> None:
    missing = sorted(expected - value.keys())
    extra = sorted(value.keys() - expected)
    if missing:
        raise ManifestValidationError(f"{location} is missing keys: {', '.join(missing)}")
    if extra:
        raise ManifestValidationError(f"{location} has unsupported keys: {', '.join(extra)}")


def _require_string(value: Any, location: str) -> str:
    if not isinstance(value, str) or not value:
        raise ManifestValidationError(f"{location} must be a non-empty string")
    return value


def _require_integer(value: Any, location: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ManifestValidationError(f"{location} must be an integer >= {minimum}")
    return value


def _require_sha256(value: Any, location: str) -> str:
    digest = _require_string(value, location)
    if not SHA256_PATTERN.fullmatch(digest):
        raise ManifestValidationError(f"{location} must be a lowercase 64-character SHA-256")
    return digest


def _require_safe_relative_path(value: Any, location: str) -> str:
    path = _require_string(value, location)
    if "\\" in path or path.startswith("/"):
        raise ManifestValidationError(f"{location} must be a safe relative path")
    components = path.split("/")
    if any(component in {"", ".", ".."} for component in components):
        raise ManifestValidationError(f"{location} must be a safe relative path")
    normalized = PurePosixPath(path)
    if normalized.is_absolute() or str(normalized) != path:
        raise ManifestValidationError(f"{location} must be a safe relative path")
    return path


def _validate_base_url(value: Any) -> str:
    base_url = _require_string(value, "manifest.baseURL")
    parsed = urlsplit(base_url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not parsed.path.endswith("/")
    ):
        raise ManifestValidationError(
            "manifest.baseURL must be an HTTPS directory URL without credentials, query, or fragment"
        )
    _require_safe_relative_path(parsed.path.strip("/"), "manifest.baseURL path")
    return base_url


def _resolve_source_file(source_root: Path, relative_name: str) -> Path:
    candidate = (source_root / relative_name).resolve()
    try:
        candidate.relative_to(source_root)
    except ValueError as error:
        raise ManifestValidationError(
            f"file name must resolve inside the source directory: {relative_name}"
        ) from error
    if not candidate.is_file():
        raise ManifestValidationError(f"model file does not exist: {candidate}")
    return candidate


def load_manifest(manifest_path: Path) -> Dict[str, Any]:
    try:
        manifest_size = manifest_path.stat().st_size
    except OSError as error:
        raise ManifestValidationError(f"cannot read manifest: {error}") from error
    if manifest_size > MAX_MANIFEST_BYTES:
        raise ManifestValidationError(
            f"manifest exceeds the {MAX_MANIFEST_BYTES}-byte safety limit"
        )
    try:
        with manifest_path.open("r", encoding="utf-8") as handle:
            value = json.load(handle, object_pairs_hook=_reject_duplicate_keys)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ManifestValidationError(f"cannot parse manifest: {error}") from error
    return _require_object(value, "manifest")


def validate_manifest_schema(manifest: Dict[str, Any]) -> None:
    _require_exact_keys(manifest, TOP_LEVEL_KEYS, "manifest")
    if _require_integer(manifest["schemaVersion"], "manifest.schemaVersion", 1) != 1:
        raise ManifestValidationError("manifest.schemaVersion must equal 1")

    release = _require_string(manifest["release"], "manifest.release")
    if not IDENTIFIER_PATTERN.fullmatch(release):
        raise ManifestValidationError("manifest.release contains unsupported characters")
    _require_string(manifest["engine"], "manifest.engine")
    _require_string(manifest["locale"], "manifest.locale")
    _validate_base_url(manifest["baseURL"])

    files = manifest["files"]
    if not isinstance(files, list) or not files:
        raise ManifestValidationError("manifest.files must be a non-empty array")

    names = set()
    objects = set()
    total_size = 0
    for file_index, raw_file in enumerate(files):
        location = f"manifest.files[{file_index}]"
        file_entry = _require_object(raw_file, location)
        _require_exact_keys(file_entry, FILE_KEYS, location)
        name = _require_safe_relative_path(file_entry["name"], f"{location}.name")
        object_name = _require_safe_relative_path(file_entry["object"], f"{location}.object")
        size = _require_integer(file_entry["size"], f"{location}.size", 1)
        digest = _require_sha256(file_entry["sha256"], f"{location}.sha256")
        object_hash_prefix = object_name.split("-", 1)[0]
        if (
            len(object_hash_prefix) < 16
            or len(object_hash_prefix) > 64
            or not digest.startswith(object_hash_prefix)
        ):
            raise ManifestValidationError(
                f"{location}.object must start with a matching SHA-256 prefix of at least 16 characters"
            )
        if name in names:
            raise ManifestValidationError(f"duplicate model file name: {name}")
        if object_name in objects:
            raise ManifestValidationError(f"duplicate R2 object name: {object_name}")
        names.add(name)
        objects.add(object_name)

        chunks = file_entry["chunks"]
        if not isinstance(chunks, list) or not chunks:
            raise ManifestValidationError(f"{location}.chunks must be a non-empty array")
        expected_offset = 0
        for chunk_index, raw_chunk in enumerate(chunks):
            chunk_location = f"{location}.chunks[{chunk_index}]"
            chunk = _require_object(raw_chunk, chunk_location)
            _require_exact_keys(chunk, CHUNK_KEYS, chunk_location)
            offset = _require_integer(chunk["offset"], f"{chunk_location}.offset", 0)
            chunk_size = _require_integer(chunk["size"], f"{chunk_location}.size", 1)
            _require_sha256(chunk["sha256"], f"{chunk_location}.sha256")
            if offset != expected_offset:
                raise ManifestValidationError(
                    f"{chunk_location} must start at offset {expected_offset}, got {offset}"
                )
            expected_offset += chunk_size
        if expected_offset != size:
            raise ManifestValidationError(
                f"{location}.chunks cover {expected_offset} bytes, expected {size}"
            )
        total_size += size

    installed_size = _require_integer(
        manifest["installedSize"], "manifest.installedSize", 1
    )
    if installed_size != total_size:
        raise ManifestValidationError(
            f"manifest.installedSize is {installed_size}, expected {total_size}"
        )


def _verify_file(file_entry: Dict[str, Any], source_path: Path) -> int:
    expected_size = file_entry["size"]
    actual_size = source_path.stat().st_size
    if actual_size != expected_size:
        raise ManifestValidationError(
            f"file size mismatch for {file_entry['name']}: expected {expected_size}, got {actual_size}"
        )

    file_hasher = hashlib.sha256()
    with source_path.open("rb") as handle:
        for chunk_index, chunk in enumerate(file_entry["chunks"]):
            remaining = chunk["size"]
            chunk_hasher = hashlib.sha256()
            while remaining:
                block = handle.read(min(READ_BUFFER_BYTES, remaining))
                if not block:
                    raise ManifestValidationError(
                        f"unexpected EOF in {file_entry['name']} chunk {chunk_index}"
                    )
                file_hasher.update(block)
                chunk_hasher.update(block)
                remaining -= len(block)
            actual_chunk_digest = chunk_hasher.hexdigest()
            if actual_chunk_digest != chunk["sha256"]:
                raise ManifestValidationError(
                    f"chunk {chunk_index} SHA-256 mismatch for {file_entry['name']}: "
                    f"expected {chunk['sha256']}, got {actual_chunk_digest}"
                )
        if handle.read(1):
            raise ManifestValidationError(f"unexpected trailing bytes in {file_entry['name']}")

    actual_file_digest = file_hasher.hexdigest()
    if actual_file_digest != file_entry["sha256"]:
        raise ManifestValidationError(
            f"file SHA-256 mismatch for {file_entry['name']}: "
            f"expected {file_entry['sha256']}, got {actual_file_digest}"
        )
    return len(file_entry["chunks"])


def validate_release(manifest_path: Path, source_directory: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    manifest_path = manifest_path.resolve()
    source_root = source_directory.resolve()
    if not source_root.is_dir():
        raise ManifestValidationError(f"source directory does not exist: {source_root}")

    manifest = load_manifest(manifest_path)
    validate_manifest_schema(manifest)

    chunk_count = 0
    for file_entry in manifest["files"]:
        source_path = _resolve_source_file(source_root, file_entry["name"])
        chunk_count += _verify_file(file_entry, source_path)

    report = {
        "manifest": str(manifest_path),
        "sourceDirectory": str(source_root),
        "release": manifest["release"],
        "files": len(manifest["files"]),
        "chunks": chunk_count,
        "bytes": manifest["installedSize"],
        "status": "verified",
    }
    return manifest, report


def validate_bucket_name(bucket: str) -> None:
    if not BUCKET_PATTERN.fullmatch(bucket):
        raise ManifestValidationError(
            "bucket must be 3-63 lowercase letters, numbers, or hyphens and cannot start/end with a hyphen"
        )


def object_prefix_from_base_url(base_url: str) -> str:
    parsed = urlsplit(base_url)
    prefix = parsed.path.lstrip("/")
    _require_safe_relative_path(prefix.rstrip("/"), "manifest.baseURL path")
    return prefix
