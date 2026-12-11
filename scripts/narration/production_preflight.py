#!/usr/bin/env python3
"""Read-only, file-pinned narration inventory and raw-render resume planning.

This command never selects a narrator, executes a provider, submits queue jobs,
or approves/publishes audio. Acceptance records are external editorial decisions;
checking their identity does not establish their authenticity or listening quality.
The future execution adapter must revalidate all pins at inference entry and bind
the actual model weights/configuration, not merely trust a deployment filename.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata
import wave

from localize_content import EDITIONS
from segmented_audio_audit import chunk_ranges
from validate_editorial_pilots import canonical, verify_pending_documents, version_one


MODES = ("original", "interpretation")
MAX_JSON_BYTES = 32 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")


def require_object(value, context):
    if not isinstance(value, dict):
        raise ValueError(f"{context}: expected an object")
    return value


def require_hash(value, context):
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        raise ValueError(f"{context}: expected SHA-256")
    return value


def identity(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def load_json(path):
    """Reject ambiguous/nonfinite JSON instead of accepting the last duplicate."""
    path = Path(path)
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError("JSON exceeds the bounded metadata size")
    return parse_json_bytes(path.read_bytes())


def parse_json_bytes(data):
    if len(data) > MAX_JSON_BYTES:
        raise ValueError("JSON exceeds the bounded metadata size")

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f"Nonfinite JSON number: {value}")

    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Nonfinite JSON number")
        return number

    return json.loads(data, object_pairs_hook=pairs,
                      parse_constant=invalid_constant, parse_float=finite_float)


def within(path, roots, context):
    path = Path(path).resolve()
    if not any(path.is_relative_to(Path(root).resolve()) for root in roots):
        raise ValueError(f"{context}: path resolves outside allowed storage")
    return path


def pin(path, root):
    """Hash an existing regular file without following a link outside root."""
    path = within(path, [root], "file pin")
    if not path.is_file():
        raise ValueError(f"file pin: missing regular file {path}")
    before = path.stat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    after = path.stat()
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != \
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError("file changed while being pinned")
    return {"path": str(path), "bytes": after.st_size, "sha256": digest.hexdigest()}


def verified_pin(value, roots, context):
    value = require_object(value, context)
    if set(value) != {"path", "bytes", "sha256"} or not isinstance(value.get("path"), str) \
            or not Path(value["path"]).is_absolute() \
            or type(value.get("bytes")) is not int or value["bytes"] < 0:
        raise ValueError(f"{context}: expected an absolute file/size/hash pin")
    require_hash(value.get("sha256"), context)
    path = within(value["path"], roots, context)
    actual = pin(path, next(root for root in roots if path.is_relative_to(Path(root).resolve())))
    if actual["bytes"] != value["bytes"] or actual["sha256"] != value["sha256"]:
        raise ValueError(f"{context}: file size/hash changed")
    return actual


class PinnedJSONReader:
    """A bounded read/hash/parse cache only for one validation invocation.

    Every distinct physical path is read in full, even if another file claims
    the same hash. It is never persisted or reused for a later invocation.
    Call verify_unchanged before consuming the completed inventory. Returned
    documents are for read-only validation; callers must not mutate them.
    """

    def __init__(self):
        self._files = {}
        self._selectors = {}

    @staticmethod
    def signature(info):
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    def read(self, path, roots, expected=None):
        if expected is not None:
            expected = require_object(expected, "expected JSON pin")
            if set(expected) != {"path", "bytes", "sha256"} or not isinstance(expected.get("path"), str) \
                    or not Path(expected["path"]).is_absolute() or type(expected.get("bytes")) is not int \
                    or expected["bytes"] < 0:
                raise ValueError("expected an absolute JSON file/size/hash pin")
            require_hash(expected.get("sha256"), "expected JSON pin")
        selector = str(Path(path).absolute())
        resolved = within(path, roots, "verified JSON")
        key = str(resolved)
        if expected is not None and within(expected["path"], roots, "expected JSON") != resolved:
            raise ValueError("expected JSON pin belongs to another path")
        if selector in self._selectors and self._selectors[selector] != key:
            raise ValueError("JSON selector changed during validation")
        self._selectors[selector] = key
        if key not in self._files:
            before = resolved.stat()
            if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_JSON_BYTES:
                raise ValueError("bounded regular JSON file required")
            with resolved.open("rb") as source:
                raw = source.read(MAX_JSON_BYTES + 1)
            after = resolved.stat()
            if self.signature(before) != self.signature(after) or len(raw) != before.st_size:
                raise ValueError("JSON file changed while being read")
            document = parse_json_bytes(raw)
            self._files[key] = {"pin": {"path": key, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest()}, "document": document,
                "signature": self.signature(after)}
        record = self._files[key]
        actual = record["pin"]
        if expected is not None and (actual["bytes"] != expected["bytes"] or actual["sha256"] != expected["sha256"]):
            raise ValueError("verified JSON file size/hash changed")
        return dict(actual), record["document"]

    def verify_unchanged(self):
        for selector, resolved in self._selectors.items():
            if str(Path(selector).resolve()) != resolved:
                raise ValueError("JSON symlink/selector changed during validation")
        for path, record in self._files.items():
            info = Path(path).stat()
            if not stat.S_ISREG(info.st_mode) or self.signature(info) != record["signature"]:
                raise ValueError("JSON file changed during validation")


def core_rows(core_path, storage_root, reader=None):
    owned = reader is None
    reader = reader or PinnedJSONReader()
    _, data = reader.read(core_path, [storage_root])
    data = require_object(data, "core map")
    version_one(data.get("schemaVersion"), "core map")
    rows = data.get("files")
    expected = set()
    for locale in EDITIONS:
        for chapter in range(1, 82):
            expected.update((f"manuscripts/{locale}/chapter-{chapter:02d}.json",
                             f"manuscripts/{locale}/chapter-{chapter:02d}.review.json"))
            expected.update(f"scripts/{locale}/chapter-{chapter:02d}-{mode}.script.json" for mode in MODES)
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("core map must cover all 1,944 current core files")
    result, used_current, used_snapshot = {}, set(), set()
    for row in rows:
        row = require_object(row, "core row")
        key = row.get("key")
        if not isinstance(key, str) or key not in expected or key in result:
            raise ValueError("unexpected or duplicate core key")
        verified = []
        current_document = None
        for field, used in (("currentPath", used_current), ("snapshotPath", used_snapshot)):
            expected_pin = {"path": row.get(field), "bytes": row.get("bytes"), "sha256": row.get("sha256")}
            item, document = reader.read(row.get(field), [storage_root], expected=expected_pin)
            if item["path"] in used:
                raise ValueError("core rows alias the same file")
            used.add(item["path"])
            # A byte-matching malformed JSON file must not enter the inventory.
            require_object(document, key)
            if field == "currentPath":
                current_document = document
            verified.append(item)
        result[key] = {"current": verified[0], "snapshot": verified[1], "document": current_document}
    if set(result) != expected:
        raise ValueError("core map coverage is incomplete")
    if owned:
        reader.verify_unchanged()
    return result


def source_choices(audit, chapter):
    """Only explicit unresolved choices gate work; generic pending flags do not."""
    result = []

    def visit(value, location):
        if isinstance(value, dict):
            if "choiceConfirmed" in value:
                if type(value["choiceConfirmed"]) is not bool:
                    raise ValueError("source choice confirmation must be a boolean")
                if value["choiceConfirmed"] is False:
                    choice_id = value.get("id", location)
                    declared_chapter = value.get("chapter")
                    match = re.search(r"chapter-?(\d{1,2})(?:\D|$)", str(choice_id))
                    if declared_chapter is None and match:
                        declared_chapter = int(match.group(1))
                    if declared_chapter is not None and (type(declared_chapter) is not int
                                                        or not 1 <= declared_chapter <= 81):
                        raise ValueError("invalid source-choice chapter")
                    if declared_chapter in (None, chapter):
                        result.append({"chapter": chapter, "id": str(choice_id),
                                       "choice": value.get("pendingChoice", "Unresolved source choice")})
            for key, item in value.items():
                visit(item, f"{location}.{key}")
        elif isinstance(value, list):
            for index, item in enumerate(value):
                visit(item, f"{location}[{index}]")

    visit(audit, "sourceAudit")
    return result


def book_chapters(book):
    book = require_object(book, "Chinese book")
    chapters = book.get("chapters")
    if not isinstance(chapters, list) or len(chapters) != 81 \
            or any(not isinstance(chapter, dict) or type(chapter.get("number")) is not int for chapter in chapters) \
            or {chapter["number"] for chapter in chapters} != set(range(1, 82)):
        raise ValueError("Chinese book requires exactly 81 stable chapter IDs")
    return {chapter["number"]: chapter for chapter in chapters}


def inventory(book_path, core_path, storage_root):
    """Verify complete pending manuscripts/exports, not their literary quality."""
    storage_root = Path(storage_root).resolve(strict=True)
    book_path, core_path = Path(book_path).resolve(strict=True), Path(core_path).resolve(strict=True)
    reader = PinnedJSONReader()
    book_pin, book = reader.read(book_path, [book_path.parent])
    core_pin, core = reader.read(core_path, [storage_root])
    chapters = book_chapters(book)
    previous = require_object(core, "core map").get("sourceBookHistory", [])
    if not isinstance(previous, list) or len(previous) > 8:
        raise ValueError("expected bounded pinned Chinese source history")
    books = {book_pin["sha256"]: chapters}
    for entry in previous:
        entry = require_object(entry, "source book history pin")
        historical_pin, historical = reader.read(entry["path"], [storage_root], expected=entry)
        if historical_pin["sha256"] in books:
            raise ValueError("duplicate Chinese source book hash")
        books[historical_pin["sha256"]] = book_chapters(historical)
    rows = core_rows(core_path, storage_root, reader)
    editions = {}
    for locale in EDITIONS:
        items, chapter_identities, pending, editorial_chapters = [], [], [], []
        speech_layout = {}
        for chapter in range(1, 82):
            stem = f"chapter-{chapter:02d}"
            manuscript_pin = rows[f"manuscripts/{locale}/{stem}.json"]["current"]
            review_pin = rows[f"manuscripts/{locale}/{stem}.review.json"]["current"]
            manuscript_path, review_path = Path(manuscript_pin["path"]), Path(review_pin["path"])
            review = rows[f"manuscripts/{locale}/{stem}.review.json"]["document"]
            manuscript = rows[f"manuscripts/{locale}/{stem}.json"]["document"]
            editorial_chapters.append(manuscript)
            script_pins = {mode: rows[f"scripts/{locale}/{stem}-{mode}.script.json"]["current"] for mode in MODES}
            script_documents = {mode: {"path": script_pins[mode]["path"],
                "document": rows[f"scripts/{locale}/{stem}-{mode}.script.json"]["document"]} for mode in MODES}
            script_paths = [Path(item["path"]) for item in script_pins.values()]
            if script_paths[0].parent != script_paths[1].parent \
                    or any(path.name != f"{stem}-{mode}.script.json" for mode, path in zip(MODES, script_paths)):
                raise ValueError("Text and Reflection must use the review's exact export directory")
            verify_pending_documents(book, book_pin["sha256"], manuscript, manuscript_pin["sha256"],
                                     review, script_documents, manuscript_path, script_paths[0].parent.parent)
            reviewed_directory = review.get("scriptsDirectory", f"{locale}-agent-ch{chapter:02d}-v1")
            if reviewed_directory != script_paths[0].parent.name:
                raise ValueError(f"{locale} chapter {chapter}: review directory does not identify the pinned scripts")
            audit_pin = None
            if "sourceAudit" in review:
                record = require_object(review["sourceAudit"], "source audit reference")
                audit_pin, audit = reader.read(record["path"], [storage_root])
                if audit_pin["sha256"] != require_hash(record.get("sha256"), "source audit reference"):
                    raise ValueError("source audit hash is stale")
                if "chapter" in record and (type(record["chapter"]) is not int or record["chapter"] != chapter):
                    raise ValueError("source audit reference belongs to a different chapter")
                audit = require_object(audit, "source audit")
                version_one(audit.get("schemaVersion"), "source audit")
                source_hashes = {require_hash(audit[key], "source audit book")
                                 for key in ("chineseBookSHA256", "fixedChineseBookSHA256") if key in audit}
                audit_book = books.get(next(iter(source_hashes), book_pin["sha256"]))
                if len(source_hashes) > 1 or audit_book is None \
                        or (audit_book is not chapters and identity(audit_book[chapter]) != identity(chapters[chapter])) \
                        or ("chapter" in audit and (type(audit["chapter"]) is not int or audit["chapter"] != chapter)) \
                        or ("chapters" in audit and chapter not in audit["chapters"]) \
                        or ("locales" in audit and locale not in audit["locales"]):
                    raise ValueError("source audit does not match the current edition/source")
                pending.extend(source_choices(audit, chapter))
            for mode, script_pin in script_pins.items():
                script = script_documents[mode]["document"]
                lines = script["lines"]
                if any(unicodedata.normalize("NFC", line) != line for line in lines + script["segments"]):
                    raise ValueError("narration must use the unchanged NFC app text")
                speech_layout[f"{chapter}.{mode}"] = identity(script["segments"])
                items.append({"locale": locale, "chapter": chapter, "mode": mode,
                              "sourceSHA256": manuscript_pin["sha256"], "scriptSHA256": script["scriptSHA256"],
                              "textSHA256": hashlib.sha256("\n".join(lines).encode()).hexdigest(),
                              "lines": lines, "manuscript": manuscript_pin, "review": review_pin,
                              "script": script_pin})
            chapter_identities.append({"chapter": chapter, "manuscript": manuscript_pin,
                                       "review": review_pin, "scripts": script_pins, "sourceAudit": audit_pin})
        editions[locale] = {"editionSHA256": identity({"locale": locale, "chineseBook": book_pin,
                                                       "chapters": chapter_identities}),
                            "editorialBookSHA256": identity({"chapters": editorial_chapters}),
                            "speechLayoutSHA256": identity(speech_layout),
                            "pendingChoices": pending, "items": items}
    # Catch normal concurrent edits across the long inventory operation.
    if pin(book_path, book_path.parent) != book_pin or pin(core_path, storage_root) != core_pin:
        raise ValueError("book/core map changed while being inventoried")
    reader.verify_unchanged()
    return {"schemaVersion": 1, "kind": "narration-production-source-inventory", "chineseBook": book_pin,
            "coreMap": core_pin, "manuscriptsChecked": 486, "readingsChecked": 972,
            "editions": editions, "nativeOrListeningApproval": False, "readyForApp": False}


def runtime_identity(runtime, storage_root, allowed_runtime_roots):
    """Bind a supplied provider, its declared dependencies, voice and NAS assets."""
    runtime = require_object(runtime, "runtime")
    if set(runtime) != {"provider", "dependencies", "voiceID", "assets"}:
        raise ValueError("runtime fields must be explicit and bounded")
    roots = [Path(root).resolve(strict=True) for root in allowed_runtime_roots]
    if not roots:
        raise ValueError("explicit allowed runtime roots are required")
    provider_pin = verified_pin(runtime["provider"], roots, "provider")
    provider = require_object(load_json(provider_pin["path"]), "provider")
    version_one(provider.get("protocol"), "provider protocol")
    if not isinstance(provider.get("id"), str) or not provider["id"].strip() \
            or not isinstance(provider.get("revision"), str) or not provider["revision"].strip() \
            or provider.get("output_kind") != "audio" or provider.get("output") != "audio.wav" \
            or not isinstance(provider.get("argv"), list) or not provider["argv"] \
            or any(not isinstance(arg, str) or not arg for arg in provider["argv"]):
        raise ValueError("provider must identify a pinned raw-audio runtime")
    declared, supplied = provider.get("dependencies"), runtime["dependencies"]
    if not isinstance(declared, list) or not declared or any(not isinstance(path, str)
            or not Path(path).is_absolute() for path in declared) or not isinstance(supplied, list):
        raise ValueError("provider dependencies must be explicitly pinned")
    declared_paths = [str(within(path, roots, "provider dependency")) for path in declared]
    dependencies = [verified_pin(item, roots, "runtime dependency") for item in supplied]
    paths = [item["path"] for item in dependencies]
    if len(set(paths)) != len(paths) or len(set(declared_paths)) != len(declared_paths) \
            or set(paths) != set(declared_paths):
        raise ValueError("missing, extra or duplicate runtime dependency")
    voice = runtime["voiceID"]
    if not isinstance(voice, str) or not voice.strip() or len(voice) > 160 \
            or any(ord(char) < 32 for char in voice):
        raise ValueError("a nonempty explicit narrator identity is required")
    assets = require_object(runtime["assets"], "runtime assets")
    if len(assets) > 64 or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", key) for key in assets):
        raise ValueError("invalid runtime asset names")
    assets = {key: verified_pin(value, [storage_root], "runtime asset") for key, value in assets.items()}
    return identity({"provider": provider_pin, "dependencies": sorted(dependencies, key=lambda item: item["path"]),
                     "voiceID": voice, "assets": assets})


def job_identity(item, runtime_hash):
    if item.get("locale") not in EDITIONS or type(item.get("chapter")) is not int \
            or not 1 <= item["chapter"] <= 81 or item.get("mode") not in MODES:
        raise ValueError("invalid reading identity")
    fields = {key: require_hash(item.get(key), key) for key in ("sourceSHA256", "scriptSHA256", "textSHA256")}
    return identity({**fields, "locale": item["locale"], "chapter": item["chapter"], "mode": item["mode"],
                     "runtimeSHA256": require_hash(runtime_hash, "runtime")})


def acceptance_runtime(edition, approval, locale, storage_root, runtime_roots):
    approval = require_object(approval, "edition acceptance")
    if approval.get("sourceEditionSHA256") != require_hash(edition.get("editionSHA256"), "edition"):
        raise ValueError("editorial acceptance is missing or stale")
    if edition.get("pendingChoices"):
        raise ValueError("source-edition choice remains unresolved")
    runtime = require_object(approval.get("runtime"), "accepted runtime")
    runtime_hash = runtime_identity(runtime, storage_root, runtime_roots)
    evidence = require_object(approval.get("evidence"), "acceptance evidence")
    if set(evidence) != {"editorial", "listening", "accent"}:
        raise ValueError("editorial, perceptual and regional-accent decisions are all required")
    for category, value in evidence.items():
        file_pin = verified_pin(value, [storage_root], f"{category} evidence")
        decision = require_object(load_json(file_pin["path"]), f"{category} decision")
        version_one(decision.get("schemaVersion"), f"{category} decision")
        subject = edition["editionSHA256"] if category == "editorial" else runtime_hash
        if decision.get("kind") != "narration-acceptance" or decision.get("accepted") is not True \
                or decision.get("locale") != locale or decision.get("category") != category \
                or decision.get("subjectSHA256") != subject:
            raise ValueError(f"{category} decision does not accept this exact locale/subject")
        reviewer = decision.get("reviewerKind")
        if reviewer != "human" and not (category in ("listening", "accent")
                and reviewer == "calibrated-audio-model" and decision.get("calibrationPassed") is True):
            raise ValueError(f"{category} decision requires a human or calibrated listening reviewer")
    return runtime, runtime_hash


def receipt_decision(receipt, item, runtime_hash, voice_id, storage_root):
    """Reuse matching intact raw PCM only; ASR, cues and listening remain pending."""
    result = {"action": "render-new-attempt", "contentOrListeningApproved": False, "readyForApp": False}
    try:
        receipt = require_object(receipt, "render receipt")
        version_one(receipt.get("schemaVersion"), "render receipt")
        if receipt.get("kind") != "narration-render-receipt" \
                or receipt.get("status") != "rendered-awaiting-audit" \
                or receipt.get("jobID") != job_identity(item, runtime_hash):
            raise ValueError("missing, rejected or nonmatching render receipt")
        for key in ("locale", "chapter", "mode", "sourceSHA256", "scriptSHA256"):
            if receipt.get(key) != item[key] or type(receipt.get(key)) is not type(item[key]):
                raise ValueError(f"render receipt has a different {key}")
        if receipt.get("runtimeSHA256") != runtime_hash:
            raise ValueError("render receipt runtime changed")
        files = require_object(receipt.get("files"), "rendered files")
        if set(files) != {"audio", "metadata"}:
            raise ValueError("render receipt must pin both raw audio and metadata")
        audio = verified_pin(files["audio"], [storage_root], "raw audio")
        metadata = verified_pin(files["metadata"], [storage_root], "raw metadata")
        if audio["path"] == metadata["path"]:
            raise ValueError("audio and metadata cannot alias")
        data = require_object(load_json(metadata["path"]), "raw metadata")
        version_one(data.get("schemaVersion"), "raw metadata")
        if data.get("locale") != item["locale"] or data.get("voice") != voice_id \
                or data.get("textSHA256") != item["textSHA256"]:
            raise ValueError("raw metadata has different source text/locale/voice")
        with wave.open(audio["path"], "rb") as source:
            params = source.getparams()
            if params.nchannels != 1 or params.sampwidth != 2 or params.comptype != "NONE" \
                    or not 8000 <= params.framerate <= 48000 or not 0 < params.nframes <= 6 * 3600 * params.framerate \
                    or type(data.get("sampleRate")) is not int or data["sampleRate"] != params.framerate:
                raise ValueError("raw narration requires bounded mono PCM16")
            ranges = chunk_ranges(data, params.nframes, params.framerate)
            frame_bytes = 0
            while chunk := source.readframes(65536):
                frame_bytes += len(chunk)
            if frame_bytes != params.nframes * 2:
                raise ValueError("raw narration WAV is truncated")
        if canonical([row["text"] for row in ranges]) != canonical(item["lines"]):
            raise ValueError("raw chunk metadata does not cover the unchanged reading")
        # These checks establish byte/text identity, not what the waveform says.
        return {**result, "action": "reuse-render", "reason": "matching-intact-raw-render-awaiting-independent-audit",
                "files": {"audio": audio, "metadata": metadata}}
    except (ValueError, KeyError, TypeError, OSError, EOFError, wave.Error) as error:
        return {**result, "reason": str(error)}


def find_render(receipts_root, item, runtime_hash, voice_id, storage_root):
    """Read append-only attempts as well as the earlier single-file format."""
    job_id = job_identity(item, runtime_hash)
    root = within(receipts_root, [storage_root], "receipts root")
    legacy = within(root / f"{job_id}.json", [storage_root], "receipt")
    attempts = within(root / job_id, [storage_root], "receipt attempts")
    candidates = [legacy] if legacy.is_file() else []
    if attempts.is_dir():
        paths = sorted(attempts.glob("*.json"))
        if len(paths) > 1024:
            raise ValueError("too many render attempts; audit the receipt catalog")
        candidates.extend(paths)
    last = {"action": "render-new-attempt", "reason": "no matching complete raw render",
            "contentOrListeningApproved": False, "readyForApp": False}
    for path in candidates:
        try:
            path = within(path, [storage_root], "receipt attempt")
            last = receipt_decision(load_json(path), item, runtime_hash, voice_id, storage_root)
        except (ValueError, OSError) as error:
            last = {**last, "action": "render-new-attempt", "reason": str(error)}
        if last["action"] == "reuse-render":
            return {**last, "receiptPath": str(path)}
    return {**last, "receiptPath": str(legacy)}


def build_plan(source, approvals, receipts_root, storage_root, runtime_roots):
    require_object(source, "inventory")
    version_one(source.get("schemaVersion"), "inventory")
    if source.get("kind") != "narration-production-source-inventory" \
            or set(source.get("editions", {})) != set(EDITIONS):
        raise ValueError("a complete six-edition inventory is required")
    approvals = require_object(approvals, "production acceptance")
    version_one(approvals.get("schemaVersion"), "production acceptance")
    accepted_editions = require_object(approvals.get("editions"), "accepted editions")
    if approvals.get("kind") != "narration-production-acceptance" or set(accepted_editions) - set(EDITIONS):
        raise ValueError("unexpected acceptance kind or edition")
    receipts_root = within(receipts_root, [storage_root], "receipts root")
    planned, edition_gates = [], {}
    for locale in EDITIONS:
        edition = source["editions"][locale]
        items = edition.get("items")
        if not isinstance(items, list) or len(items) != 162 \
                or {(item.get("locale"), item.get("chapter"), item.get("mode")) for item in items} != \
                {(locale, chapter, mode) for chapter in range(1, 82) for mode in MODES}:
            raise ValueError("edition readings are missing or duplicated")
        try:
            runtime, runtime_hash = acceptance_runtime(edition, accepted_editions.get(locale), locale,
                                                       storage_root, runtime_roots)
            edition_gates[locale] = {"accepted": True, "runtimeSHA256": runtime_hash}
        except (ValueError, KeyError, TypeError, OSError) as error:
            edition_gates[locale] = {"accepted": False, "reason": str(error),
                                     "pendingChoices": edition.get("pendingChoices", [])}
            planned.extend({"locale": locale, "chapter": item["chapter"], "mode": item["mode"],
                            "action": "blocked", "reason": str(error), "readyForApp": False} for item in items)
            continue
        for item in items:
            job_id = job_identity(item, runtime_hash)
            decision = find_render(receipts_root, item, runtime_hash, runtime["voiceID"], storage_root)
            planned.append({"locale": locale, "chapter": item["chapter"], "mode": item["mode"],
                            "jobID": job_id, "sourceSHA256": item["sourceSHA256"],
                            "scriptSHA256": item["scriptSHA256"], "runtimeSHA256": runtime_hash,
                            **decision})
    blocked = sum(item["action"] == "blocked" for item in planned)
    reused = sum(item["action"] == "reuse-render" for item in planned)
    return {"schemaVersion": 1, "kind": "narration-production-preflight-not-a-queue-batch",
            "renderCount": len(planned) - blocked - reused, "reuseCount": reused, "blockedCount": blocked,
            "allRenderGatesAccepted": blocked == 0, "editionGates": edition_gates, "items": planned,
            "queueBatch": None, "queueSubmitted": False, "readyForApp": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--core-map", type=Path, required=True)
    parser.add_argument("--storage-root", type=Path, required=True)
    parser.add_argument("--storage-mount", type=Path, required=True)
    parser.add_argument("--runtime-root", type=Path, action="append", default=[])
    parser.add_argument("--acceptance", type=Path)
    parser.add_argument("--receipts-root", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if not os.path.ismount(args.storage_mount):
        raise ValueError("NAS storage mount must be available; no local fallback")
    within(args.storage_root, [args.storage_mount], "storage root")
    report_path = within(args.report, [args.storage_root], "report")
    if report_path.exists():
        raise FileExistsError(report_path)
    source = inventory(args.book, args.core_map, args.storage_root)
    acceptance = load_json(args.acceptance) if args.acceptance else {
        "schemaVersion": 1, "kind": "narration-production-acceptance", "editions": {}}
    plan = build_plan(source, acceptance, args.receipts_root, args.storage_root, args.runtime_root)
    report = {"schemaVersion": 1, "kind": "narration-production-readiness-report",
              "inventory": source, "plan": plan, "inferenceExecuted": False, "readyForApp": False}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("x", encoding="utf-8") as output:
        json.dump(report, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write("\n")
    print(json.dumps({"report": pin(report_path, args.storage_root),
                      "manuscriptsChecked": source["manuscriptsChecked"],
                      "readingsChecked": source["readingsChecked"],
                      **{key: plan[key] for key in ("renderCount", "reuseCount", "blockedCount",
                                                  "queueSubmitted", "readyForApp")}}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"Narration preflight failed: {error}", file=sys.stderr)
        sys.exit(1)
