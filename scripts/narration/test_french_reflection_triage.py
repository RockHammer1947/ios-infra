from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

from french_reflection_triage import classify, compare_second_engine, load_bound, packet


class FrenchReflectionTriageTests(unittest.TestCase):
    def test_only_exact_pairs_downgrade_an_observed_difference(self):
        self.assertEqual(classify('voie', 'voix'), 'spelling-or-number')
        self.assertEqual(classify('toutes choses', 'toute chose'), 'context-dependent')
        self.assertEqual(classify('laozi', 'laosie'), 'romanized-term')
        self.assertEqual(classify('laozi', ''), 'priority-listen')
        self.assertEqual(classify('voie', 'voit'), 'priority-listen')

    def test_exact_pcm_is_exported_without_approving_a_misread(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            pcm = b'\x01\x02' * 2400
            source = root/'input.wav'
            with wave.open(str(source), 'wb') as stream:
                stream.setparams((1, 2, 24000, 0, 'NONE', 'not compressed'))
                stream.writeframes(pcm)
            reference = {'locale': 'fr-FR', 'chapter': 1, 'mode': 'interpretation', 'role': 'unresolved',
                         'sourceFrames': [100, 2300], 'sourceSHA256': sha256(source.read_bytes()).hexdigest(),
                         'pcmSHA256': sha256(pcm[200:4600]).hexdigest(),
                         'expected': 'Il ne faut pas nommer.', 'whisper': 'Il ne faut pas nomère.'}
            request = {'assets': {'r': str(source)}, 'payload': {'language': 'French', 'clips': [
                {'id': 'clip-01', 'asset': 'r', 'firstFrame': 100, 'endFrame': 2300}]}}
            req, ref, out = (root/name for name in ('request.json', 'review.json', 'out'))
            req.write_text(json.dumps(request))
            ref.write_text(json.dumps({'clip-01': reference}))
            report = packet(*load_bound(req, ref, root), out)
            self.assertEqual(report['priorityOrder'], ['clip-01'])
            self.assertEqual(report['counts'], {'priority-listen': 1})
            self.assertIsNone(report['confirmedMisreadCount'])
            self.assertFalse(report['productionApproval'])
            with wave.open(str(out/'clip-01.wav'), 'rb') as clip:
                self.assertEqual(clip.readframes(2200), pcm[200:4600])
            reference['pcmSHA256'] = '0'*64
            ref.write_text(json.dumps({'clip-01': reference}))
            with self.assertRaisesRegex(ValueError, 'PCM differs'):
                load_bound(req, ref, root)

    def test_agreeing_engines_are_a_listen_flag_and_bad_controls_stop_comparison(self):
        pin = {'sourceFrames': [0, 10], 'sourceSHA256': 'a', 'pcmSHA256': 'b'}
        refs = {key: {**pin, 'role': role, 'expected': expected, 'whisper': first}
                for key, role, expected, first in (
                    ('c1', 'control', 'Le ciel est bleu.', 'Le ciel est bleu.'),
                    ('c2', 'control', 'La nuit est noire.', 'La nuit est noire.'),
                    ('agree', 'unresolved', 'Il est épuisé.', 'Il est effusé.'),
                    ('disagree', 'unresolved', 'Il est épuisé.', 'Il est effusé.'))}
        transcript = {'schemaVersion': 1, 'language': 'French', 'offline': True,
                      'expectedTextProvidedToASR': False, 'wordTimestamps': False,
                      'model': '/local/Qwen3-ASR-0.6B-4bit', 'clips': [
                          {**pin, 'id': key, 'duration': 0.1,
                           'text': row['whisper'] if key == 'agree' else row['expected']}
                          for key, row in refs.items()]}
        pcm = dict.fromkeys(refs, (100, b'\x00'*20))
        report = compare_second_engine(refs, pcm, transcript)
        self.assertEqual(report['comparisons']['agree']['outcome'], 'both-engines-flag-same-change-listen')
        self.assertEqual(report['comparisons']['disagree']['outcome'], 'second-engine-supports-wording')
        self.assertIsNone(report['confirmedMisreadCount'])
        transcript['clips'][0]['text'] = 'Un chat.'
        report = compare_second_engine(refs, pcm, transcript)
        self.assertEqual(report['comparisons']['agree']['outcome'], 'controls-failed')
        transcript['clips'][0]['duration'] = 0.11
        with self.assertRaisesRegex(ValueError, 'duration'):
            compare_second_engine(refs, pcm, transcript)
