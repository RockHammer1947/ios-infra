#!/usr/bin/env python3
"""Validate a remote-model manifest and every referenced local byte."""

import argparse
import json
from pathlib import Path
import sys

from remote_model_tools import ManifestValidationError, validate_release


DEFAULT_MANIFEST = Path("RemoteModels/melo-en-fp32-v1.json")
DEFAULT_SOURCE_DIRECTORY = Path("apps/DaodejingReader/BundledTTS/melo-en")


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Stream model files once while validating manifest schema, file size, "
            "full SHA-256, and every declared chunk."
        )
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIRECTORY)
    parser.add_argument("--json", action="store_true", help="Print a machine-readable report")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    try:
        _, report = validate_release(arguments.manifest, arguments.source_dir)
    except (ManifestValidationError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if arguments.json:
        print(json.dumps(report, sort_keys=True))
    else:
        print(
            "Verified {release}: {files} files, {chunks} chunks, {bytes} bytes".format(
                **report
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
