from copy import deepcopy
import unittest

import editorial_review_handoff
from editorial_review_handoff import chapter_html, merge_findings, verify_return


def manifest():
    return {
        "locale": "de-DE",
        "editionSHA256": "a" * 64,
        "chineseBookSHA256": "b" * 64,
        "chapters": [{"chapter": n, "manuscriptSHA256": "c" * 64} for n in range(1, 82)],
    }


def response(packet):
    return {"schemaVersion": 1, "kind": "editorial-review-response",
            "locale": packet["locale"], "editionSHA256": packet["editionSHA256"],
            "chineseBookSHA256": packet["chineseBookSHA256"],
            "chapters": [{**chapter, "meaning": "consistent", "prose": "natural", "notes": ""}
                         for chapter in packet["chapters"]]}


class EditorialReviewHandoffTests(unittest.TestCase):
    def test_complete_response_does_not_approve_production(self):
        packet = manifest()
        result = verify_return(packet, response(packet))
        self.assertEqual(result["fullyReviewedChapters"], 81)
        self.assertEqual(result["chaptersRequiringFollowUp"], [])
        self.assertIs(result["productionApproval"], False)

    def test_stale_and_partial_are_distinct(self):
        packet = manifest()
        original = response(packet)
        for name, mutate in [
            ("edition", lambda d: d.update(editionSHA256="d" * 64)),
            ("Chinese book", lambda d: d.update(chineseBookSHA256="d" * 64)),
            ("chapter", lambda d: d["chapters"][0].update(manuscriptSHA256="d" * 64)),
            ("duplicate", lambda d: d["chapters"].append(deepcopy(d["chapters"][0]))),
            ("missing", lambda d: d["chapters"].pop()),
            ("wrong locale", lambda d: d.update(locale="pt-PT")),
            ("issue without context", lambda d: d["chapters"][0].update(meaning="revise")),
        ]:
            altered = deepcopy(original)
            mutate(altered)
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify_return(packet, altered)
        original["chapters"][1].update(meaning="unreviewed")
        original["chapters"][2].update(prose="uncertain", notes="Check modern usage.")
        result = verify_return(packet, original)
        self.assertEqual(result["fullyReviewedChapters"], 80)
        self.assertEqual(result["chaptersRequiringFollowUp"], [2, 3])

    def test_bilingual_page_preserves_sections_and_escapes_markup(self):
        def text(title, original):
            return {"title": title, "original": [original], "vernacular": ["Meaning"],
                    "interpretation": [{"heading": "Reflection", "quote": "<literal quote>",
                                        "paragraphs": ["One", "Two"]}],
                    "notes": [{"ref": "word", "text": "Note"}]}
        page = chapter_html(38, text("中文", "原文"), text("Deutsch", "<script>x</script>"), "de-DE")
        for part in ("中文", "原文", "Deutsch", "&lt;script&gt;x&lt;/script&gt;", "Two", "Note", 'lang="de-DE"',
                     'id="chapter-38"', "<blockquote>&lt;literal quote&gt;</blockquote>"):
            self.assertIn(part, page)
        self.assertNotIn("<script>", page)

    def test_separate_readers_can_cover_each_axis_without_manufacturing_approval(self):
        packet = manifest()
        meaning, prose = response(packet), response(packet)
        for a, b in zip(meaning["chapters"], prose["chapters"], strict=True):
            a["prose"], b["meaning"] = "unreviewed", "unreviewed"
        report = merge_findings(packet, [meaning, prose])
        self.assertEqual(report["fullyReviewedChapters"], 81)
        self.assertEqual(report["chaptersRequiringFollowUp"], [])
        self.assertFalse(report["productionApproval"])
        prose["chapters"][37].update(prose="uncertain", notes="Check article usage.")
        second_prose = response(packet)
        report = merge_findings(packet, [meaning, prose, second_prose])
        self.assertEqual(report["chaptersRequiringFollowUp"], [38])
        self.assertEqual(report["findings"][0]["prose"], ["natural", "uncertain"])
        self.assertEqual(report["findings"][0]["notes"], ["Check article usage."])

    def test_resume_reopens_changed_chapters_and_keeps_exact_other_findings(self):
        prior, current = manifest(), manifest()
        current.update(editionSHA256="d" * 64)
        current["chapters"][0]["manuscriptSHA256"] = "e" * 64
        current["chapters"][37]["manuscriptSHA256"] = "f" * 64
        old = response(prior)
        old["chapters"][0].update(prose="revise", notes="Revisit the last sentence in the new text.")
        old["chapters"][2].update(meaning="uncertain", notes="Unchanged; still needs a source check.")
        original = deepcopy(old)

        resumed, receipt = editorial_review_handoff.carry_unchanged_findings(prior, current, old)
        self.assertEqual(verify_return(current, resumed)["chaptersRequiringFollowUp"], [1, 3, 38])
        self.assertEqual(resumed["chapters"][0], {**current["chapters"][0], "meaning": "unreviewed",
                                                 "prose": "unreviewed", "notes": ""})
        self.assertEqual(resumed["chapters"][2], original["chapters"][2])
        self.assertEqual(old, original)
        self.assertEqual(receipt["reopenedChapters"], [1, 38])
        self.assertEqual(receipt["retainedChapters"], 79)
        self.assertFalse(receipt["productionApproval"])

        with self.assertRaisesRegex(ValueError, "locale or Chinese source"):
            editorial_review_handoff.carry_unchanged_findings(prior, {**current, "chineseBookSHA256": "9" * 64}, old)
        broken = deepcopy(old)
        broken["chapters"][0]["manuscriptSHA256"] = current["chapters"][0]["manuscriptSHA256"]
        with self.assertRaisesRegex(ValueError, "stale manuscript"):
            editorial_review_handoff.carry_unchanged_findings(prior, current, broken)
