import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import voice_review_response
from regional_voice_handoff import blind_panel, preserve_blind_order, spoken_script_matches, verify_prior_blind_source
from voice_review_response import FORM_SCRIPT, export_controls, verify_listening_copies, verify_voice_return, voice_packet


class RegionalVoiceHandoffTests(unittest.TestCase):
    def test_spoken_identity_not_just_same_chapter(self):
        current = {"locale": "pt-PT", "chapter": 38, "mode": "interpretation",
                   "scriptSHA256": "a" * 64, "lines": ["texto"], "sourceSHA256": "c" * 64}
        self.assertTrue(spoken_script_matches({**current, "sourceSHA256": "d" * 64}, current))
        for changes in ({"locale": "pt-BR"}, {"lines": ["other"]},
                        {"scriptSHA256": "b" * 64}, {"mode": "original"}):
            self.assertFalse(spoken_script_matches({**current, **changes}, current))

    def test_short_listening_does_not_reveal_source_identity(self):
        panel = blind_panel("pt-PT", "<text>", [
            {"label": "A", "path": "audio/pt-PT-A.wav", "voice": "Aiden", "audio": "/nas/input.wav"}])
        self.assertIn("&lt;text&gt;", panel)
        self.assertIn('src="audio/pt-PT-A.wav"', panel)
        for forbidden in ("Aiden", "/nas/input.wav", "<text>"):
            self.assertNotIn(forbidden, panel)

    def test_pinned_findings_are_not_voice_acceptance(self):
        edition = {"editionSHA256": "c" * 64, "pilots": [],
                   "short": [{"label": letter, "audioSHA256": f"{index:x}" * 64, "duration": 12,
                              "voice": "unblinded-name", "audio": "/private/file.wav"}
                             for index, letter in enumerate("ABCD")]}
        packet = voice_packet("pt-PT", edition, "d" * 64)
        form = export_controls(packet)
        for secret in ("unblinded-name", "/private/file.wav"):
            self.assertNotIn(secret, form)
        response = {**packet, "kind": "voice-review-response", "familiarity": "native-or-equivalent",
                    "preferredTake": "A", "clips": [{**row, "accent": "fits", "delivery": "fits",
                                                      "timestampSeconds": None, "notes": ""}
                                                     for row in packet["clips"]]}
        response["clips"][1].update(delivery="revise", timestampSeconds=2.4, notes="One word is cut off.")
        result = verify_voice_return(packet, response)
        self.assertEqual(result["reviewedClips"], 4)
        self.assertEqual(result["followUp"][0]["id"], "short-B")
        self.assertFalse(result["narratorApproved"])
        self.assertFalse(result["productionApproval"])
        for change in (lambda row: row.update(locale="pt-BR"),
                       lambda row: row.update(packetSHA256="0" * 64),
                       lambda row: row.update(familiarity="comprehension-only"),
                       lambda row: row["clips"][1].update(timestampSeconds=13),
                       lambda row: row["clips"][1].update(notes=""),
                       lambda row: row["clips"][1].update(audioSHA256="f" * 64),
                       lambda row: row["clips"].__setitem__(1, row["clips"][0])):
            altered = deepcopy(response)
            change(altered)
            with self.assertRaises(ValueError):
                verify_voice_return(packet, altered)

    def test_preserved_labels_require_the_same_hash_and_voice(self):
        prior = [{"label": letter, "audioSHA256": letter, "voice": letter} for letter in "ABCD"]
        self.assertEqual(preserve_blind_order(list(reversed(prior)), prior), prior)
        altered = deepcopy(prior)
        altered[2]["voice"] = "different"
        with self.assertRaisesRegex(ValueError, "same voice"):
            preserve_blind_order(prior, altered)

    def test_a_draft_revision_can_keep_blind_order_but_requires_the_exact_prior_inventory(self):
        from production_preflight import EDITIONS

        old = {"chineseBook": {"sha256": "source"},
               "editions": {locale: {"editionSHA256": "old-" + locale} for locale in EDITIONS}}
        new = deepcopy(old)
        new["editions"]["pt-PT"]["editionSHA256"] = "new-pt-PT"
        prior = {"chineseBookSHA256": "source", "editions": deepcopy(old["editions"]),
                 "shortAudit": "short", "pilotAudit": "long"}
        with self.assertRaisesRegex(ValueError, "different source revision"):
            verify_prior_blind_source(prior, new, "short", "long")
        verify_prior_blind_source(prior, new, "short", "long", prior_inventory=old)
        for changed_key, changed_value in (("shortAudit", "other"), ("chineseBookSHA256", "other")):
            with self.assertRaisesRegex(ValueError, "different source revision"):
                verify_prior_blind_source({**prior, changed_key: changed_value}, new, "short", "long",
                                          prior_inventory=old)
        with self.assertRaisesRegex(ValueError, "different source revision"):
            verify_prior_blind_source(prior, new, "short", "long", prior_inventory=new)

    def test_intake_rechecks_the_listened_copy(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "audio").mkdir()
            path = root / "audio/pt-PT-short-01.wav"
            path.write_bytes(b"fixture")
            edition = {"short": [{"path": "audio/pt-PT-short-01.wav", "audioSHA256": sha256(b"fixture").hexdigest()}],
                       "pilots": []}
            verify_listening_copies(root, "pt-PT", edition)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "no longer matches"):
                verify_listening_copies(root, "pt-PT", edition)

    def test_reuse_exact_blind_findings_across_nonspoken_edits_only(self):
        locale = "pt-PT"
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            old_audio, new_audio = root / "old", root / "new"
            short, pilots = [], []
            for name in ("old", "new"):
                (root / name / "audio").mkdir(parents=True)
            for index, name in enumerate([*"ABCD", "pilot"], 1):
                data = name.encode()
                kind = "pilot" if name == "pilot" else "short"
                path = f"audio/{locale}-{kind}-{index:02d}.wav"
                for folder in (old_audio, new_audio):
                    (folder / path).write_bytes(data)
                row = {"path": path, "audioSHA256": sha256(data).hexdigest(), "duration": 4, "voice": "sample"}
                if kind == "short":
                    short.append({**row, "label": name, "metadataSHA256": "0" * 64})
                else:
                    pilots.append({**row, "chapter": 1, "mode": "original", "scriptSHA256": "1" * 64,
                                   "lines": ["As coisas."], "timedSHA256": "2" * 64, "exactCueCoverage": False})

            book = {"sha256": "d" * 64}
            scripts = [{"chapter": 1, "mode": "original", "scriptSHA256": "1" * 64, "textSHA256": "3" * 64,
                        "lines": ["As coisas."]}]
            old_edition = {"editionSHA256": "a" * 64, "speechLayoutSHA256": "4" * 64, "items": scripts}
            new_edition = {**deepcopy(old_edition), "editionSHA256": "b" * 64}
            old = {"chineseBook": book, "editions": {locale: old_edition}}
            new = {"chineseBook": deepcopy(book), "editions": {locale: new_edition}}
            old_key = {"chineseBookSHA256": book["sha256"], "shortAudit": {"sha256": "5" * 64},
                       "pilotAudit": {"sha256": "6" * 64}, "editions": {
                           locale: {"editionSHA256": old_edition["editionSHA256"], "short": short, "pilots": pilots}}}
            new_key = deepcopy(old_key)
            new_key["editions"][locale]["editionSHA256"] = new_edition["editionSHA256"]
            packet = voice_packet(locale, old_key["editions"][locale], book["sha256"])
            response = {**packet, "kind": "voice-review-response", "familiarity": "comprehension-only",
                        "preferredTake": "A", "clips": [
                            {**row, "accent": "uncertain", "delivery": "fits", "timestampSeconds": None, "notes": ""}
                            for row in packet["clips"]]}
            response["clips"][-1].update(delivery="revise", timestampSeconds=2, notes="Recheck the last word.")
            original = deepcopy(response)

            def reconcile(new_source=new, new_source_key=new_key, result=response):
                return voice_review_response.reconcile_voice_findings(
                    locale, old, old_key, old_audio, new_source, new_source_key, new_audio, result)

            carried = reconcile()
            self.assertEqual(carried["previousPacketSHA256"], packet["packetSHA256"])
            self.assertEqual(carried["editionSHA256"], new_edition["editionSHA256"])
            self.assertNotEqual(carried["currentPacketSHA256"], carried["previousPacketSHA256"])
            self.assertEqual(carried["preferredTake"], "A")
            self.assertEqual(carried["followUp"][-1]["notes"], "Recheck the last word.")
            self.assertFalse(carried["narratorApproved"])
            self.assertFalse(carried["productionApproval"])
            self.assertEqual(response, original)

            for field, changed in (("speechLayoutSHA256", "7" * 64), ("items", [{**scripts[0], "textSHA256": "8" * 64}])):
                altered = deepcopy(new)
                altered["editions"][locale][field] = changed
                with self.subTest(field=field), self.assertRaises(ValueError):
                    reconcile(new_source=altered)
            for kind, field, changed in (("short", "voice", "other"), ("short", "audioSHA256", "9" * 64),
                                         ("pilots", "lines", ["Other context."]),
                                         ("pilots", "timedSHA256", "a" * 64)):
                altered_key = deepcopy(new_key)
                altered_key["editions"][locale][kind][0][field] = changed
                with self.subTest(field=field), self.assertRaises(ValueError):
                    reconcile(new_source_key=altered_key)
            for altered in ({**response, "editionSHA256": new_edition["editionSHA256"]},
                            {**response, "familiarity": "not-a-reviewer-scope"}):
                with self.assertRaises(ValueError):
                    reconcile(result=altered)
            (old_audio / short[0]["path"]).write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "no longer matches"):
                reconcile()

    @unittest.skipUnless(shutil.which("node"), "Node is needed to parse browser script")
    def test_export_javascript_parses_after_python_interpolation(self):
        subprocess.run(["node", "--check", "-"], input=FORM_SCRIPT, text=True, check=True,
                       capture_output=True)
