import hashlib
import json
from pathlib import Path
import plistlib
from tempfile import TemporaryDirectory
import unittest
import warnings
from zipfile import ZipFile

from changdao_release_artifact import bundle, check_release, identity
from localize_content import EDITIONS as EDITORIAL_EDITIONS
from production_preflight import pin, runtime_identity
from stage_changdao_release import baseline_at, collect_resources, compare_stage, verify_stage, write_stage


LOCALES = ("en-US", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT", "pt-BR")
ROOT = "Payload/Reader.app/"
CONTENT = "Frameworks/DaodejingContent.framework/"


def raw(value):
    return json.dumps(value, ensure_ascii=False).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


class ChangDaoReleaseArtifactTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.ipa = self.root / "reader.ipa"
        repo = Path(__file__).resolve().parents[2]
        english_manifest, english_book = baseline_at(repo)
        self.resources = {
            "Info.plist": plistlib.dumps({"CFBundleIdentifier": "com.rockhammerlabs.daodejing"}),
            "melo-en-fp32-v1.json": (repo / "RemoteModels/melo-en-fp32-v1.json").read_bytes(),
            CONTENT + "chapters-en.json": english_book,
            "PrivacyInfo.xcprivacy": (repo / "apps/DaodejingReader/Resources/PrivacyInfo.xcprivacy").read_bytes(),
        }
        for framework in ("Audio", "ModelDelivery", "ReaderFeature"):
            self.resources[f"Frameworks/{framework}.framework/PrivacyInfo.xcprivacy"] = (
                repo / f"Modules/{framework}/Resources/PrivacyInfo.xcprivacy").read_bytes()
        self.content = {**english_manifest, "contentVersion": "test.1"}
        self.receipts = {}
        for locale in LOCALES:
            if locale == "en-US":
                continue
            book = {"chapters": [{"number": n, "title": "Title", "original": [f"Text {n}."], "vernacular": [],
                                  "interpretation": [{"index": 1, "heading": "Heading", "quote": "Épreuve.",
                                                      "paragraphs": [f"Reflection {n}."]}], "notes": []}
                                 for n in range(1, 82)]}
            edition = {"locale": locale, "chapterCount": 81, "direction": "ltr",
                       "displayName": locale, "file": f"editions/chapters.{locale}.json",
                       "sha256": sha(raw(book)), "speech": {"quotePrefix": "Quote:\u00a0"}}
            self.content["editions"].append(edition)
            name = f"chapters-{locale}.json"
            self.resources[CONTENT + name] = raw(book)
            assets, objects, public, storage, accepted = [], [], [], [], {}
            for n in range(1, 82):
                for mode, text in (("original", f"Text {n}."),
                                   ("interpretation", f"Heading Quote: Épreuve. Reflection {n}.")):
                    a = {"chapter": n, "mode": mode, "duration": 2.5, "scriptSHA256": sha(text.encode())}
                    accepted[f"{n}.{mode}"] = sha(f"{locale}.{n}.{mode}.audit".encode())
                    for field, filename, mime in (("audio", "audio.m4a", "audio/mp4"),
                                                   ("timeline", "cues.json", "application/json")):
                        digest = sha(f"{locale}/{n}/{mode}/{filename}".encode())
                        path = f"narration/{locale}/test.1/ch{n:02d}-{mode}/{digest}/{filename}"
                        a[field] = {"path": path, "bytes": 2, "sha256": digest,
                                    "chunks": [{"offset": 0, "size": 2, "sha256": digest}]}
                        item = {"objectKey": path, "sha256": digest, "bytes": 2}
                        objects.append({**item, "contentType": mime, "source": f"/fixture/{filename}",
                                        "storageClass": "Standard"})
                        public.append({**item, "etag": '"fixture"', "rangesVerified": 1, "resumeSuffixVerified": True})
                        storage.append({**item, "etag": "fixture", "storageClass": "Standard"})
                    assets.append(a)
            manifest = {"schemaVersion": 1, "locale": locale, "contentVersion": "test.1", "voiceID": "fixture",
                        "voiceName": "Fixture", "baseURL": "https://narration.example.org", "assets": assets}
            self.catalog = {"publicationStatus": "approved-for-release", "manifest": manifest}
            self.resources[f"narration-catalog-{locale}.json"] = raw(self.catalog)
            approval = {"schemaVersion": 1, "decision": "approve-exact-narration-assets",
                        "locale": locale, "contentVersion": "test.1", "voiceID": "fixture", "voiceName": "Fixture",
                        "sourceVoice": "Fixture", "sourceModel": "Fixture", "contentAccepted": True,
                        "listeningAccepted": True, "editorialBookSHA256": identity(book),
                        "speechLayoutSHA256": sha(f"synthetic layout {locale}".encode()), "readings": accepted}
            plan = {"schemaVersion": 1, "kind": "narration-r2-offline-plan", "objects": objects,
                    "catalogCandidate": {"publicationStatus": "pending-r2-readback", "manifest": manifest},
                    "approvalSHA256": sha(raw(approval)), "speechLayoutSHA256": approval["speechLayoutSHA256"],
                    "requiresR2Readback": True,
                    "readyForApp": False, "networkWritesPerformed": False}
            transport = {"schemaVersion": 1, "kind": "narration-custom-domain-readback", "planSHA256": identity(plan),
                         "origin": manifest["baseURL"], "transportVerified": True, "objects": public,
                         "storageClassVerified": False, "readyForApp": False, "networkWritesPerformed": False}
            storage_report = {"schemaVersion": 1, "kind": "narration-r2-storage-readback", "planSHA256": identity(plan),
                              "transportReportSHA256": identity(transport), "origin": manifest["baseURL"],
                              "objectsVerified": len(storage), "objects": storage, "storageClassVerified": True,
                              "bucket": "fixture-bucket", "account": "0" * 32, "jurisdiction": "default", "pages": 4,
                              "readyForApp": False, "networkWritesPerformed": False}
            self.receipts[locale] = {"approval": approval, "plan": plan, "transport": transport, "storage": storage_report}

    def stage(self, *, duplicate=None):
        self.resources[CONTENT + "content-manifest.json"] = raw(self.content)
        with ZipFile(self.ipa, "w") as ipa:
            for name, data in self.resources.items():
                ipa.writestr(ROOT + name, data)
            if duplicate:
                ipa.writestr(ROOT + duplicate, self.resources[duplicate])
        evidence = self.root / "evidence"
        for locale, receipts in self.receipts.items():
            (evidence / locale).mkdir(parents=True, exist_ok=True)
            for name, data in receipts.items():
                (evidence / locale / f"{name}.json").write_bytes(raw(data))
        return evidence

    def check(self):
        return check_release(self.ipa, self.stage())

    def test_complete_real_shape_fixture(self):
        result = self.check()
        self.assertEqual(result["locales"], sorted(LOCALES))
        self.assertEqual(result["recordedReadings"], 972)
        self.assertEqual(result["r2StandardObjects"], 1944)
        self.assertEqual(result["firstPartyRequiredReasonManifests"], 4)

    def test_french_wave_rejects_other_editions_and_stray_manuscripts(self):
        with self.assertRaisesRegex(ValueError, "unexpected"):
            check_release(self.ipa, self.stage(), scope="french-first")
        allowed = {"en-US", "fr-FR"}
        self.content["editions"] = [row for row in self.content["editions"] if row["locale"] in allowed]
        for locale in set(LOCALES) - allowed:
            del self.resources[CONTENT + f"chapters-{locale}.json"]
            del self.resources[f"narration-catalog-{locale}.json"]
        evidence = self.stage()
        result = check_release(self.ipa, evidence, scope="french-first")
        self.assertEqual(result["locales"], sorted(allowed))
        self.assertEqual(result["recordedReadings"], 162)
        self.assertEqual(result["r2StandardObjects"], 324)
        self.resources[CONTENT + "chapters-de-DE.json"] = b"{}"
        with self.assertRaisesRegex(ValueError, "unexpected chapter"):
            check_release(self.ipa, self.stage(), scope="french-first")

    def test_french_stage_requires_exact_scope_and_no_other_acceptances(self):
        args = self.staging_inputs()
        with self.assertRaisesRegex(ValueError, "exactly"):
            collect_resources(*args, scope="french-first")
        args[1]["editions"] = {"fr-FR": args[1]["editions"]["fr-FR"]}
        files, seal = collect_resources(*args, scope="french-first")
        self.assertEqual(set(files), {"app/narration-catalog-fr-FR.json", "content/chapters-fr-FR.json",
                                     "content/chapters-en.json", "content/content-manifest.json"})
        self.assertEqual(seal["scope"], "french-first")
        stage = self.root / "stage-fr"
        write_stage(stage, files, seal)
        self.assertEqual(verify_stage(stage, args[4], args[6], scope="french-first"), seal)
        with self.assertRaisesRegex(ValueError, "scope"):
            verify_stage(stage, args[4], args[6], scope="all-regions")

    def test_baseline_uses_the_shipped_english_bytes_not_the_editable_draft(self):
        repo = Path(__file__).resolve().parents[2]
        _, book = baseline_at(repo)
        self.assertEqual(sha(book), "84f13d8563b821996dc4d1ece3d166cb632d2c061337cdbe25b09e69dff87422")

    def test_missing_or_misplaced_first_party_privacy_manifests_fail(self):
        paths = ["PrivacyInfo.xcprivacy", *(f"Frameworks/{name}.framework/PrivacyInfo.xcprivacy"
                 for name in ("Audio", "ModelDelivery", "ReaderFeature"))]
        for path in paths:
            with self.subTest(path=path):
                manifest = self.resources.pop(path)
                misplaced = str(Path(path).with_name("Resources") / "PrivacyInfo.xcprivacy")
                self.resources[misplaced] = manifest
                try:
                    with self.assertRaisesRegex(ValueError, "Missing first-party privacy manifest"):
                        self.check()
                finally:
                    del self.resources[misplaced]
                    self.resources[path] = manifest

    def test_first_party_privacy_rejects_duplicate_categories_and_wrong_reasons(self):
        path = "Frameworks/Audio.framework/PrivacyInfo.xcprivacy"
        original = self.resources[path]
        for problem in ("duplicate", "wrong reason", "corrupt plist"):
            with self.subTest(problem=problem):
                manifest = plistlib.loads(original)
                api = manifest["NSPrivacyAccessedAPITypes"]
                if problem == "duplicate":
                    api.append(api[0].copy())
                elif problem == "wrong reason":
                    api[0]["NSPrivacyAccessedAPITypeReasons"] = ["XX00.0"]
                self.resources[path] = b"invalid plist" if problem == "corrupt plist" else plistlib.dumps(manifest)
                try:
                    with self.assertRaisesRegex(ValueError, r"Invalid first-party privacy manifest.*Audio\.framework"):
                        self.check()
                finally:
                    self.resources[path] = original

    def test_relabelled_english_book_or_voice_origin_is_rejected(self):
        book_path = CONTENT + "chapters-en.json"
        english_book, english_entry = self.resources[book_path], self.content["editions"][0]
        book = json.loads(english_book)
        book["chapters"][0]["title"] += " Unexpected draft."
        self.resources[book_path] = raw(book)
        self.content["editions"][0] = {**english_entry, "sha256": sha(raw(book))}
        with self.assertRaisesRegex(ValueError, "shipped English"):
            self.check()
        self.resources[book_path] = english_book
        self.content["editions"][0] = english_entry
        self.content["editions"][0] = {**english_entry, "speech": {"quotePrefix": "Changed quote prefix: "}}
        with self.assertRaisesRegex(ValueError, "shipped English"):
            self.check()
        self.content["editions"][0] = english_entry
        model_path = "melo-en-fp32-v1.json"
        self.resources[model_path] = raw({**json.loads(self.resources[model_path]),
                                         "baseURL": "https://not-the-shipping-origin.example.org/"})
        with self.assertRaisesRegex(ValueError, "shipped English"):
            self.check()

    def test_english_only_archive_rejected_even_without_evidence(self):
        self.content["editions"] = self.content["editions"][:1]
        self.stage()
        archive = self.root / "test.xcarchive"
        main = archive / "Products/Applications/Reader.app"
        for name, data in self.resources.items():
            path = main / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "Missing bundled editions.*de-DE"):
            check_release(archive, None)

    def test_missing_receipts_or_extra_english_catalog_cannot_pass(self):
        self.stage()
        with self.assertRaisesRegex(ValueError, "evidence directory"):
            check_release(self.ipa, None)
        self.resources["narration-catalog-en-US.json"] = raw({})
        with self.assertRaisesRegex(ValueError, "unexpected catalogs"):
            self.check()

    def test_production_artifact_cannot_include_private_qa_resources(self):
        for relative in ("narration-qa-de-DE.json", "Frameworks/DaodejingContent.framework/narration-qa-de-DE.json",
                         "narration-qa-book-review.json"):
            with self.subTest(relative=relative):
                self.resources[relative] = raw({"publicationStatus": "private-listening-qa-only"})
                try:
                    with self.assertRaisesRegex(ValueError, "Private listening QA resource"):
                        self.check()
                finally:
                    del self.resources[relative]

    def test_production_artifact_cannot_embed_remotely_delivered_payloads(self):
        cases = {
            "Frameworks/Audio.framework/voices/preview.M4A": "narration audio",
            "download/voice-pack.tar.gz": "packed download",
            "Frameworks/Audio.framework/tts/vocoder.onnx": "model payload",
            "resources/model.mlmodelc/weights/weight.data": "model payload",
            "cache/tokens.txt": "model payload",
            "bundle/reading/cues.json": "narration cue",
            "Frameworks/Audio.framework/narration-catalog-de-DE.json": "catalog outside",
            "LaunchAnimation.mp4": "launch animation",
        }
        for relative, reason in cases.items():
            with self.subTest(relative=relative):
                self.resources[relative] = b"unintended payload"
                try:
                    with self.assertRaisesRegex(ValueError, reason):
                        self.check()
                finally:
                    del self.resources[relative]

    def test_pending_missing_or_stale_catalogs_cannot_pass(self):
        name = "narration-catalog-de-DE.json"
        initial = self.resources[name]
        for case in ("pending", "incomplete", "stale"):
            with self.subTest(case=case):
                catalog = json.loads(initial)
                if case == "pending":
                    catalog["publicationStatus"] = "pending-r2-readback"
                elif case == "incomplete":
                    catalog["manifest"]["assets"].pop()
                else:
                    catalog["manifest"]["assets"][0]["scriptSHA256"] = "a" * 64
                self.resources[name] = raw(catalog)
                with self.assertRaisesRegex(ValueError, "publication|readings|speech script"):
                    self.check()
        del self.resources[name]
        with self.assertRaisesRegex(ValueError, "missing catalogs"):
            self.check()

    def test_chapter_bytes_and_script_binding(self):
        name = CONTENT + "chapters-de-DE.json"
        book = json.loads(self.resources[name])
        book["chapters"][0]["interpretation"][0]["quote"] = "Different quote."
        self.resources[name] = raw(book)
        with self.assertRaisesRegex(ValueError, "chapter SHA-256"):
            self.check()
        self.content["editions"][1]["sha256"] = sha(raw(book))
        with self.assertRaisesRegex(ValueError, "speech script"):
            self.check()

    def test_updated_manifest_cannot_hide_unapproved_nonspoken_changes(self):
        name = CONTENT + "chapters-de-DE.json"
        book = json.loads(self.resources[name])
        book["chapters"][0]["vernacular"] = ["An unapproved display-only change."]
        self.resources[name] = raw(book)
        self.content["editions"][1]["sha256"] = sha(raw(book))
        with self.assertRaisesRegex(ValueError, "accepted editorial book"):
            self.check()

    def test_duplicate_bundle_entry_is_rejected(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            evidence = self.stage(duplicate="narration-catalog-de-DE.json")
        with self.assertRaisesRegex(ValueError, "Duplicate bundle entry"):
            check_release(self.ipa, evidence)

    def test_missing_duplicate_or_runtime_invalid_chapter_is_rejected(self):
        name = CONTENT + "chapters-de-DE.json"
        initial = self.resources[name]
        for case, expected in (("missing", "81 canonical"), ("duplicate", "81 canonical"),
                               ("runtime-invalid", "malformed chapter")):
            with self.subTest(case=case):
                book = json.loads(initial)
                if case == "missing":
                    book["chapters"].pop()
                elif case == "duplicate":
                    book["chapters"][-1]["number"] = 1
                else:
                    book["chapters"][0]["vernacular"] = "not decodable by Chapter"
                self.resources[name] = raw(book)
                self.content["editions"][1]["sha256"] = sha(raw(book))
                with self.assertRaisesRegex(ValueError, expected):
                    self.check()

    def test_approval_transport_and_storage_links(self):
        evidence = self.stage()
        folder = evidence / "de-DE"
        for filename, change, expected in (
            ("approval", lambda x: x.update(listeningAccepted=False), "approval"),
            ("plan", lambda x: x.update(speechLayoutSHA256="0" * 64), "accepted speech layout"),
            ("transport", lambda x: x["objects"][0].update(rangesVerified=0), "transport evidence"),
            ("storage", lambda x: x["objects"][0].update(storageClass="InfrequentAccess"), "R2 Standard"),
            ("storage", lambda x: x.update(transportReportSHA256="0" * 64), "storage receipt"),
        ):
            with self.subTest(filename=filename, expected=expected):
                path = folder / f"{filename}.json"
                original = path.read_bytes()
                edited = json.loads(original)
                change(edited)
                path.write_bytes(raw(edited))
                try:
                    with self.assertRaisesRegex(ValueError, expected):
                        check_release(self.ipa, evidence)
                finally:
                    path.write_bytes(original)

    def staging_inputs(self):
        """Complete but synthetic decisions, never generated outside the test."""
        provider = self.root / "provider.json"
        dependency = self.root / "runtime.py"
        dependency.write_bytes(b"# Synthetic only, never executed\n")
        provider.write_bytes(raw({"protocol": 1, "id": "fixture", "revision": "fixture",
                                  "dependencies": [str(dependency)], "output": "audio.wav", "output_kind": "audio",
                                  "argv": ["fixture"], "resources": {"device": "cpu"}}))
        runtime = {"provider": pin(provider, self.root), "dependencies": [pin(dependency, self.root)],
                   "voiceID": "Fixture", "assets": {}}
        runtime_hash = runtime_identity(runtime, self.root, [self.root])
        source, approvals = {}, {}
        for locale, receipts in self.receipts.items():
            book = json.loads(self.resources[CONTENT + f"chapters-{locale}.json"])
            manifest = receipts["plan"]["catalogCandidate"]["manifest"]
            approval = receipts["approval"]
            source_hash = sha(locale.encode())
            approval.update(sourceEditionSHA256=source_hash, runtimeSHA256=runtime_hash)
            items = []
            for chapter in book["chapters"]:
                n = chapter["number"]
                path = self.root / f"{locale}-{n}.json"
                path.write_bytes(raw(chapter))
                pinned = pin(path, self.root)
                manifest["assets"][2 * n - 1]["scriptSHA256"] = sha(
                    " ".join(f"Heading {EDITORIAL_EDITIONS[locale]['prefix']}Épreuve. Reflection {n}.".split()).encode()
                )
                for asset in manifest["assets"][2 * n - 2:2 * n]:
                    items.append({"locale": locale, "chapter": n, "mode": asset["mode"], "manuscript": pinned,
                                  "sourceSHA256": pinned["sha256"], "scriptSHA256": asset["scriptSHA256"]})
            source[locale] = {"editionSHA256": source_hash, "editorialBookSHA256": identity(book),
                              "speechLayoutSHA256": approval["speechLayoutSHA256"],
                              "pendingChoices": [], "items": items}
            decision_pins = {}
            for category in ("editorial", "listening", "accent"):
                decision = self.root / f"{locale}-{category}.json"
                decision.write_bytes(raw({"schemaVersion": 1, "kind": "narration-acceptance", "accepted": True,
                                          "locale": locale, "category": category, "reviewerKind": "human",
                                          "subjectSHA256": source_hash if category == "editorial" else runtime_hash}))
                decision_pins[category] = pin(decision, self.root)
            approvals[locale] = {"sourceEditionSHA256": source_hash, "runtime": runtime, "evidence": decision_pins}
            receipts["plan"]["approvalSHA256"] = sha(raw(approval))
            for key in ("transport", "storage"):
                receipts[key]["planSHA256"] = identity(receipts["plan"])
            receipts["storage"]["transportReportSHA256"] = identity(receipts["transport"])
        baseline = ({**self.content, "editions": self.content["editions"][:1]},
                    self.resources[CONTENT + "chapters-en.json"])
        return ({"editions": source},
                {"schemaVersion": 1, "kind": "narration-production-acceptance", "editions": approvals},
                self.root, [self.root], self.stage(), "test.1", baseline)

    def test_stage_all_editions_and_compare_exact_archive_files(self):
        args = self.staging_inputs()
        files, seal = collect_resources(*args)
        stage = self.root / "stage"
        write_stage(stage, files, seal)
        self.assertEqual(verify_stage(stage, args[4], args[6]), seal)
        self.assertEqual(len(files), 14)
        self.assertFalse(seal["networkWritesPerformed"])
        self.assertEqual((stage / "content/chapters-en.json").read_bytes(), args[6][1])
        with self.assertRaisesRegex(ValueError, "fresh directory"):
            write_stage(stage, files, seal)
        bundle_files = {CONTENT + k.split("/", 1)[1] if k.startswith("content/") else k.split("/", 1)[1]: v
                        for k, v in files.items()}
        bundle_files["Info.plist"] = self.resources["Info.plist"]
        with ZipFile(self.ipa, "w") as ipa:
            for name, data in bundle_files.items():
                ipa.writestr(ROOT + name, data)
        with bundle(self.ipa) as (read, _):
            compare_stage(read, stage)
        bundle_files["narration-catalog-de-DE.json"] += b"\n"
        with self.assertRaisesRegex(ValueError, "differs from the verified resource stage"):
            compare_stage(bundle_files.__getitem__, stage)
        (stage / "content/chapters-de-DE.json").write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "resource bytes changed"):
            verify_stage(stage, args[4], args[6])

    def test_staging_rejects_incomplete_stale_or_wrong_acceptance(self):
        args = self.staging_inputs()
        approvals = args[1]["editions"]
        german = approvals.pop("de-DE")
        with self.assertRaisesRegex(ValueError, "exactly"):
            collect_resources(*args)
        approvals["de-DE"] = german
        german["sourceEditionSHA256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "editorial acceptance is missing or stale"):
            collect_resources(*args)
        german["sourceEditionSHA256"] = args[0]["editions"]["de-DE"]["editionSHA256"]
        receipt = args[4] / "de-DE/approval.json"
        edited = json.loads(receipt.read_bytes())
        edited["runtimeSHA256"] = "0" * 64
        receipt.write_bytes(raw(edited))
        plan = args[4] / "de-DE/plan.json"
        obj = json.loads(plan.read_bytes())
        obj["approvalSHA256"] = sha(raw(edited))
        plan.write_bytes(raw(obj))
        with self.assertRaisesRegex(ValueError, "accepted source and narrator runtime"):
            collect_resources(*args)

    def test_resealed_stage_cannot_replace_editorial_text_without_new_approval(self):
        args = self.staging_inputs()
        files, seal = collect_resources(*args)
        name = "content/chapters-de-DE.json"
        book = json.loads(files[name])
        book["chapters"][0]["title"] = "Unapproved title"
        files[name] = raw(book)
        manifest_name = "content/content-manifest.json"
        manifest = json.loads(files[manifest_name])
        next(entry for entry in manifest["editions"] if entry["locale"] == "de-DE")["sha256"] = sha(files[name])
        files[manifest_name] = raw(manifest)
        for path in (name, manifest_name):
            seal["files"][path] = sha(files[path])
        stage = self.root / "resealed-stage"
        write_stage(stage, files, seal)
        with self.assertRaisesRegex(ValueError, "accepted editorial book"):
            verify_stage(stage, args[4], args[6])

    def test_stage_checks_delivery_against_current_swift_layout(self):
        args = self.staging_inputs()
        args[0]["editions"]["de-DE"]["speechLayoutSHA256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "accepted source"):
            collect_resources(*args)


if __name__ == "__main__":
    unittest.main()
