#!/usr/bin/env python3
"""Validate draft metadata; never upload or change production pricing."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads((ROOT / "Marketing/changdao-localizations.json").read_text())
    for locale, metadata in data["locales"].items():
        assert 2 <= len(metadata["name"]) <= 30, (locale, "name")
        assert len(metadata["subtitle"]) <= 30, (locale, "subtitle")
        assert len(metadata["keywords"].encode("utf-8")) <= 100, (locale, "keywords UTF-8 size")
        assert len(metadata["description"]) <= 4000, (locale, "description")
        assert len(metadata["screenshotHeadlines"]) == 6
        assert "$2.99" not in metadata["description"] and "$5.99" not in metadata["description"]
        assert "first five" not in metadata["description"].lower()
        keywords = metadata["keywords"].split(",")
        assert len(keywords) == len(set(keywords)), (locale, "duplicate keywords")
        print(f"{locale}: title {len(metadata['name'])}/30, subtitle {len(metadata['subtitle'])}/30, keywords {len(metadata['keywords'].encode('utf-8'))}/100 bytes")
    for locale, source in data["inherits"].items():
        assert source in data["locales"], locale
    print("Validated draft only; screenshots, market review and release acceptance remain required.")


if __name__ == "__main__":
    main()
