"""Reconcile current app readings with retained, independently timed NAS audio."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from batch_narration_qa import EVIDENCE_ERROR, index_source, key, source_evidence, verify_package
from package_reading import aligned_cues, canonical_text, file_sha256
from production_preflight import inventory, load_json, within
from segmented_audio_audit import write_json


def identity(row):
    if "package" in row:
        return (key(row), "package", str(Path(row["package"]).resolve()))
    return (key(row), *(str(Path(row[name]).resolve()) for name in ("audio", "metadata", "transcript")))


def indexes(source):
    index = index_source(source)
    by_spoken = defaultdict(list)
    for k, item in index.items():
        by_spoken[(k[0], item["scriptSHA256"])].append(k)
    return index, by_spoken


def queue_audit_candidates(queue, root, by_spoken):
    rows, inspected = [], Counter()
    for path in sorted(queue.glob("*/*/artifacts/audit.json")):
        path = within(path, [root], "local audit")
        receipt_path = path.parent.parent/"verified.json"
        if not receipt_path.is_file():
            inspected["withoutVerifiedQueueReceipt"] += 1
            continue
        receipt = load_json(receipt_path)
        if receipt.get("output_kind") != "json" or Path(receipt["output"]).resolve() != path \
                or receipt["sha"] != file_sha256(path):
            inspected["wrongQueueReceipt"] += 1
            continue
        audit = load_json(path)
        if audit.get("expectedTextProvidedToASR") is not False or not isinstance(audit.get("samples"), list):
            inspected["notIndependentTimedAudit"] += 1
            continue
        inspected["verifiedAuditReports"] += 1
        for sample in audit["samples"]:
            if sample.get("expectedTextProvidedToASR") is not False or not all(
                    isinstance(sample.get(field), str) for field in
                    ("locale", "expected", "audio", "metadata", "transcriptFile", "audioSHA256", "metadataSHA256")):
                inspected["missingSampleProvenance"] += 1
                continue
            spoken = sha256(canonical_text([sample["expected"]]).encode()).hexdigest()
            matches = by_spoken.get((sample["locale"], spoken), [])
            if len(matches) != 1:
                inspected["notOneExactCurrentReading"] += 1
                continue
            locale, chapter, mode = matches[0]
            row = {"locale": locale, "chapter": chapter, "mode": mode,
                   "audio": sample["audio"], "metadata": sample["metadata"], "transcript": sample["transcriptFile"]}
            rows.append((row, "queue-audit", {"wav": sample["audioSHA256"], "metadata": sample["metadataSHA256"]}))
    return rows, dict(inspected)


def assess(source, existing, historical, queue, root):
    index, by_spoken = indexes(source)
    rows, inspection = queue_audit_candidates(queue, root, by_spoken)
    history = []
    for row in historical["recordings"]:
        files = row["historicalInputs"]
        history.append(({**{f: row[f] for f in ("locale", "chapter", "mode")},
                         **{role: files[role]["path"] for role in ("audio", "metadata", "transcript")}},
                        "pinned-history", {pin: files[role]["sha256"] for pin, role in
                        (("wav", "audio"), ("metadata", "metadata"), ("transcript", "transcript"))}))
    seen, attempts = set(), defaultdict(list)
    existing_keys = set()
    for row, origin, original_pins in ([(row, "current-qa", {}) for row in existing["readings"]] + history + rows):
        candidate = identity(row)
        if candidate in seen:
            continue
        seen.add(candidate)
        k = key(row)
        if origin == "current-qa":
            existing_keys.add(k)
        result = {"input": row, "origin": origin, "state": "invalid-evidence"}
        attempts[k].append(result)
        item = index[k]
        try:
            package, _, metadata, timed, script, pins = source_evidence(row, item, root)
            if any(pins[role] != digest for role, digest in original_pins.items()):
                raise ValueError("Retained source no longer matches its historical or queue pin")
        except EVIDENCE_ERROR as err:
            reason = str(err)
            result["state"] = "stale-spoken-text" if reason == "Audited WAV belongs to an older spoken script" else "invalid-evidence"
            result["reason"] = reason
            continue
        result.update(source=pins, voice=metadata["voice"], model=metadata["model"], duration=metadata["duration"])
        try:
            aligned_cues(metadata, timed, script)
            if package is not None:
                result["package"] = verify_package(package, root, item, pins)
        except EVIDENCE_ERROR as err:
            result.update(state="current-text-needs-cues", reason=str(err))
        else:
            result["state"] = "current-text-and-exact-cues"
    valid = {"current-text-and-exact-cues", "current-text-needs-cues"}
    inventory_rows, additions, coverage = [], [], Counter()
    for locale, chapter, mode in sorted(index):
        k = (locale, chapter, mode)
        choices = attempts[k]
        matches = [entry for entry in choices if entry["state"] in valid]
        exact = [entry for entry in matches if entry["state"] == "current-text-and-exact-cues"]
        state = ("exact-cue-candidate" if exact else "current-text-candidate" if matches
                 else "only-rejected-attempts" if choices else "not-in-inventory")
        coverage[state] += 1
        if matches and not any(entry["origin"] == "current-qa" for entry in matches):
            additions.append({"locale": locale, "chapter": chapter, "mode": mode,
                              "alreadyInPriorInput": k in existing_keys,
                              "candidates": exact or matches})
        inventory_rows.append({"locale": locale, "chapter": chapter, "mode": mode,
                               "currentScriptSHA256": index[k]["scriptSHA256"], "state": state, "attempts": choices})
    return {"schemaVersion": 1, "kind": "retained-recording-technical-reuse-inventory",
            "counts": dict(coverage), "auditDiscovery": inspection,
            "distinctAttemptsChecked": len(seen), "newCurrentTextReadings": additions,
            "readings": inventory_rows, "productionReuseApproved": False, "readyForApp": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "book", "core-map", "existing", "historical", "queue", "output"):
        parser.add_argument("--"+field, required=True, type=Path)
    args = parser.parse_args()
    if not Path("/Volumes/local").is_mount():
        raise ValueError("Mounted NAS required")
    root = within(args.root, ["/Volumes/local"], "narration root")
    core, existing, historical, queue, output = (within(p, [root], "retained evidence") for p in
                (args.core_map, args.existing, args.historical, args.queue, args.output))
    report = assess(inventory(args.book, core, root), load_json(existing), load_json(historical), queue, root)
    write_json(output, report)
    print({**report["counts"], "attempts": report["distinctAttemptsChecked"],
           "newCurrentTextReadings": len(report["newCurrentTextReadings"])})


if __name__ == "__main__":
    main()
