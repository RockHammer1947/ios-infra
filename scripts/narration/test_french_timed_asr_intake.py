from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

from french_timed_asr_intake import check_chunk_evidence, check_sample_set, check_wave_readings, triage_chunk
from segmented_audio_audit import merge_results


class FrenchTimedASRIntakeTests(unittest.TestCase):
    def test_chapter_one_intake_never_accepts_wave_one_in_place_of_pilot(self):
        schedule = {"waves": [{"step": 1, "chapters": [1, 8, 38]}, {"step": 2, "chapters": [2]}]}
        readings = [{"chapter": c, "mode": m} for c in (1, 8, 38) for m in ("original", "interpretation")]
        pilot = {"pilot": True, "wave": 1}
        check_wave_readings(pilot, schedule, readings[:2])
        check_wave_readings({"wave": 1}, schedule, readings)
        for scope, tracks in ((pilot, readings), (pilot, readings[:1]), (pilot, readings[:1] * 2),
                              ({"wave": 1}, readings[:2]), ({**pilot, "wave": 2}, readings[:2]),
                              ({**pilot, "pilot": "true"}, readings[:2])):
            with self.subTest(scope=scope, tracks=len(tracks)), self.assertRaises(ValueError):
                check_wave_readings(scope, schedule, tracks)

    def test_treat_notation_as_inconclusive_and_keep_possible_lost_words(self):
        row = {"sourceChunk": 0, "start": 0, "end": 5}
        for expected, heard, lane in (
            ("C'est la Voie.", "C est la voix.", "notation-or-word-boundary"),
            ("Les sept.", "Les 7.", "notation-or-word-boundary"),
            ("Sima Guang.", "Simagwang.", "romanized-term-listen"),
            ("Bu shi.", "Bushy.", "romanized-term-listen"),
            ("Qu'est-ce qui se passe ?", "Qu'est-ce qui passe ?", "priority-listen"),
        ):
            with self.subTest(expected=expected):
                actual = triage_chunk({**row, "expected": expected, "recognized": heard})
                self.assertEqual(actual["lane"], lane)
                self.assertIsNone(actual["confirmedMisread"])

    def test_exact_queue_input_pins_and_sample_names(self):
        pins = {"audio": {"path": "/mnt/audio.wav", "sha256": "a"*64},
                "metadata": {"path": "/mnt/audio.narration.json", "sha256": "b"*64}}
        sources = {"fr-ch08-reflection": pins}
        assets = {"fr-ch08-reflection": pins["audio"], "fr-ch08-reflection_metadata": pins["metadata"]}
        spec = {"provider": "changdao-narration-segment-audit-24gib-v5", "profile": "default",
                "manifest": {"resources": {"device": "gpu", "min_available_gib": 24}},
                "payload": {"samples": [{"asset": "fr-ch08-reflection", "id": "fr-ch08-reflection"}]},
                "assets": {k: v["path"] for k, v in assets.items()}, "input_assets": assets}
        check_sample_set(spec, sources)
        bad = deepcopy(spec)
        bad["input_assets"]["fr-ch08-reflection"]["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            check_sample_set(bad, sources)
        bad = deepcopy(spec)
        bad["payload"]["prompt"] = "Not blind"
        with self.assertRaises(ValueError):
            check_sample_set(bad, sources)

    def test_check_exact_clip_and_reject_single_edited_timestamp(self):
        raw = b"\x01\x00"*24000
        buffer = BytesIO()
        with wave.open(buffer, "wb") as out:
            out.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            out.writeframes(raw)
        rng = {"index": 0, "startFrame": 0, "endFrame": 24000, "start": 0., "duration": 1., "text": "Bonjour."}
        observed = {"text": "Bonjour.", "segments": [{"id": 0, "start": .1, "end": .7, "text": "Bonjour.",
                     "words": [{"word": "Bonjour.", "start": .1, "end": .7}]}]}
        timed = merge_results([rng], [observed])
        timed["clipProvenance"] = [{"index": 0, "sourceFrames": [0, 24000],
                                    "clipSHA256": sha256(buffer.getvalue()).hexdigest()}]
        with TemporaryDirectory() as tmp:
            wav = Path(tmp)/"audio.wav"
            wav.write_bytes(buffer.getvalue())
            check_chunk_evidence(wav, [rng], [observed], timed)
            bad = deepcopy(timed)
            bad["segments"][0]["words"][0]["start"] = .2
            with self.assertRaises(ValueError):
                check_chunk_evidence(wav, [rng], [observed], bad)
            bad = deepcopy(timed)
            bad["clipProvenance"][0]["clipSHA256"] = "f"*64
            with self.assertRaises(ValueError):
                check_chunk_evidence(wav, [rng], [observed], bad)
