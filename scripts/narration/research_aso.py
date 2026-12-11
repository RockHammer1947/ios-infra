#!/usr/bin/env python3
"""Capture first-party public App Store search observations, not keyword volume."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
import urllib.parse
import urllib.request


MARKETS = {"us": "tao te ching", "gb": "tao te ching", "de": "tao te king",
           "fr": "tao te king", "es": "tao te ching", "it": "tao te ching",
           "pt": "tao te ching", "br": "tao te ching"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mount", type=Path, required=True)
    args = parser.parse_args()
    if not os.path.ismount(args.mount) or args.mount.resolve() not in args.output.resolve().parents:
        raise SystemExit("Mounted NAS output required")
    rows = []
    args.output.mkdir(parents=True, exist_ok=True)
    for country, term in MARKETS.items():
        query = urllib.parse.urlencode({"term": term, "country": country, "entity": "software", "limit": 15})
        url = "https://itunes.apple.com/search?" + query
        with urllib.request.urlopen(url, timeout=30) as response:
            result = json.load(response)
        record = {"source": url, "capturedAt": datetime.now(timezone.utc).isoformat(),
                  "country": country, "query": term, "result": result}
        (args.output / (country + ".json")).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        rows.append({"country": country, "query": term, "results": [{key: app.get(key) for key in
            ("trackId", "trackName", "artistName", "trackViewUrl", "price", "currency",
             "averageUserRating", "userRatingCount", "languageCodesISO2A")} for app in result["results"]]})
        print(json.dumps({"country": country, "apps": result["resultCount"]}), flush=True)
        time.sleep(1)
    (args.output / "summary.json").write_text(json.dumps({"scope": "Public Apple API observations; no search-volume or private sales data", "markets": rows}, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
