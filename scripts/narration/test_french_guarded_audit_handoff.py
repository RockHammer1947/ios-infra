"""Synthetic handoff only; these fixtures never talk to a worker or a model."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

from french_guarded_audit_handoff import (ASR_PROVIDER, IDS, LOCALE, TTS_PROVIDER, stage,
                                         validate_guarded_audio)
from guarded_tts_runner import validate_chunk_audio
from production_capacity import MODEL


class GuardedHandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.out = self.root/'handoff'
        self.tts = {'id': TTS_PROVIDER, 'resources': {'device': 'gpu', 'min_available_gib': 24}}
        self.asr = {'id': ASR_PROVIDER, 'resources': {'device': 'gpu', 'min_available_gib': 24}}
        self.rows = {}
        self.edition = {'editionSHA256': 'a'*64, 'items': []}
        self.batch = {'schema_version': 1, 'jobs': []}
        for chapter, job in IDS.items():
            text = 'Un texte.\nOn continue.'
            attempt = 'a'*32
            scratch = self.root/'queue-runs'/job/attempt/'artifacts'
            scratch.mkdir(parents=True)
            audio = scratch/'audio.wav'
            with wave.open(str(audio), 'wb') as wav:
                wav.setparams((1, 2, 24_000, 0, 'NONE', 'not compressed'))
                wav.writeframes(b'\x01\x00'*24000+b'\0'*10560+b'\x01\x00'*24000)
            metadata = audio.with_suffix('.narration.json')
            metadata.write_text(json.dumps({'schemaVersion': 1, 'sampleRate': 24000, 'duration': 2.22,
                'locale': LOCALE, 'voice': 'Aiden', 'model': MODEL, 'chunkingTargetWords': 45,
                'contentAcceptanceEstablished': False, 'textSHA256': sha256(text.encode()).hexdigest(),
                'status': 'generated-awaiting-content-and-listening-review', 'segments': [
                    {'index': i, 'text': line, 'start': start, 'end': start+1,
                     'rateDiagnostic': validate_chunk_audio(line, 24000, 24000)}
                    for i, (line, start) in enumerate(zip(text.splitlines(), (0, 1.22)))]}))
            item = {'locale': LOCALE, 'chapter': chapter, 'mode': 'interpretation', 'lines': text.splitlines(),
                    'sourceSHA256': 'b'*64, 'scriptSHA256': 'c'*64,
                    'manuscript': {'path': str(self.root/f'ms-{chapter}'), 'sha256': 'b'*64},
                    'script': {'path': str(self.root/f'sc-{chapter}'), 'sha256': 'd'*64}}
            self.edition['items'].append(item)
            pins = {role: item[name] for role, name in [('app_script', 'script'), ('manuscript', 'manuscript')]}
            payload = {'locale': LOCALE, 'chapter': chapter, 'mode': 'interpretation', 'voice': 'Aiden', 'seed': 42,
                       'text': text, 'purpose': 'editorial-pilot-not-for-publication',
                       'sourceSHA256': 'b'*64, 'scriptSHA256': 'c'*64}
            request = {'provider': TTS_PROVIDER, 'profile': 'default', 'payload': payload,
                       'assets': {role: inp['path'] for role, inp in pins.items()}}
            self.batch['jobs'].append({'request': request})
            full = {**request, 'input_assets': pins, 'manifest': self.tts}
            (scratch.parent/'request.json').write_text(json.dumps({'job_id': job, 'attempt_id': attempt, 'spec': full}))
            self.rows[job] = {'id': job, 'attempt_id': attempt, 'spec': json.dumps(full), 'output': str(audio),
                              'output_sha': sha256(audio.read_bytes()).hexdigest(), 'elapsed': 1.0}

    def run_stage(self):
        return stage(self.root, self.edition, self.batch, self.rows, self.tts, self.asr, self.out)

    def test_exact_pair_is_staged_without_sending_expected_text_to_asr(self):
        summary = self.run_stage()
        self.assertFalse(summary['queueSubmitted'])
        self.assertFalse(summary['readyForApp'])
        self.assertEqual([r['chapter'] for r in summary['tracks']], [8, 38])
        req = json.loads((self.out/'asr-request-unsubmitted.json').read_bytes())
        self.assertEqual(req['provider'], ASR_PROVIDER)
        self.assertEqual(len(req['payload']['samples']), 2)
        self.assertNotIn('Un texte.', json.dumps(req))
        with self.assertRaises(FileExistsError):
            self.run_stage()

    def test_missing_or_changed_outputs_do_not_create_handoff(self):
        job = IDS[8]
        row = self.rows.pop(job)
        with self.assertRaisesRegex(ValueError, 'must have completed'):
            self.run_stage()
        self.rows[job] = {**row, 'output_sha': '0'*64}
        with self.assertRaisesRegex(ValueError, 'artifact hash changed'):
            self.run_stage()
        self.assertFalse(self.out.exists())

    def test_non_silent_guard_gap_is_rejected_even_with_an_updated_hash(self):
        path = Path(self.rows[IDS[8]]['output'])
        with wave.open(str(path), 'rb') as src:
            params = src.getparams()
            data = bytearray(src.readframes(src.getnframes()))
        data[48_001] = 1
        with wave.open(str(path), 'wb') as out:
            out.setparams(params)
            out.writeframes(data)
        with self.assertRaisesRegex(ValueError, 'non-silent'):
            validate_guarded_audio(path, path.with_suffix('.narration.json'), self.root, 'Un texte.\nOn continue.')
