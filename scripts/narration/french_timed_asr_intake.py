"""Verify one French ASR wave against archived queue, raw PCM and Swift script evidence."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from batch_narration_qa import alignment_follow_up, source_evidence
from french_guarded_audit_handoff import ASR_PROVIDER, IDS, LOCALE
from french_wave_handoff import handoff_chapters, make_asr_input, review_provenance
from package_reading import aligned_cues
from production_capacity import queue_artifact
from production_executor import write_new
from production_preflight import PinnedJSONReader, inventory, pin, require_hash, verified_pin, within
from review_independent_asr import word_differences
from screen_preview_intelligibility import summarize
from segmented_audio_audit import chunk_ranges, merge_results
from stage_qwen_runtime_candidates import queue_rows
from supplement_guarded_chapter_review import attempt_spec


def check_sample_set(spec, sources):
    expected = {}
    for key, files in sources.items():
        expected[key] = files["audio"]
        expected[key+"_metadata"] = files["metadata"]
    samples = [{"id": key, "asset": key} for key in sources]
    if spec["provider"] != ASR_PROVIDER or spec["profile"] != "default" \
            or spec["manifest"]["resources"] != {"device": "gpu", "min_available_gib": 24} \
            or spec["payload"] != {"samples": samples} \
            or spec["assets"] != {k: p["path"] for k, p in expected.items()} \
            or spec["input_assets"] != {k: {"path": p["path"], "sha256": p["sha256"]} for k, p in expected.items()}:
        raise ValueError("Archived ASR request does not match the exact blind input set and pins")


def check_chunk_evidence(wav, ranges, chunks, timed):
    expected = merge_results(ranges, chunks)
    if any(timed.get(k) != value for k, value in expected.items()):
        raise ValueError("Merged ASR is not an exact frame-offset replay of the recognizer outputs")
    provenance = []
    with wave.open(str(wav), "rb") as src:
        for span in ranges:
            start, end = span["startFrame"], span["endFrame"]
            src.setpos(start)
            data = src.readframes(end-start)
            if len(data) != 2*(end-start):
                raise ValueError("Source clip has missing PCM")
            buffer = BytesIO()
            with wave.open(buffer, "wb") as clip:
                clip.setparams((1, 2, src.getframerate(), 0, "NONE", "not compressed"))
                clip.writeframes(data)
            provenance.append({"index": span["index"], "sourceFrames": [start, end],
                               "clipSHA256": sha256(buffer.getbuffer()).hexdigest()})
    if provenance != timed.get("clipProvenance"):
        raise ValueError("Reported clip digests do not match the original WAV frames")
    return len(provenance)


def triage_chunk(row):
    """Rank listening; no substitution enters the source or timeline."""
    spelling = {("ces", "ses"), ("voie", "voix"), ("fruit", "fruits"),
                ("sept", "7"), ("prévu", "prévue")}
    terms = {("laozi", "laosie"), ("laozi", "l aouzi"), ("laozi", "lausi"),
             ("sima guang", "simagwang"), ("bu shi", "bushy"), ("bu de", "bud"),
             ("yu", "you"), ("zheng", "jung"), ("reng", "rang")}
    changes = []
    for diff in word_differences(row["expected"], row["recognized"]):
        a, b = diff["expected"], diff["heard"]
        if (a, b) in spelling or a.replace(" ", "") == b.replace(" ", ""):
            lane = "notation-or-word-boundary"
        elif (a, b) in terms:
            lane = "romanized-term-listen"
        else:
            lane = "priority-listen"
        changes.append({**diff, "lane": lane})
    if not changes:
        lane = "timing-or-token-boundary-review"
    elif any(c["lane"] == "priority-listen" for c in changes):
        lane = "priority-listen"
    elif any(c["lane"] == "romanized-term-listen" for c in changes):
        lane = "romanized-term-listen"
    else:
        lane = "notation-or-word-boundary"
    return {"chunk": row["sourceChunk"]+1, "startSeconds": row["start"], "endSeconds": row["end"],
            "lane": lane, "changes": changes, "confirmedMisread": None}


def check_wave_readings(handoff, schedule, readings):
    waves = [w for w in schedule["waves"] if w["step"] == handoff["wave"]]
    if len(waves) != 1:
        raise ValueError("Wave has missing or out-of-scope chapter readings")
    chapters = handoff_chapters(waves[0]["chapters"], handoff["wave"], handoff.get("pilot", False))
    if {(r["chapter"], r["mode"]) for r in readings} != {
            (chapter, mode) for chapter in chapters for mode in ("original", "interpretation")} \
            or len(readings) != 2 * len(chapters):
        raise ValueError("Wave has missing or out-of-scope chapter readings")


def inputs(directory, reader, storage, edition, *, diagnostic):
    entries = {(r["chapter"], r["mode"]): r for r in edition["items"]}
    if diagnostic:
        handoff_pin, handoff = reader.read(directory/"evidence.json", [storage])
        if handoff.get("kind") != "private-french-guarded-handoff" \
                or {t["chapter"]: t["jobID"] for t in handoff["tracks"]} != IDS or len(handoff["tracks"]) != 2:
            raise ValueError("Use only the existing French two-track diagnostic handoff")
        rows = {f'fr-ch{r["chapter"]:02d}-reflection':
                {"chapter": r["chapter"], "mode": "interpretation", "scriptSHA256": r["scriptSHA256"],
                 "audio": r["audio"], "metadata": r["metadata"], "passageCount": r["passages"]}
                for r in handoff["tracks"]}
        request_leaf = "asr-request-unsubmitted.json"
    else:
        handoff_pin, handoff = reader.read(directory/"handoff.json", [storage])
        _, readings = reader.read(directory/"render-evidence.json", [storage])
        request_leaf = "asr-request-unsubmitted.json"
        if (handoff.get("kind"), handoff.get("stage"), handoff.get("asrReadings")) != (
                "private-french-production-wave-handoff", "asr", len(readings)) \
                or handoff.get("readings") != len(readings):
            raise ValueError("Expected a French production wave ASR handoff")
        runtime = require_hash(handoff["runtimeSHA256"], "French wave runtime")
        _, schedule = reader.read(handoff["schedule"]["path"], [storage], expected=handoff["schedule"])
        _, acceptance = reader.read(handoff["acceptance"]["path"], [storage], expected=handoff["acceptance"])
        if schedule.get("editionSHA256") != edition["editionSHA256"] or schedule.get("locale") != LOCALE \
                or set(acceptance["editions"]) != {LOCALE} \
                or acceptance["editions"][LOCALE]["sourceEditionSHA256"] != edition["editionSHA256"]:
            raise ValueError("Wave no longer binds the accepted French edition and schedule")
        check_wave_readings(handoff, schedule, readings)
        if any(r["locale"] != LOCALE or r["runtimeSHA256"] != runtime for r in readings):
            raise ValueError("A French production wave must not mix locales or runtimes")
        decision = acceptance["editions"][LOCALE]
        for category in ("editorial", "listening", "accent"):
            evidence = verified_pin(decision["evidence"][category], [storage], category)
            _, approval = reader.read(evidence["path"], [storage], expected=evidence)
            subject = edition["editionSHA256"] if category == "editorial" else runtime
            if approval.get("accepted") is not True or (approval.get("kind"), approval.get("locale"),
                    approval.get("category"), approval.get("subjectSHA256")) != (
                    "narration-acceptance", LOCALE, category, subject):
                raise ValueError(f"Staged approval no longer applies to the {category} review")
        for row in readings:
            receipt = row["receipt"]
            if receipt != pin(row["receiptPath"], storage):
                raise ValueError("Staged receipt hash changed")
        current = review_provenance(edition, reader, readings, storage, "Aiden")
        if current != readings:
            raise ValueError("Staged PCM or render evidence changed")
        rows = {f'fr-ch{r["chapter"]:02d}-{r["mode"]}':
                {"chapter": r["chapter"], "mode": r["mode"], "scriptSHA256": r["scriptSHA256"],
                 **r["files"], "passageCount": r["guardedPCM"]["passages"]} for r in readings}
        expected_request = make_asr_input(readings, storage)
    if handoff.get("locale") != LOCALE or handoff.get("editionSHA256") != edition["editionSHA256"] \
            or handoff.get("readyForApp") is not False:
        raise ValueError("Handoff doesn't describe the current French edition")
    request_pin, request = reader.read(directory/request_leaf, [storage])
    if not diagnostic and request != expected_request:
        raise ValueError("Staged blind input request changed")
    for row in rows.values():
        item = entries[(row["chapter"], row["mode"])]
        if item["scriptSHA256"] != row["scriptSHA256"]:
            raise ValueError("Handoff uses a different reading script")
        row["item"] = item
    return handoff_pin, request_pin, request, rows


def result_row(name, row, reader, storage, artifact, sample):
    folder = Path(artifact["path"]).parent / name
    transcript = within(folder/"merged.asr.json", [folder], "timed transcript")
    if Path(sample["transcriptFile"]).resolve() != transcript:
        raise ValueError("ASR sample does not point to its own archived transcript")
    merged_pin, original = reader.read(transcript, [storage])
    audio, metadata = (row[k] for k in ("audio", "metadata"))
    if (sample["audio"], sample["audioSHA256"], sample["metadata"], sample["metadataSHA256"],
            sample["locale"], sample["voice"], sample["chunks"], sample["expectedTextProvidedToASR"]) != (
            audio["path"], audio["sha256"], metadata["path"], metadata["sha256"],
            LOCALE, "Aiden", row["passageCount"], False):
        raise ValueError("ASR sample identity, PCM or sidecar does not match")
    attempt = {"locale": LOCALE, "chapter": row["chapter"], "mode": row["mode"],
               "audio": audio["path"], "metadata": metadata["path"], "transcript": str(transcript)}
    _, paths, sidecar, timed, script, pins = source_evidence(attempt, row["item"], storage)
    if original != timed or merged_pin["sha256"] != pins["transcript"] \
            or sample["transcript"] != timed["text"] or sample["duration"] != sidecar["duration"] \
            or pins["wav"] != audio["sha256"] or pins["metadata"] != metadata["sha256"]:
        raise ValueError("Queue result summary and current timed audit disagree")
    with wave.open(str(paths["audio"]), "rb") as wav:
        ranges = chunk_ranges(sidecar, wav.getnframes(), wav.getframerate())
    chunks = [reader.read(within(folder/f'chunk-{r["index"]:04d}.asr.json', [folder], "raw ASR"), [storage])
              for r in ranges]
    verified = check_chunk_evidence(paths["audio"], ranges, [data for _, data in chunks], timed)
    try:
        aligned_cues(sidecar, timed, script)
        strict, trouble = True, []
    except ValueError:
        strict, trouble = False, alignment_follow_up(sidecar, timed)
    return attempt, {**{k: attempt[k] for k in ("locale", "chapter", "mode")}, "source": pins,
                     "verifiedPCMClips": verified, "rawASRFiles": [p for p, _ in chunks],
                     "lexicalScreen": summarize(timed), "strictAlignment": strict,
                     "flaggedChunks": [r["sourceChunk"]+1 for r in trouble],
                     "listeningTriage": [triage_chunk(r) for r in trouble]}


def run(args):
    mount = Path("/Volumes/local")
    if not mount.is_mount():
        raise ValueError("Mount NAS first")
    storage = within(args.storage, [mount], "French narration project")
    directory, output = (within(getattr(args, k), [storage], k) for k in ("handoff", "output"))
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Use a new intake output directory on NAS")
    reader = PinnedJSONReader()
    edition = inventory(args.book, args.core_map, storage)["editions"][LOCALE]
    handoff_pin, input_pin, input_spec, tracks = inputs(directory, reader, storage, edition, diagnostic=args.diagnostic)
    record = queue_rows(args.queue_db, {args.asr_job})[args.asr_job]
    artifact = queue_artifact(record, storage, "audit.json")
    spec, archive_pin = attempt_spec(record, artifact, reader, storage)
    if any(spec[k] != input_spec[k] for k in ("schema_version", "profile", "assets", "payload", "provider")):
        raise ValueError("The archived job was not the staged blind ASR request")
    check_sample_set(spec, tracks)
    _, audit = reader.read(artifact["path"], [storage], expected=artifact)
    if audit.get("offline") is not True or audit.get("expectedTextProvidedToASR") is not False \
            or audit.get("readyForApp") is not False:
        raise ValueError("Require a local independent blind ASR result")
    samples = {s["audio"]: s for s in audit["samples"]}
    if len(samples) != len(audit["samples"]) or set(samples) != {r["audio"]["path"] for r in tracks.values()}:
        raise ValueError("ASR results are missing, duplicated or not part of this wave")
    results = [result_row(n, t, reader, storage, artifact, samples[t["audio"]["path"]]) for n, t in tracks.items()]
    reader.verify_unchanged()
    if any(pin(t[k]["path"], storage) != t[k] for t in tracks.values() for k in ("audio", "metadata")):
        raise ValueError("Source audio or metadata changed during intake")
    with TemporaryDirectory(prefix=".fr-asr-intake-", dir=output.parent) as tmp:
        stage = Path(tmp)/"intake"
        stage.mkdir(mode=0o700)
        write_new(stage/"technical-qa-input.json",
                  {"schemaVersion": 1, "kind": "narration-technical-qa-input",
                   "sourceEditions": {LOCALE: edition["editionSHA256"]}, "readings": [a for a, _ in results]})
        report = {"kind": "private-french-timed-asr-intake", "diagnostic": args.diagnostic,
                  "handoff": handoff_pin, "inputRequest": input_pin, "archivedRequest": archive_pin,
                  "queueOutput": artifact, "editionSHA256": edition["editionSHA256"],
                  "asrModelRevision": audit["modelRevision"], "readings": [r for _, r in results],
                  "scopeLimit": "Consistency replay, not independent authentication of every archived ASR artifact.",
                  "pronunciationApproved": False, "timingApproved": False, "readyForApp": False}
        write_new(stage/"report.json", report)
        stage.rename(output)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("book", "storage", "core-map", "handoff", "queue-db", "output"):
        parser.add_argument("--"+field, type=Path, required=True)
    parser.add_argument("--asr-job", required=True)
    parser.add_argument("--diagnostic", action="store_true", help="Replay only the retained two-track QA handoff")
    try:
        report = run(parser.parse_args())
    except (KeyError, ValueError, TypeError, OSError, wave.Error) as error:
        parser.exit(1, f"French ASR intake rejected: {error}\n")
    print(json.dumps({"readings": len(report["readings"]), "verifiedPCMClips": sum(
        r["verifiedPCMClips"] for r in report["readings"]), "readyForApp": False}))
