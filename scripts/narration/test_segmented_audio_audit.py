import copy
import tempfile
import unittest
import wave
from pathlib import Path

from segmented_audio_audit import chunk_ranges, merge_results, shift_result, asr_options, load_source, finite_number


class SegmentedAudioAuditTests(unittest.TestCase):
    def setUp(self):
        self.metadata = {'schemaVersion': 1, 'locale': 'fr-FR', 'voice': 'Aiden',
                         'sampleRate': 8000, 'duration': 2.22,
                         'segments': [{'index': 0, 'text': 'First sentence.', 'start': 0, 'end': 1},
                                      {'index': 1, 'text': 'Second sentence.', 'start': 1.22, 'end': 2.22}]}
        self.actual = {'text': 'Wrong sentence.', 'segments': [
            {'id': 0, 'start': .1, 'end': .9, 'text': 'Wrong sentence.',
             'words': [{'word': 'Wrong', 'start': .1, 'end': .4},
                       {'word': 'sentence.', 'start': .5, 'end': .9}]}]}

    def test_ranges_use_exact_source_frames_and_keep_inter_chunk_silence(self):
        ranges = chunk_ranges(self.metadata, 17760, 8000)
        self.assertEqual([(r['startFrame'], r['endFrame']) for r in ranges], [(0, 8000), (9760, 17760)])
        self.assertEqual([r['text'] for r in ranges], ['First sentence.', 'Second sentence.'])

    def test_ranges_reject_overlap_large_uncovered_gaps_and_stale_duration(self):
        variants = []
        for field, value in (('start', .9), ('start', 2.1), ('end', 2.4),
                             ('end', float('nan')), ('index', 0)):
            m = copy.deepcopy(self.metadata)
            m['segments'][1][field] = value
            variants.append(m)
        variants.append({**self.metadata, 'duration': 3})
        for metadata in variants:
            with self.subTest(metadata=metadata), self.assertRaises(ValueError):
                chunk_ranges(metadata, 17760, 8000)

    def test_shift_is_offset_only_and_preserves_independent_recognized_words(self):
        before = copy.deepcopy(self.actual)
        result = shift_result(self.actual, 1.22, 1, 1)
        self.assertEqual(self.actual, before)
        self.assertEqual(result['text'], 'Wrong sentence.')
        self.assertAlmostEqual(result['segments'][0]['start'], 1.32)
        self.assertAlmostEqual(result['segments'][0]['words'][1]['end'], 2.12)
        self.assertEqual(result['segments'][0]['narrationChunk'], 1)

    def test_shift_rejects_invalid_or_out_of_chunk_word_times(self):
        for field, value in (('start', -.1), ('end', 2), ('start', float('inf'))):
            actual = copy.deepcopy(self.actual)
            actual['segments'][0]['words'][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                shift_result(actual, 1.22, 1, 1)

    def test_recognizer_real_number_subtypes_are_not_mistaken_for_invalid_times(self):
        class RecognizerTimestamp(float):
            pass
        actual = copy.deepcopy(self.actual)
        for segment in actual['segments']:
            for item in [segment] + segment['words']:
                item['start'] = RecognizerTimestamp(item['start'])
                item['end'] = RecognizerTimestamp(item['end'])
        shifted = shift_result(actual, 1.22, 1, 1)
        self.assertAlmostEqual(shifted['segments'][0]['words'][0]['start'], 1.32)
        self.assertFalse(finite_number(True))

    def test_merge_preserves_mismatches_and_never_fills_gaps_from_expected_text(self):
        ranges = chunk_ranges(self.metadata, 17760, 8000)
        second = {'text': '', 'segments': []}
        result = merge_results(ranges, [self.actual, second])
        self.assertEqual(result['text'], 'Wrong sentence.')
        self.assertNotIn('Second sentence', result['text'])
        self.assertFalse(result['expectedTextProvidedToASR'])
        self.assertFalse(result['contentAcceptanceEstablished'])
        self.assertEqual(result['chunks'][1]['transcript'], '')

    def test_merge_rejects_missing_chunk_results(self):
        with self.assertRaises(ValueError):
            merge_results(chunk_ranges(self.metadata, 17760, 8000), [self.actual])

    def test_asr_options_have_no_expected_text_hint(self):
        options = asr_options('/pinned/offline/model', 'pt-PT')
        self.assertEqual(options['language'], 'pt')
        self.assertFalse(options['condition_on_previous_text'])
        for key in ('initial_prompt', 'prefix', 'prompt', 'expected', 'text'):
            self.assertNotIn(key, options)
        with self.assertRaises(ValueError):
            asr_options('/pinned/offline/model', 'unsupported')

    def test_input_audio_and_metadata_must_stay_on_nas(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            mount = Path(temp).resolve()
            audio = mount / 'sample.wav'
            with wave.open(str(audio), 'wb') as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(8000)
                output.writeframes(b'\0\0' * 17760)
            metadata = audio.with_suffix('.narration.json')
            metadata.write_text(json.dumps(self.metadata))
            loaded, ranges, params = load_source(audio, metadata, mount)
            self.assertEqual(loaded, self.metadata)
            self.assertEqual(len(ranges), 2)
            self.assertEqual(params.framerate, 8000)
            with self.assertRaises(ValueError):
                load_source(audio, metadata, mount / 'other')


if __name__ == '__main__':
    unittest.main()
