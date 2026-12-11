import unittest

from guarded_tts_runner import bounded_chunks, validate_chunk_audio


class GuardedTTSRunnerTests(unittest.TestCase):
    def test_shorter_chunks_preserve_complete_canonical_text(self):
        text = ' '.join(['One two three four five six seven eight nine ten.'] * 9)
        chunks = bounded_chunks(text)
        self.assertEqual(' '.join(chunks), text)
        self.assertEqual([len(chunk.split()) for chunk in chunks], [40, 40, 10])

    def test_detects_observed_early_eos_without_calling_it_an_asr_verdict(self):
        text = ' '.join(['word'] * 88)
        with self.assertRaisesRegex(ValueError, 'truncation'):
            validate_chunk_audio(text, 249600, 24000)
        result = validate_chunk_audio(text, 880000, 24000)
        self.assertLess(result['expectedWordsPerMinute'], 270)
        self.assertFalse(result['contentAcceptanceEstablished'])

    def test_short_headings_do_not_trigger_a_long_passage_rate_guard(self):
        result = validate_chunk_audio('Le texte dit', 9600, 24000)
        self.assertFalse(result['longPassageRateGuardApplied'])
        for frames, rate in ((0, 24000), (24000, 0)):
            with self.assertRaises(ValueError):
                validate_chunk_audio('Some words.', frames, rate)


if __name__ == '__main__':
    unittest.main()
