import hashlib
import json
from pathlib import Path
import random
import shutil
import tempfile
import unittest
from unittest.mock import patch
import wave
from array import array

from narration_r2_preflight import build_plan, checked_package, release_origin
from package_reading import aligned_cues, encode_delivery_audio, file_contract, file_sha256
from production_preflight import identity as canonical_hash


class NarrationR2PreflightTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "AAC tools required")
    def test_same_duration_aac_from_another_take_cannot_enter_french_delivery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            audio, metadata, transcript, script, delivered, timeline, audit_path, reading_path, other = (
                root / name for name in ("source.wav", "source.json", "asr.json", "script.json", "audio.m4a",
                                         "cues.json", "package-audit.json", "reading.json", "other.wav"))
            for target, seed in ((audio, 23), (other, 39)):
                rng = random.Random(seed)
                last = 0
                samples = array("h")
                for _ in range(72_000):
                    last = round(last * .93 + rng.randrange(-1600, 1601))
                    samples.append(last)
                with wave.open(str(target), "wb") as wav:
                    wav.setparams((1, 2, 24_000, 0, "NONE", "not compressed"))
                    wav.writeframes(samples.tobytes())
            text = "L’eau nourrit."
            speech_hash = hashlib.sha256(text.encode()).hexdigest()
            meta = {"schemaVersion": 1, "locale": "fr-FR", "voice": "Aiden", "model": "local",
                    "sampleRate": 24_000, "duration": 3,
                    "segments": [{"index": 0, "start": 0, "end": 3, "text": text}]}
            metadata.write_text(json.dumps(meta))
            spoken = {"schemaVersion": 1, "chapter": 1, "mode": "original", "locale": "fr-FR",
                      "lines": [text], "segments": [text], "scriptSHA256": speech_hash}
            script.write_text(json.dumps(spoken))
            blind = {"language": "fr", "expectedTextProvidedToASR": False,
                     "timestampMethod": "exact-source-frame-offset-only",
                     "sourceAudioSHA256": file_sha256(audio), "sourceMetadataSHA256": file_sha256(metadata),
                     "chunks": [{"index": 0, "sourceFrames": [0, 72_000], "expected": text,
                                 "timeOffset": 0, "duration": 3}],
                     "segments": [{"narrationChunk": 0, "start": 0, "end": 3,
                                   "words": [{"word": "L’eau", "start": .2, "end": 1},
                                             {"word": "nourrit.", "start": 1.1, "end": 2}]}]}
            transcript.write_text(json.dumps(blind))
            timeline.write_text(json.dumps(aligned_cues(meta, blind, spoken)))

            def write_contract():
                prefix = "diagnostic/fr-FR/ch01-original"
                reading = {**{k: spoken[k] for k in ("chapter", "mode", "scriptSHA256")}, "duration": 3,
                           "audio": file_contract(delivered, prefix + "/audio.m4a"),
                           "timeline": file_contract(timeline, prefix + "/cues.json")}
                reading_path.write_text(json.dumps(reading))
                record = {"reading": reading, "locale": "fr-FR", "voice": "Aiden",
                          "decodeCheck": "passed", "status": "diagnostic-only-not-approved-for-publication"}
                for role, digest, path in (("sourceAudio", "sourceSHA256", audio),
                                          ("sourceMetadata", "sourceMetadataSHA256", metadata),
                                          ("sourceTranscript", "sourceTranscriptSHA256", transcript),
                                          ("appScript", "appScriptFileSHA256", script)):
                    record.update({role: str(path), digest: file_sha256(path)})
                audit_path.write_text(json.dumps(record))

            encode_delivery_audio(audio, delivered, 3)
            write_contract()
            self.assertFalse(checked_package(root, root.parent)["readyForApp"])
            delivered.unlink()
            encode_delivery_audio(other, delivered, 3)
            write_contract()
            with self.assertRaisesRegex(ValueError, "AAC does not match the exact source PCM"):
                checked_package(root, root.parent)

    def fixture(self, root):
        root = root.resolve()
        approval = root / "approval.json"
        rows, layout = {}, {}
        paths = []
        packages = {}
        for chapter in range(1, 82):
            for mode in ("original", "interpretation"):
                identity = f"{chapter}.{mode}"
                d = root / identity
                d.mkdir()
                paths.append(str(d))
                digest = hashlib.sha256(identity.encode()).hexdigest()
                rows[identity] = digest
                layout[identity] = canonical_hash(["Text one.", "Text two."])
                reading = {"chapter": chapter, "mode": mode, "scriptSHA256": digest, "duration": 1}
                for key, name in (("audio", "audio.m4a"), ("timeline", "cues.json")):
                    reading[key] = {"path": name, "bytes": 1, "sha256": digest, "chunks": []}
                packages[d] = {"reading": reading, "locale": "de-DE", "voice": "Serena",
                               "model": "Local", "packageAuditSHA256": digest,
                               "segmentSequenceSHA256": layout[identity]}
        decision = {"schemaVersion": 1, "decision": "approve-exact-narration-assets", "locale": "de-DE",
                    "contentVersion": "de-v1", "voiceID": "serena", "voiceName": "Serena",
                    "sourceVoice": "Serena", "sourceModel": "Local",
                    "contentAccepted": True, "listeningAccepted": True,
                    "editorialBookSHA256": "a" * 64, "speechLayoutSHA256": canonical_hash(layout),
                    "readings": rows}
        approval.write_text(json.dumps(decision))
        request = {"schemaVersion": 1, "locale": "de-DE", "contentVersion": "de-v1",
                   "baseURL": "https://narration.rockhammerlabs.com", "storageClass": "Standard",
                   "approval": {"path": str(approval), "sha256": hashlib.sha256(approval.read_bytes()).hexdigest()},
                   "packages": paths}
        return request, packages

    def test_complete_release_creates_only_a_non_publishable_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request, packages = self.fixture(root)
            with patch("narration_r2_preflight.checked_package", side_effect=lambda path, _: packages[path]):
                plan = build_plan(request, root)
            self.assertEqual(len(plan["objects"]), 324)
            self.assertEqual(len(plan["catalogCandidate"]["manifest"]["assets"]), 162)
            self.assertEqual(plan["catalogCandidate"]["publicationStatus"], "pending-r2-readback")
            self.assertFalse(plan["readyForApp"])
            self.assertTrue(all(obj["storageClass"] == "Standard" and obj["objectKey"].startswith("narration/de-DE/de-v1/")
                                for obj in plan["objects"]))

    def test_release_refuses_incomplete_books_wrong_hash_and_unapproved_take(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request, packages = self.fixture(root)
            for change in ({"packages": request["packages"][:-1]},
                           {"approval": {**request["approval"], "sha256": "0" * 64}},
                           {"storageClass": "InfrequentAccess"}, {"locale": "en-US"}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    build_plan({**request, **change}, root)
            with patch("narration_r2_preflight.checked_package", side_effect=lambda path, _: {
                **packages[path], "packageAuditSHA256": "0" * 64
            }), self.assertRaisesRegex(ValueError, "exact packaged"):
                build_plan(request, root)

    def test_diagnostic_and_local_origins_are_never_accepted(self):
        for url in ("http://assets.example.org", "https://example.r2.dev", "https://127.0.0.1",
                    "https://assets.example.org?token=test", "https://assets.example.org/a/../b",
                    "https://user:password@assets.example.org"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                release_origin(url)

    def test_correctly_pinned_but_unapproved_listening_still_blocks_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request, _ = self.fixture(root)
            path = Path(request["approval"]["path"])
            decision = json.loads(path.read_bytes())
            decision["listeningAccepted"] = False
            path.write_text(json.dumps(decision))
            request["approval"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "existing exact edition approval"):
                build_plan(request, root)

    def test_duplicate_package_cannot_fill_a_missing_reading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request, _ = self.fixture(root)
            request["packages"][-1] = request["packages"][0]
            with self.assertRaisesRegex(ValueError, "Duplicate narration package"):
                build_plan(request, root)

    def test_no_exact_editorial_book_pin_stops_before_opening_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request, _ = self.fixture(root)
            path = Path(request["approval"]["path"])
            decision = json.loads(path.read_bytes())
            del decision["editorialBookSHA256"]
            path.write_text(json.dumps(decision))
            request["approval"]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            with patch("narration_r2_preflight.checked_package") as package:
                with self.assertRaisesRegex(ValueError, "approved editorial book"):
                    build_plan(request, root)
                package.assert_not_called()

    def test_same_spoken_text_with_old_grouping_cannot_plan_upload(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request, packages = self.fixture(root)
            old = next(iter(packages.values()))
            old["segmentSequenceSHA256"] = canonical_hash(["Text one. Text two."])
            with patch("narration_r2_preflight.checked_package", side_effect=lambda path, _: packages[path]):
                with self.assertRaisesRegex(ValueError, "accepted speech layout"):
                    build_plan(request, root)
