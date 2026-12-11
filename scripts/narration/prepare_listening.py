#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.audit.read_text())
    assets = {}
    comparisons = []
    for locale in dict.fromkeys(x["locale"] for x in report["samples"]):
        samples = [x for x in report["samples"] if x["locale"] == locale]
        if len(samples) != 2:
            raise SystemExit("Need two current audition samples per locale")
        keys = []
        for sample in samples:
            key = "sample" + str(len(assets))
            assets[key] = sample["audio"]
            keys.append(key)
        comparisons.append({"locale": locale, "assets": keys, "labels": [x["voice"] for x in samples]})
    with args.output.open("x", encoding="utf-8") as output:
        json.dump({"schema_version": 1, "provider": "changdao-listening-assessment-v1", "profile": "default",
                   "assets": assets, "payload": {"comparisons": comparisons}}, output, ensure_ascii=False, indent=2)
    print(json.dumps({"comparisons": len(comparisons), "request": str(args.output)}))


if __name__ == "__main__":
    main()
