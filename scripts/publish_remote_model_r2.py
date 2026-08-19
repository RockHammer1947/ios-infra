#!/usr/bin/env python3
"""Create or execute a safe, manifest-ordered R2 model publication plan."""

import argparse
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from typing import List, Tuple

from remote_model_tools import (
    ManifestValidationError,
    object_prefix_from_base_url,
    validate_bucket_name,
    validate_release,
)


DEFAULT_MANIFEST = Path("RemoteModels/melo-en-fp32-v1.json")
DEFAULT_SOURCE_DIRECTORY = Path("apps/DaodejingReader/BundledTTS/melo-en")
DEFAULT_LICENSE = Path("RemoteModels/melo-en-fp32-v1/LICENSE-MeloTTS.txt")
DEFAULT_BUCKET = "changdao-models-production"
CACHE_CONTROL = "public, max-age=31536000, immutable, no-transform"


def content_type_for(path: Path) -> str:
    if path.suffix == ".json":
        return "application/json"
    if path.suffix in {".txt", ".md"}:
        return "text/plain; charset=utf-8"
    return "application/octet-stream"


def upload_command(
    wrangler: str,
    bucket: str,
    object_key: str,
    local_path: Path,
    content_type: str,
) -> List[str]:
    return [
        wrangler,
        "r2",
        "object",
        "put",
        f"{bucket}/{object_key}",
        "--remote",
        "--file",
        str(local_path.resolve()),
        "--content-type",
        content_type,
        "--cache-control",
        CACHE_CONTROL,
        "--storage-class",
        "Standard",
    ]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Validate and publish a versioned model release. The default is a dry run; "
            "no R2 command executes without --execute and --confirm-release."
        )
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIRECTORY)
    parser.add_argument("--license", type=Path, default=DEFAULT_LICENSE)
    parser.add_argument("--bucket", default=DEFAULT_BUCKET)
    parser.add_argument("--wrangler", default="wrangler", help="Wrangler executable path")
    parser.add_argument("--execute", action="store_true", help="Execute the validated plan")
    parser.add_argument(
        "--confirm-release",
        help="Required with --execute; must exactly equal manifest.release",
    )
    return parser.parse_args()


def validate_license(path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_file():
        raise ManifestValidationError(f"license file does not exist: {resolved}")
    text = resolved.read_text(encoding="utf-8")
    required_fragments = (
        "Copyright (c) 2024 MyShell.ai",
        "Permission is hereby granted, free of charge",
        'THE SOFTWARE IS PROVIDED "AS IS"',
    )
    if any(fragment not in text for fragment in required_fragments):
        raise ManifestValidationError(
            "license file is not the expected MeloTTS MIT license"
        )
    return resolved


def publication_plan(arguments: argparse.Namespace) -> Tuple[dict, dict, List[List[str]]]:
    validate_bucket_name(arguments.bucket)
    manifest, report = validate_release(arguments.manifest, arguments.source_dir)
    license_path = validate_license(arguments.license)
    prefix = object_prefix_from_base_url(manifest["baseURL"])

    commands: List[List[str]] = []
    source_root = arguments.source_dir.resolve()
    for file_entry in manifest["files"]:
        local_path = source_root / file_entry["name"]
        commands.append(
            upload_command(
                arguments.wrangler,
                arguments.bucket,
                f"{prefix}{file_entry['object']}",
                local_path,
                content_type_for(local_path),
            )
        )

    commands.append(
        upload_command(
            arguments.wrangler,
            arguments.bucket,
            f"{prefix}{license_path.name}",
            license_path,
            content_type_for(license_path),
        )
    )

    # This is the publication marker. Keep it last so clients can never discover
    # a release whose payload objects have not all been uploaded successfully.
    commands.append(
        upload_command(
            arguments.wrangler,
            arguments.bucket,
            f"{prefix}manifest.json",
            arguments.manifest,
            "application/json",
        )
    )
    return manifest, report, commands


def main() -> int:
    arguments = parse_arguments()
    try:
        manifest, report, commands = publication_plan(arguments)
    except (ManifestValidationError, OSError, UnicodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if not arguments.execute:
        print("DRY RUN — no network or R2 mutation will occur")
    print(
        f"Validated {report['release']}: {report['files']} model files, "
        f"{report['chunks']} chunks, {report['bytes']} bytes"
    )
    print("Upload order (manifest is intentionally last):")
    for command in commands:
        print(f"$ {shlex.join(command)}")

    if not arguments.execute:
        print(
            "To publish, rerun with --execute --confirm-release "
            f"{shlex.quote(manifest['release'])}."
        )
        return 0

    if arguments.confirm_release != manifest["release"]:
        print(
            "error: --confirm-release must exactly equal "
            f"{manifest['release']}",
            file=sys.stderr,
        )
        return 2
    if shutil.which(arguments.wrangler) is None:
        print(f"error: Wrangler executable not found: {arguments.wrangler}", file=sys.stderr)
        return 2

    try:
        for index, command in enumerate(commands, start=1):
            print(f"Executing {index}/{len(commands)}")
            subprocess.run(command, check=True)
    except subprocess.CalledProcessError as error:
        print(
            f"error: upload failed with exit code {error.returncode}; manifest was "
            "not published unless the final command itself failed after reaching R2",
            file=sys.stderr,
        )
        return error.returncode or 1

    print(f"Published immutable release {manifest['release']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
