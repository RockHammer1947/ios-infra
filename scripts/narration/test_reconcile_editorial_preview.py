import unittest
from hashlib import sha256

from reconcile_editorial_preview import compare_reading, spoken_work_scope


class EditorialPreviewTests(unittest.TestCase):
    def script(self, text):
        return {'locale': 'fr-FR', 'chapter': 1, 'mode': 'original', 'lines': [text], 'segments': [text],
                'scriptSHA256': sha256(text.encode()).hexdigest()}

    def test_same_spoken_text_keeps_private_preview(self):
        current = self.script('Même texte.')
        status = compare_reading(current, current, current['lines'], current['lines'], current['scriptSHA256'])
        self.assertEqual(status['privateQA'], 'preview-spoken-text-unchanged')
        self.assertNotIn('localWorkScope', status)

    def test_new_spoken_text_invalidates_old_preview(self):
        current, draft = self.script('Ancien texte.'), self.script('Nouveau texte.')
        status = compare_reading(current, draft, current['lines'], draft['lines'], current['scriptSHA256'])
        self.assertTrue(status['spokenTextChanged'])
        self.assertEqual(status['privateQA'], 'old-preview-would-not-match')
        self.assertEqual(status['localWorkScope']['swiftSegmentChanges'][0]['newSegments'], ['Nouveau texte.'])

    def test_shifted_chunk_cannot_be_counted_as_same_index(self):
        def text(*lines):
            return {'lines': list(lines), 'segments': list(lines)}
        scope = spoken_work_scope(text('A.', 'B.', 'C.'), text('A.', 'X.', 'B.', 'C.'))
        qwen = scope['guardedQwenChunkForecast']
        self.assertEqual(qwen['sameIndexTextMatches'], [0])
        self.assertEqual(qwen['differentOrNewChunkIndices'], [1, 2, 3])
        self.assertEqual(qwen['sameTextOnlyAtOtherIndices'], {'2': [1], '3': [2]})
        self.assertFalse(qwen['reuseApproved'])
        self.assertTrue(qwen['needsFullReadingAlignmentReview'])

    def test_render_limit_does_not_block_editorial_readback(self):
        old = self.script('Ancien texte.')
        new = self.script('mot ' * 91 + 'long.')
        scope = compare_reading(old, new, old['lines'], new['lines'], None)['localWorkScope']
        self.assertFalse(scope['guardedQwenChunkForecast']['available'])
        self.assertTrue(scope['legacyQwenChunkForecast']['available'])

    def test_rejects_stale_preview_and_relabelled_export(self):
        current, draft = self.script('Ancien texte.'), self.script('Nouveau texte.')
        with self.assertRaisesRegex(ValueError, 'already stale'):
            compare_reading(current, draft, current['lines'], draft['lines'], draft['scriptSHA256'])
        with self.assertRaisesRegex(ValueError, 'not independently reproducible'):
            compare_reading(current, {**draft, 'scriptSHA256': current['scriptSHA256']},
                            current['lines'], draft['lines'], current['scriptSHA256'])
