import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
import wave

from moss_tts_runner import generation_options, validated_payload, validate_runtime


class MossNarrationSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.mount = Path(self.temporary.name)
        self.root = self.mount / 'production'
        self.root.mkdir()
        self.model = self.mount / 'restored/model'
        self.codec = self.mount / 'restored/codec'
        self.model.mkdir(parents=True)
        self.codec.mkdir()
        (self.model / 'audio_tokenizer').symlink_to(self.codec, target_is_directory=True)
        files = []
        for directory in (self.model, self.codec):
            for name in ('config.json', 'deployment-manifest.json'):
                path = directory / name
                path.write_text('{}')
                info = path.stat()
                files.append({'path': str(path), 'bytes': info.st_size,
                              'mtime_ns': info.st_mtime_ns,
                              'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
        self.record = self.root / 'restored-links.json'
        self.record.write_text(json.dumps({
            'restored': True, 'method': 'NAS-backed-original-path-symlinks',
            'items': [{'item': 'tts-moss8b-1', 'originalPath': str(self.model), 'archivePath': str(self.model)},
                      {'item': 'tts-moss8b-2', 'originalPath': str(self.codec), 'archivePath': str(self.codec)}],
            'files': files,
        }))
        self.reference = self.root / 'reference.wav'
        with wave.open(str(self.reference), 'wb') as audio:
            audio.setparams((1, 2, 24000, 0, 'NONE', 'not compressed'))
            audio.writeframes(b'\x10\x27' * 6000)
        self.config = {'storage_mount': str(self.mount), 'production_root': str(self.root),
                       'model_path': str(self.model), 'tokenizer_path': str(self.codec),
                       'restore_record': str(self.record)}
        self.output = self.root / 'renders/audio.wav'

    def validate(self, **kwargs):
        values = {'config': self.config, 'output': self.output, 'reference': self.reference,
                  'session_target': 'h3', 'mounted': lambda path: True}
        values.update(kwargs)
        return validate_runtime(**values)

    def test_valid_payload_for_each_planned_locale(self):
        for locale in ('de-DE', 'fr-FR', 'es-ES', 'it-IT', 'pt-PT', 'pt-BR'):
            with self.subTest(locale=locale):
                actual, chunks, seed = validated_payload({'locale': locale, 'text': 'A short sentence.', 'seed': 42})
                self.assertEqual((actual, chunks, seed), (locale, ['A short sentence.'], 42))

    def test_invalid_payloads_fail_closed(self):
        for payload in ({'locale': 'zh', 'text': 'hello'},
                        {'locale': 'pt-PT', 'text': ''},
                        {'locale': 'pt-PT', 'text': 'a' * 24001},
                        {'locale': 'pt-PT', 'text': 'hello', 'seed': True},
                        {'locale': 'pt-PT', 'text': 'hello', 'seed': -1}):
            with self.subTest(payload=str(payload)[:70]), self.assertRaises(ValueError):
                validated_payload(payload)

    def test_no_english_style_control_prose_is_sent_to_moss(self):
        options = generation_options('pt-PT', 'fake-audio-codes', self.codec)
        self.assertNotIn('instruction', options)
        self.assertEqual(options['language'], 'Portuguese')
        self.assertEqual(options['prompt_audio_codes'], 'fake-audio-codes')
        self.assertEqual(options['mode'], 'generation')

    def test_verified_local_dependencies_and_reference_pass(self):
        model, codec = self.validate()
        self.assertEqual((model, codec), (self.model, self.codec))

    def test_unmounted_storage_or_local_output_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'NAS'):
            self.validate(mounted=lambda path: False)
        with self.assertRaisesRegex(ValueError, 'NAS'):
            self.validate(output=self.mount / 'outside/audio.wav')

    def test_shared_managed_session_is_required(self):
        with self.assertRaisesRegex(ValueError, 'managed'):
            self.validate(session_target='balanced')

    def test_changed_restored_dependency_is_rejected(self):
        path = self.codec / 'config.json'
        path.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.validate()

    def test_missing_companion_link_is_rejected(self):
        (self.model / 'audio_tokenizer').unlink()
        with self.assertRaisesRegex(ValueError, 'tokenizer'):
            self.validate()

    def test_silent_reference_is_rejected(self):
        with wave.open(str(self.reference), 'wb') as audio:
            audio.setparams((1, 2, 24000, 0, 'NONE', 'not compressed'))
            audio.writeframes(b'\x00\x00' * 6000)
        with self.assertRaisesRegex(ValueError, 'reference'):
            self.validate()


if __name__ == '__main__':
    unittest.main()
