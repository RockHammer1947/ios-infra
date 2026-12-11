import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from assemble_repaired_reading import assemble


class AssembleRepairTests(unittest.TestCase):
    def specimen(self, root, name, segments, values, voice="Serena"):
        wav = root / (name + ".wav")
        meta = root / (name + ".narration.json")
        rate = 8000
        with wave.open(str(wav), "wb") as out:
            out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            out.writeframes(struct.pack(f"<{len(values)}h", *values))
        meta.write_text(json.dumps({
            "schemaVersion": 1, "locale": "de-DE", "voice": voice, "model": "Qwen",
            "sampleRate": rate, "duration": len(values) / rate,
            "segments": [{"index": i, "text": text, "start": first / rate, "end": last / rate}
                         for i, (text, first, last) in enumerate(segments)],
        }))
        return {"audio": str(wav), "metadata": str(meta),
                "audioSHA256": hashlib.sha256(wav.read_bytes()).hexdigest(),
                "metadataSHA256": hashlib.sha256(meta.read_bytes()).hexdigest()}

    def test_same_voice_splice_preserves_untouched_pcm_and_keeps_new_sentence_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = self.specimen(root, "base", [("Alt.", 0, 2), ("Erste. Zweite.", 3, 5), ("Weiter.", 6, 8)],
                                 [1, 1, 0, 2, 2, 0, 3, 3, 0])
            alt = self.specimen(root, "alt", [("Erste.", 0, 2), ("Zweite.", 3, 5)], [4, 4, 0, 5, 5])
            report = assemble({"schemaVersion": 1, "base": base, "repairs": [{"chunkIndex": 1, **alt}]},
                              root, root / "candidate")
            with wave.open(str(root / "candidate/audio.wav"), "rb") as audio:
                self.assertEqual(list(struct.unpack("<12h", audio.readframes(12))),
                                 [1, 1, 0, 4, 4, 0, 5, 5, 0, 3, 3, 0])
            meta = json.loads((root / "candidate/audio.narration.json").read_bytes())
            self.assertEqual([s["text"] for s in meta["segments"]], ["Alt.", "Erste.", "Zweite.", "Weiter."])
            self.assertEqual([round(s["start"] * 8000) for s in meta["segments"]], [0, 3, 6, 9])
            self.assertEqual(report["repairs"][0]["outputFrames"], [3, 8])
            self.assertFalse(report["readyForApp"])

    def test_tampered_changed_text_and_wrong_voice_cannot_enter_assembly(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = self.specimen(root, "base", [("Erste.", 0, 2)], [1, 1])
            wrong_voice = self.specimen(root, "voice", [("Erste.", 0, 2)], [2, 2], voice="Ryan")
            wrong_text = self.specimen(root, "text", [("Zweite.", 0, 2)], [2, 2])
            valid = self.specimen(root, "valid", [("Erste.", 0, 2)], [2, 2])
            for repair in [wrong_voice, wrong_text, {**valid, "audioSHA256": "0" * 64}]:
                with self.subTest(repair=repair), self.assertRaises(ValueError):
                    assemble({"schemaVersion": 1, "base": base, "repairs": [{"chunkIndex": 0, **repair}]},
                             root, root / "candidate")
                self.assertFalse((root / "candidate").exists())

    def test_batch_assembly_can_preserve_chapter_indices_with_sentence_level_repairs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = self.specimen(root, "base", [("Erste. Zweite.", 0, 2), ("Weiter.", 3, 5)],
                                 [1, 1, 0, 2, 2])
            alt = self.specimen(root, "alt", [("Erste.", 0, 2), ("Zweite.", 3, 5)], [4, 4, 0, 5, 5])
            report = assemble({"schemaVersion": 1, "base": base, "preserveChunkBoundaries": True,
                               "repairs": [{"chunkIndex": 0, **alt}]}, root, root / "candidate")
            meta = json.loads((root / "candidate/audio.narration.json").read_bytes())
            self.assertEqual([(s["index"], s["text"]) for s in meta["segments"]],
                             [(0, "Erste. Zweite."), (1, "Weiter.")])
            self.assertEqual([round(s["start"] * 8000) for s in meta["segments"]], [0, 6])
            self.assertEqual(report["repairs"][0]["outputFrames"], [0, 5])


if __name__ == "__main__":
    unittest.main()
