"""Materialize a proposed batch outside the release map and predict speech impact."""

import argparse
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from localize_content import EDITIONS
from package_reading import canonical_text, file_sha256
from production_preflight import load_json, within
from segmented_audio_audit import write_json


def patch(doc, changes):
    result = deepcopy(doc)
    for row in changes:
        path = row["path"]
        if not (len(path) == 2 and path[0] in ("original", "vernacular") and type(path[1]) is int
                or len(path) == 3 and path[0] == "interpretation" and type(path[1]) is int and path[2] == "heading"):
            raise ValueError("Unsupported editorial patch path")
        if doc["number"] == 38 and path == ["original", 0]:
            raise ValueError("Preserve chapter 38's approved lower-virtue source reading")
        parent = result
        for key in path[:-1]:
            parent = parent[key]
        old = parent[path[-1]]
        before, after = row["before"], row["after"]
        if not before or before == after or old.count(before) != 1:
            raise ValueError(f"{row['id']}: proposal does not match its exact source")
        new = old.replace(before, after, 1)
        parent[path[-1]] = new
        if "syncQuote" in row:
            section = result["interpretation"][row["syncQuote"]]
            if path[0] != "original" or section["quote"] != old:
                raise ValueError(f"{row['id']}: original/Reflection quote was not exactly paired")
            section["quote"] = new
    text = " ".join(result["original"])
    for value in ([s["quote"] for s in result["interpretation"] if "quote" in s]
                  + [p["original"] for p in result["pairs"]]
                  + [n["ref"] for n in result["notes"]]):
        if value not in text:
            raise ValueError("Proposal would leave a stale text reference")
    return result


def spoken(doc, locale):
    reflection = []
    for section in doc["interpretation"]:
        reflection.append(section["heading"])
        if section.get("quote", "").strip():
            reflection.append(EDITIONS[locale]["prefix"] + section["quote"].strip())
        reflection.extend(section["paragraphs"])
    return {"original": doc["original"], "interpretation": reflection}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("proposals", "core-map", "root", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    root = within(args.root, ["/Volumes/local"], "NAS project")
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    core, output = (within(p, [root], "proposal artifact") for p in (args.core_map, args.output))
    proposals, mapping = load_json(args.proposals), load_json(core)
    if proposals["schemaVersion"] != 1 or proposals["kind"] != "internal-editorial-proposals-not-approval":
        raise ValueError("Not an internal editorial proposal")
    files = {row["key"]: row for row in mapping["files"]}

    def pinned(key):
        row = files[key]
        path = within(row["currentPath"], [root], "source artifact")
        if file_sha256(path) != row["sha256"]:
            raise ValueError(f"{key}: stale core map")
        return load_json(path), row["sha256"]

    groups = defaultdict(list)
    for row in proposals["patches"]:
        if row["locale"] not in EDITIONS or row["chapter"] not in proposals["chapters"]:
            raise ValueError("Proposal is outside its stated scope")
        groups[(row["locale"], row["chapter"])].append(row)
    evidence, candidates = [], []
    for chapter in proposals["chapters"]:
        for locale in sorted(EDITIONS):
            key = f"chapter-{chapter:02d}"
            manuscript, digest = pinned(f"manuscripts/{locale}/{key}.json")
            if manuscript["number"] != chapter:
                raise ValueError("Wrong manuscript identity")
            changes = groups[(locale, chapter)]
            candidate = patch(manuscript, changes)
            before, after = spoken(manuscript, locale), spoken(candidate, locale)
            readings = []
            for mode, lines in before.items():
                script, _ = pinned(f"scripts/{locale}/{key}-{mode}.script.json")
                if script["sourceSHA256"] != digest or script["lines"] != lines or (
                        script["locale"], script["chapter"], script["mode"]) != (locale, chapter, mode):
                    raise ValueError("Current Swift export does not match the pinned manuscript")
                if sha256(canonical_text(lines).encode()).hexdigest() != script["scriptSHA256"]:
                    raise ValueError("Current Swift spoken hash disagrees with the original")
                revised = sha256(canonical_text(after[mode]).encode()).hexdigest()
                readings.append({"mode": mode, "current": script["scriptSHA256"], "proposed": revised,
                                 "spokenTextChanged": revised != script["scriptSHA256"]})
            evidence.append({"locale": locale, "chapter": chapter, "baseManuscriptSHA256": digest,
                             "patches": [c["id"] for c in changes], "readings": readings})
            if changes:
                candidates.append((locale, key, candidate))
    output.mkdir()
    for locale, key, candidate in candidates:
        directory = output/locale
        directory.mkdir(exist_ok=True)
        write_json(directory/f"{key}.proposal.json", candidate)
    changed = sum(reading["spokenTextChanged"] for item in evidence for reading in item["readings"])
    write_json(output/"review.json", {"schemaVersion": 1, "kind": "editorial-proposal-readback",
               "proposalSHA256": file_sha256(args.proposals), "coreMapSHA256": file_sha256(core),
               "reviewed": evidence, "manuscriptsChangedIfAccepted": len(candidates),
               "spokenReadingsChangedIfAccepted": changed,
               "swiftCandidateExportsGenerated": False, "approvedForRelease": False})
    print(f"{len(evidence)} exact source chapters checked; {len(candidates)} proposed manuscripts; {changed} impacted readings.")


if __name__ == "__main__":
    main()
