#!/usr/bin/env python3
"""Validate product JSON documents against their declared JSON Schemas."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

try:
    from jsonschema import Draft202012Validator
except ImportError:
    print(
        "error: jsonschema is required; install with `python3 -m pip install 'jsonschema>=4.20,<5'`",
        file=sys.stderr,
    )
    raise SystemExit(2)


ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = {
    "product.json": ROOT / "Products/schema/product.schema.json",
    "Content/manifest.json": ROOT / "Products/schema/content-manifest.schema.json",
    "Content/access-grants.json": ROOT / "Products/schema/access-grants.schema.json",
    "Store/store.json": ROOT / "Products/schema/store.schema.json",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--products-root", type=Path, default=ROOT / "Products")
    arguments = parser.parse_args()
    failures: list[str] = []
    validated = 0
    for relative_document, schema_path in DOCUMENTS.items():
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for document_path in sorted(arguments.products_root.glob(f"*/{relative_document}")):
            payload = json.loads(document_path.read_text(encoding="utf-8"))
            errors = sorted(validator.iter_errors(payload), key=lambda error: list(error.absolute_path))
            validated += 1
            for error in errors:
                location = ".".join(str(part) for part in error.absolute_path) or "<root>"
                failures.append(f"{document_path}:{location}: {error.message}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    print(f"Validated {validated} product documents against JSON Schema.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
