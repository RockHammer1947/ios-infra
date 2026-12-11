"""Local fixtures for the inference-free production budget."""

from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import wave

from production_capacity import audit_sample, pilot_sample, project_group, queue_snapshot


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ProductionCapacityTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.job_id = "a" * 12
        self.attempt_id = "b" * 32
        output = self.artifact(self.job_id, self.attempt_id, "audio.wav")
        with wave.open(str(output), "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            wav.writeframes(b"\x00\x00" * 48000)
        self.metadata = {"schemaVersion": 1, "sampleRate": 24000, "duration": 2,
            "model": "Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit", "voice": "Serena", "locale": "de-DE",
            "textSHA256": sha(b"Eins zwei"), "segments": [{"index": 0, "start": 0, "end": 2,
                                                         "text": "Eins zwei"}]}
        self.sidecar = output.with_suffix(".narration.json")
        self.sidecar.write_text(json.dumps(self.metadata))
        self.pilot = {"id": self.job_id, "attempt_id": self.attempt_id, "elapsed": 3,
                      "output": str(output), "output_sha": sha(output.read_bytes()),
                      "spec": json.dumps({"payload": {"chapter": 1, "mode": "original", "locale": "de-DE",
                          "voice": "Serena", "text": "Eins zwei", "scriptSHA256": "c" * 64}})}
        self.canonical = {("de-DE", 1, "original"): {"textSHA256": sha(b"Eins zwei"), "scriptSHA256": "c" * 64}}

    def artifact(self, job_id, attempt_id, leaf):
        path = self.root / "queue-runs" / job_id / attempt_id / "artifacts" / leaf
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def test_wav_and_current_text_are_checked_without_granting_approval(self):
        sample = pilot_sample(self.pilot, self.root, self.canonical)
        self.assertEqual((sample["audioSeconds"], sample["wallSeconds"], sample["words"]), (2, 3, 2))
        self.assertTrue(sample["matchesCurrentScript"])
        self.assertNotIn("approved", sample)
        self.canonical[("de-DE", 1, "original")]["scriptSHA256"] = "d" * 64
        self.assertFalse(pilot_sample(self.pilot, self.root, self.canonical)["matchesCurrentScript"])

    def test_mismatched_attempt_hash_is_not_used(self):
        row = {**self.pilot, "output_sha": "0" * 64}
        with self.assertRaisesRegex(ValueError, "artifact hash"):
            pilot_sample(row, self.root, self.canonical)

    def test_wrong_attempt_output_is_not_used(self):
        row = {**self.pilot, "attempt_id": "e" * 32}
        with self.assertRaisesRegex(ValueError, "attempt path"):
            pilot_sample(row, self.root, self.canonical)

    def test_timing_metadata_must_describe_submitted_text_and_pcm(self):
        self.metadata["segments"][0]["text"] = "Eins vier"
        self.sidecar.write_text(json.dumps(self.metadata))
        with self.assertRaisesRegex(ValueError, "submitted text"):
            pilot_sample(self.pilot, self.root, self.canonical)
        self.metadata["segments"][0]["text"] = "Eins zwei"
        self.metadata["duration"] = 3
        self.sidecar.write_text(json.dumps(self.metadata))
        with self.assertRaisesRegex(ValueError, "duration"):
            pilot_sample(self.pilot, self.root, self.canonical)

    def test_rehashed_truncated_pcm_is_not_a_timing_sample(self):
        wav = Path(self.pilot["output"])
        wav.write_bytes(wav.read_bytes()[:-2])
        row = {**self.pilot, "output_sha": sha(wav.read_bytes())}
        with self.assertRaisesRegex(ValueError, "truncated"):
            pilot_sample(row, self.root, self.canonical)

    def test_full_projection_scales_wall_and_audio_separately(self):
        estimates = project_group(10, [
            {"words": 2, "audioSeconds": 2, "wallSeconds": 1},
            {"words": 2, "audioSeconds": 4, "wallSeconds": 2},
            {"words": 2, "audioSeconds": 6, "wallSeconds": 6},
        ])
        self.assertEqual(estimates["audioSeconds"], {"low": 10, "mid": 20, "high": 30})
        self.assertEqual(estimates["ttsWallSeconds"], {"low": 5, "mid": 10, "high": 30})
        with self.assertRaisesRegex(ValueError, "comparable"):
            project_group(10, [{"words": 2, "audioSeconds": 2, "wallSeconds": 1}])

    def test_asr_time_only_when_audit_is_blind_and_audio_is_verified(self):
        audio = pilot_sample(self.pilot, self.root, self.canonical)
        output = self.artifact("1" * 12, "2" * 32, "audit.json")
        document = {"schemaVersion": 1, "assessment": "independent-chunk-ASR-and-acoustic-diagnostics",
            "offline": True, "expectedTextProvidedToASR": False, "samples": [{"audio": self.pilot["output"],
                "audioSHA256": self.pilot["output_sha"], "duration": 2, "locale": "de-DE"}]}
        row = {"id": "1" * 12, "attempt_id": "2" * 32, "elapsed": 1, "output": str(output),
               "title": "Chang Dao complete pilot segmented ASR v5 · de-DE"}
        output.write_text(json.dumps(document))
        row["output_sha"] = sha(output.read_bytes())
        self.assertEqual(audit_sample(row, self.root, {self.pilot["output"]: audio})["audioSeconds"], 2)
        with self.assertRaisesRegex(ValueError, "verified audio"):
            audit_sample(row, self.root, {})
        document["expectedTextProvidedToASR"] = True
        output.write_text(json.dumps(document))
        row["output_sha"] = sha(output.read_bytes())
        with self.assertRaisesRegex(ValueError, "blind ASR"):
            audit_sample(row, self.root, {self.pilot["output"]: audio})

    def test_live_queue_sidecar_is_not_treated_as_a_stable_snapshot(self):
        path = self.root / "queue.sqlite3"
        with closing(sqlite3.connect(path)) as db:
            db.execute("create table jobs (id text)")
        path.with_name(path.name + "-wal").touch()
        with self.assertRaisesRegex(ValueError, "stable queue"):
            queue_snapshot(path)

    def test_active_queue_is_not_treated_as_a_stable_snapshot(self):
        path = self.root / "queue.sqlite3"
        with closing(sqlite3.connect(path)) as db:
            db.execute("create table jobs (status text)")
            db.execute("insert into jobs values ('running')")
            db.commit()
        before = sha(path.read_bytes())
        with self.assertRaisesRegex(ValueError, "running"):
            queue_snapshot(path)
        self.assertEqual(sha(path.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
