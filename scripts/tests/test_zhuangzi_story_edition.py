"""Editing checks for the bilingual story selection (no network or Xcode required)."""
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "Modules/ZhuangziExperience/Resources"
DOCS = ROOT / "docs/content"


class ZhuangziStoryEditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stories = json.loads((CONTENT / "zhuangzi-stories.json").read_text())
        master = json.loads((CONTENT / "zhuangzi-chinese-master.zh-Hans.json").read_text())
        cls.chapters = {c["id"]: c["originalText"] for c in master["chapters"]}

    def test_every_read_unit_has_distinct_source_evidence_and_an_editorial_note(self):
        self.assertEqual({s["chapterID"] for s in self.stories}, set(self.chapters))
        notes = (DOCS / "zhuangzi-story-source-notes.md").read_text()
        review = dict(re.findall(r"^\| (\d+\.\d+) [^|]+ \| ([^|]+) \| [^|]+ \| [^|]+ \|$", notes, re.M))
        ids = set()
        for s in self.stories:
            key = f'{int(s["chapterID"].split(".")[-1])}.{s["passageID"]}'
            self.assertNotIn(key, ids)
            ids.add(key)
            with self.subTest(key=key):
                original = self.chapters[s["chapterID"]]
                self.assertNotEqual(s["sourceAnchor"], s["wisdomAnchor"])
                for anchor in [s["sourceAnchor"], s["wisdomAnchor"]]:
                    self.assertEqual(original.count(anchor), 1, anchor)
                self.assertEqual(review.get(key), s["wisdomAnchor"])
                for locale in ("zh", "en"):
                    entry = s[locale]
                    self.assertGreaterEqual(len(entry["paragraphs"]), 2)
                    self.assertTrue(entry["wisdom"])
                    self.assertFalse(any("*" in p or "http" in p for p in entry["wisdom"]))
        self.assertEqual(ids, review.keys())
        self.assertEqual(len(ids), 79)

    def test_approved_opening_chapter_is_the_one_the_reader_and_narrator_receive(self):
        text = (DOCS / "zhuangzi-xiaoyaoyou-story-editorial-sample.md").read_text().split("## 编辑核据")[0]
        sections = re.split(r"^## [一二三]、", text, flags=re.M)[1:]
        opening = [s for s in self.stories if s["chapterID"].endswith(".01")]
        self.assertEqual([s["passageID"] for s in opening], [2, 3, 1])
        self.assertEqual(len(sections), len(opening))
        for story, section in zip(opening, sections):
            zh, en = section.split("\n### ")
            for loc, block, heading in [("zh", zh, "**蕴含的智慧**"), ("en", en, "**The wisdom in the story**")]:
                scene, insight = block.strip().split(heading)
                title, *paras = scene.strip().split("\n\n")
                self.assertEqual(story[loc], {
                    "title": title, "paragraphs": paras, "wisdom": insight.strip().split("\n\n")
                })

    def test_each_chapter_offers_multiple_bilingual_read_units(self):
        """Do not regress to one generic lesson per chapter or fabricate a tale
        where the source is an analogy, scene or character portrait.
        """
        for chapter_id in self.chapters:
            entries = [s for s in self.stories if s["chapterID"] == chapter_id]
            with self.subTest(chapter=chapter_id):
                self.assertGreaterEqual(len(entries), 2)
                for locale in ("zh", "en"):
                    titles = [s[locale]["title"].strip() for s in entries]
                    self.assertTrue(all(titles))
                    self.assertEqual(len(set(titles)), len(titles))
                for story in entries:
                    self.assertIn(story["kind"], {"tale", "scene", "image", "portrait"})
                    for locale in ("zh", "en"):
                        edition = story[locale]
                        for paragraph in edition["paragraphs"] + edition["wisdom"]:
                            self.assertTrue(paragraph.strip())
                            self.assertNotRegex(paragraph, r"(?i)\b(?:TODO|TBD|placeholder)\b|待补充|待生成")

    def test_full_chinese_review_matches_every_runtime_story(self):
        review = (DOCS / "zhuangzi-stories-zh-review.md").read_text()
        self.assertEqual(len(re.findall(r"^## \d{2} ", review, re.M)), 33)
        self.assertEqual(len(re.findall(r"^### \d+\.\d+ ", review, re.M)), len(self.stories))
        for story in self.stories:
            number = int(story["chapterID"].split(".")[-1])
            heading = f'### {number}.{story["passageID"]} {story["zh"]["title"]}'
            with self.subTest(story=heading):
                section = review.split(heading + "\n", 1)[1]
                section = re.split(r"^#{2,3} ", section, maxsplit=1, flags=re.M)[0]
                expected = [f'原文定位：{story["sourceAnchor"]}',
                            f'智慧依据：{story["wisdomAnchor"]}',
                            *story["zh"]["paragraphs"], "#### 蕴含的智慧",
                            *story["zh"]["wisdom"]]
                self.assertEqual(section.strip(), "\n\n".join(expected))


if __name__ == "__main__":
    unittest.main()
