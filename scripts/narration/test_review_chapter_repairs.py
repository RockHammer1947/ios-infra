import unittest

from review_chapter_repairs import choose_repairs


class ReviewChapterRepairsTests(unittest.TestCase):
    def row(self, index, digest="a", *, timed=True, blind=True, clipping=0):
        return {"chunkIndex": index, "audioSHA256": digest, "timedExact": timed,
                "blindExact": blind, "clippedFraction": clipping}

    def test_both_asrs_and_signal_checks_are_required(self):
        rows = [self.row(1, timed=False), self.row(2, blind=False),
                self.row(3, clipping=.002), self.row(4)]
        self.assertEqual(choose_repairs(rows, {1, 2, 3, 4}), [rows[3]])

    def test_does_not_report_a_partial_batch_as_complete(self):
        with self.assertRaisesRegex(ValueError, "exact intended chunk set"):
            choose_repairs([self.row(1)], {1, 2})

    def test_competing_valid_candidates_have_a_stable_selection(self):
        first, second = self.row(1, "a"), self.row(1, "b")
        self.assertEqual(choose_repairs([second, first], {1}), [first])
