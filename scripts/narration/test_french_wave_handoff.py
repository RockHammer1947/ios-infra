from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest

from french_wave_handoff import choose_wave, make_asr_input, render_request, run
from production_executor import write_new
from production_preflight import load_json, pin


class FrenchWaveHandoffTests(unittest.TestCase):
    def fixture(self):
        chapters = [[1, 8, 38]] + [[c] for c in range(1, 82) if c not in (1, 8, 38)]
        rows = [{"locale": "fr-FR", "chapter": c, "mode": m, "jobID": f"{c:02d}-{m}",
                 "action": "render-new-attempt", "runtimeSHA256": "r"}
                for c in range(1, 82) for m in ("original", "interpretation")]
        schedule = {"kind": "french-first-worklist-never-enqueue", "locale": "fr-FR",
                    "editionSHA256": "a"*64, "queueSubmitted": False, "readyForApp": False,
                    "waves": [{"step": i, "chapters": wave, "readings": 2*len(wave)}
                              for i, wave in enumerate(chapters, 1)]}
        plan = {"kind": "narration-production-prepared-not-submitted", "queueSubmitted": False, "readyForApp": False,
                "renderScope": {"kind": "one-edition", "locale": "fr-FR", "blocked": 0, "planned": 162, "reused": 0},
                "preflight": {"editionGates": {"fr-FR": {"accepted": True, "runtimeSHA256": "r"}}, "items": rows}}
        return schedule, plan

    def test_first_wave_has_two_modes_of_only_the_three_selected_chapters(self):
        result = choose_wave(*self.fixture(), "a"*64, 1)
        self.assertEqual({r["chapter"] for r in result}, {1, 8, 38})
        self.assertEqual(len(result), 6)

    def test_pilot_handoff_emits_only_first_chapter_not_all_first_wave_jobs(self):
        schedule, full = self.fixture()
        pilot = deepcopy(full)
        pilot["renderScope"] = {"kind": "first-chapter-pilot", "locale": "fr-FR",
                                "chapter": 1, "blocked": 0, "reused": 0, "planned": 2}
        selected = choose_wave(schedule, pilot, "a"*64, 1, pilot=True)
        self.assertEqual([(r["chapter"], r["mode"]) for r in selected],
                         [(1, "original"), (1, "interpretation")])
        for invalid, wave, pilot_flag in ((full, 1, True), (pilot, 1, False), (pilot, 2, True)):
            with self.subTest(wave=wave, pilot=pilot_flag), self.assertRaises(ValueError):
                choose_wave(schedule, invalid, "a"*64, wave, pilot=pilot_flag)
        pilot["renderScope"]["planned"] = 6
        with self.assertRaisesRegex(ValueError, "Pilot counts"):
            choose_wave(schedule, pilot, "a"*64, 1, pilot=True)

    def test_wrong_revision_duplicate_and_blocked_edition_rejected(self):
        schedule, plan = self.fixture()
        for stale in ({"edition": "b"*64}, {"duplicate": True}, {"blocked": True}):
            s, p = deepcopy(schedule), deepcopy(plan)
            if stale.get("duplicate"):
                s["waves"][-1]["chapters"] = [8]
            if stale.get("blocked"):
                p["preflight"]["editionGates"]["fr-FR"]["accepted"] = False
            with self.assertRaises(ValueError):
                choose_wave(s, p, stale.get("edition", "a"*64), 1)

    def test_blind_request_uses_only_number_mode_and_existing_asset_paths(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            audio, sidecar = root/"audio.wav", root/"audio.narration.json"
            audio.touch()
            sidecar.touch()
            item = {"locale": "fr-FR", "chapter": 38, "mode": "interpretation", "jobID": "unique",
                    "lines": ["Do not leak my reference text"],
                    "files": {"audio": {"path": str(audio)}, "metadata": {"path": str(sidecar)}}}
            request = make_asr_input([item], root)
            self.assertNotIn("reference text", str(request))
            self.assertEqual(request["payload"], {"samples": [{"asset": "fr-ch38-interpretation",
                                                                 "id": "fr-ch38-interpretation"}]})
            self.assertEqual(set(request["assets"].values()), {str(audio.resolve()), str(sidecar.resolve())})
            with self.assertRaises(ValueError):
                make_asr_input([item, item], root)
            with self.assertRaises(ValueError):
                make_asr_input([{**item, "locale": "de-DE"}], root)

    def test_only_exact_pending_wave_is_emitted(self):
        schedule, plan = self.fixture()
        rows = choose_wave(schedule, plan, "a"*64, 1)
        rows[0]["action"] = "reuse-render"
        plan["batches"] = [{"jobs": [{"request": {"provider": "fr-renderer",
            "payload": {"jobID": row["jobID"], "locale": row["locale"], "chapter": row["chapter"],
                        "mode": row["mode"], "runtimeSHA256": row["runtimeSHA256"]}}}
            for row in plan["preflight"]["items"] if row["action"] == "render-new-attempt"]}]
        batch = render_request(rows, plan, "fr-renderer")
        self.assertEqual(len(batch["jobs"]), 5)
        self.assertEqual({r["request"]["payload"]["chapter"] for r in batch["jobs"]}, {1, 8, 38})
        with self.assertRaises(ValueError):
            render_request(rows, plan, "different-renderer")

    def test_staging_binds_scope_and_never_opens_a_queue(self):
        schedule, plan = self.fixture()
        rows = plan["preflight"]["items"]
        provider_id = "french-approved"
        plan["batches"] = [{"jobs": [{"request": {"provider": provider_id,
            "payload": {k: row[k] for k in ("jobID", "locale", "chapter", "mode", "runtimeSHA256")}}} for row in rows]}]
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            args = SimpleNamespace(**{key: root/key for key in ("book", "core_map", "config", "worklist", "acceptance",
                                                                "asr_provider", "output")}, stage="render", wave=1)
            args.book.write_bytes(b"A fixture only")
            args.core_map.write_bytes(b"{}")
            schedule["coreMapSHA256"] = pin(args.core_map, root)["sha256"]
            write_new(args.worklist, schedule)
            write_new(args.acceptance, {"editions": {"fr-FR": {"fixtureOnly": True}}})
            write_new(args.asr_provider, {"id": "changdao-narration-segment-audit-24gib-v5",
                                         "resources": {"device": "gpu", "min_available_gib": 24}})
            source = {"editions": {"fr-FR": {"editionSHA256": "a"*64}}, "coreMap": pin(args.core_map, root),
                      "chineseBook": pin(args.book, root)}
            descriptor = {"guardedQwen": True, "wrapper": {"id": provider_id,
                                                           "resources": {"min_available_gib": 24}}}
            with patch("french_wave_handoff.config_at", return_value={
                    "production_root": root, "storage_mount": root, "runtime_roots": [root]}), \
                 patch("french_wave_handoff.Path.is_mount", return_value=True), \
                 patch("french_wave_handoff.inventory", return_value=source), \
                 patch("french_wave_handoff.acceptance_runtime", return_value=({"voiceID": "Aiden"}, "r")), \
                 patch("french_wave_handoff.renderer", return_value=descriptor), \
                 patch("french_wave_handoff.prepare_batches", return_value=plan) as planner:
                result = run(args)
                with self.assertRaises(ValueError):
                    run(args)
                planner.assert_called_once_with(args.book, args.core_map, args.acceptance,
                                                args.config, edition_locale="fr-FR")
                plan["renderScope"].update(kind="first-chapter-pilot", chapter=1, planned=2)
                # The core planner must only produce the two pilot jobs.
                plan["batches"][0]["jobs"] = plan["batches"][0]["jobs"][:2]
                args.output = root/"pilot-output"
                args.pilot = True
                pilot = run(args)
                planner.assert_called_with(args.book, args.core_map, args.acceptance, args.config, pilot_locale="fr-FR")
                self.assertEqual(pilot["newRenderJobs"], 2)
                self.assertTrue(pilot["pilot"])
                first = load_json(args.output/"render-batch-unsubmitted.json")
                self.assertEqual({j["request"]["payload"]["chapter"] for j in first["jobs"]}, {1})
            staged = load_json(root/"output"/"render-batch-unsubmitted.json")
            self.assertEqual(len(staged["jobs"]), 6)
            self.assertEqual(result["newRenderJobs"], 6)
            self.assertFalse(result["queueSubmitted"])
            self.assertFalse(result["readyForApp"])
