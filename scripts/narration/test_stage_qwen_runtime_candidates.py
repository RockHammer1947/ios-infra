"""Offline provenance classification; no queue mutation or inference."""

import copy
import unittest

from stage_qwen_runtime_candidates import match_renderer, sample_key


class RuntimeCandidateTests(unittest.TestCase):
    def setUp(self):
        self.common = {"/python": "a" * 64, "/config.json": "b" * 64}
        self.profiles = {
            kind: {
                "argv": ["/python", runner, "--config", "/config.json",
                         "--request", "{request}", "--output", "{output}"],
                "historicalPins": {**self.common, runner: digest * 64},
            }
            for kind, runner, digest in (("plain", "/plain.py", "c"), ("guarded", "/guard.py", "d"))
        }

    def history(self, kind):
        profile = self.profiles[kind]
        return {"manifest": {"argv": profile["argv"], "resources": {"min_available_gib": 8}},
                "payload": {"seed": 42}, "deployment_pins": list(map(list, profile["historicalPins"].items()))}

    def test_different_renderers_are_not_interchangeable(self):
        self.assertEqual(match_renderer(self.history("plain"), self.profiles), "plain")
        self.assertEqual(match_renderer(self.history("guarded"), self.profiles), "guarded")
        self.assertIsNone(match_renderer(self.history("guarded"), {"plain": self.profiles["plain"]}))

    def test_current_runtime_match_requires_historical_bytes_and_seed(self):
        for change in ("seed", "pin", "duplicate"):
            with self.subTest(change=change):
                spec = copy.deepcopy(self.history("plain"))
                if change == "seed":
                    spec["payload"]["seed"] = 43
                elif change == "pin":
                    spec["deployment_pins"][0][1] = "e" * 64
                else:
                    spec["deployment_pins"].append(spec["deployment_pins"][0])
                self.assertIsNone(match_renderer(spec, self.profiles))

    def test_sample_path_is_bound_to_exact_queue_attempt_shape(self):
        job, attempt = "a" * 12, "b" * 32
        valid = f"/nas/queue-runs/{job}/{attempt}/artifacts/audio.wav"
        self.assertEqual(sample_key(valid, "/nas"), (job, attempt))
        for invalid in (valid.replace("/nas/", "/other/"), valid.replace("audio.wav", "review.wav"),
                        valid.replace("/artifacts/", "/sub/artifacts/")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                sample_key(invalid, "/nas")
