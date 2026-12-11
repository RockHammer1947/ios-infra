from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from batch_narration_qa import EXPECTED, alignment_follow_up, run_batch
from production_preflight import pin


class BatchNarrationQATests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.source = {"kind": "narration-production-source-inventory", "editions": {}}
        for locale, chapter, mode in sorted(EXPECTED):
            edition = self.source["editions"].setdefault(
                locale, {"editionSHA256": sha256(locale.encode()).hexdigest(), "items": []})
            row = {"locale": locale, "chapter": chapter, "mode": mode, "scriptSHA256": "0" * 64}
            edition["items"].append(row)
        self.item = next(row for row in self.source["editions"]["de-DE"]["items"]
                         if row["chapter"] == 1 and row["mode"] == "original")
        self.item.update(schemaVersion=1, lines=["Wasser."], segments=["Wasser."], sourceSHA256="1" * 64,
                         scriptSHA256=sha256("Wasser.".encode()).hexdigest())
        script = self.write("script.json", self.item)
        self.item["script"] = pin(script, self.root)
        audio = self.root / "take.wav"
        with wave.open(str(audio), "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            w.writeframes(b"\0\0" * 24000)
        self.metadata = {"schemaVersion": 1, "locale": "de-DE", "voice": "Fixture",
                         "model": "Local test", "sampleRate": 24000, "duration": 1,
                         "segments": [{"index": 0, "text": "Wasser.", "start": 0, "end": 1}]}
        metadata = self.write("sidecar.json", self.metadata)
        self.transcript = {"language": "de", "expectedTextProvidedToASR": False,
                           "timestampMethod": "exact-source-frame-offset-only",
                           "sourceAudioSHA256": sha256(audio.read_bytes()).hexdigest(),
                           "sourceMetadataSHA256": sha256(metadata.read_bytes()).hexdigest(),
                           "chunks": [{"index": 0, "sourceFrames": [0, 24000], "expected": "Wasser.",
                                       "timeOffset": 0, "duration": 1}],
                           "segments": [{"narrationChunk": 0, "start": 0, "end": 1,
                                         "words": [{"word": "Wasser.", "start": .1, "end": .8}]}]}
        transcript = self.write("asr.json", self.transcript)
        self.request = {"schemaVersion": 1, "kind": "narration-technical-qa-input",
                        "sourceEditions": {locale: row["editionSHA256"]
                                           for locale, row in self.source["editions"].items()},
                        "readings": [{"locale": "de-DE", "chapter": 1, "mode": "original", "audio": str(audio),
                                      "metadata": str(metadata), "transcript": str(transcript)}]}

    def write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value))
        return path

    def run_qa(self, encode=None):
        return run_batch(self.source, self.request, self.root, self.root, encode)

    def test_reports_all_972_without_promoting_exact_cues(self):
        report = self.run_qa()
        self.assertEqual(len(report["readings"]), 972)
        self.assertEqual(report["counts"], {"alignment-pass": 1, "missing-input": 971})
        self.assertFalse(report["timelineApproved"])
        self.assertFalse(report["readyForApp"])
        self.assertFalse(report["networkWritesPerformed"])

    def test_french_scope_counts_the_whole_edition_and_rejects_other_audio(self):
        self.request["sourceEditions"] = {"fr-FR": self.source["editions"]["fr-FR"]["editionSHA256"]}
        with self.assertRaisesRegex(ValueError, "outside.*scope"):
            run_batch(self.source, self.request, self.root, self.root, locale="fr-FR")
        self.request["readings"] = []
        report = run_batch(self.source, self.request, self.root, self.root, locale="fr-FR")
        self.assertEqual(report["counts"], {"missing-input": 162})
        self.assertEqual({r["locale"] for r in report["readings"]}, {"fr-FR"})

    def test_misread_does_not_encode_and_is_not_confused_with_stale_evidence(self):
        self.transcript["segments"][0]["words"][0]["word"] = "Wein."
        self.write("asr.json", self.transcript)
        with patch("batch_narration_qa.encode_package") as encode:
            report = self.run_qa(self.root)
            self.assertEqual(report["counts"]["alignment-review"], 1)
            encode.assert_not_called()
        finding = next(row for row in report["readings"] if row["state"] == "alignment-review")
        self.assertEqual(finding["suspectChunks"][0]["recognized"], "Wein.")
        self.assertEqual(finding["suspectChunks"][0]["sourceChunk"], 0)
        self.transcript["sourceAudioSHA256"] = "0" * 64
        self.write("asr.json", self.transcript)
        self.assertEqual(self.run_qa()["counts"]["invalid-evidence"], 1)

    def test_known_notation_stays_auditable_even_if_other_chunks_still_block_the_track(self):
        metadata = {"locale": "fr-FR", "duration": 4}
        timed = {"chunks": [{"index": 0, "expected": "Sept portes.", "timeOffset": 0, "duration": 2},
                            {"index": 1, "expected": "Elles restent.", "timeOffset": 2, "duration": 2}],
                 "segments": [{"narrationChunk": 0, "words": [{"word": "7", "start": .1, "end": .5},
                              {"word": "portes.", "start": .5, "end": 1}]},
                              {"narrationChunk": 1, "words": [{"word": "restent.", "start": 2.5, "end": 3}]}]}
        observations = []
        suspect = alignment_follow_up(metadata, timed, localized_observations=observations)
        self.assertEqual([row["sourceChunk"] for row in suspect], [1])
        self.assertEqual([(row["sourceChunk"], row["sourceText"], row["timingAccepted"])
                          for row in observations], [(0, "Sept", False)])

    def test_duplicate_revisions_and_stale_editions_do_not_silently_win(self):
        candidate = self.request["readings"][0]
        self.request["readings"].append(deepcopy(candidate))
        with self.assertRaisesRegex(ValueError, "Duplicate reading"):
            self.run_qa()
        self.request["readings"].pop()
        self.request["sourceEditions"]["de-DE"] = "1" * 64
        with self.assertRaisesRegex(ValueError, "different source editions"):
            self.run_qa()

    def test_encode_is_explicit_and_existing_package_is_reported_not_approved(self):
        package = {"path": str(self.root / "existing"), "audioBytes": 10, "cueBytes": 20}
        with patch("batch_narration_qa.encode_package", return_value=(package, "reused")) as encode:
            self.run_qa()
            encode.assert_not_called()
            report = self.run_qa(self.root)
            encode.assert_called_once()
        reading = next(row for row in report["readings"] if row["state"] == "technical-package-pass")
        self.assertEqual(reading["packageAction"], "reused")
        self.assertFalse(report["perceptualAcceptanceEstablished"])
