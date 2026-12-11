"""Synthetic execution only: no real voice acceptance, GPU or cloud services."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import test_production_preflight as fixtures
from production_preflight import build_plan, inventory, load_json, pin, runtime_identity
from production_executor import CONTROLLER_DEPENDENCIES, execute_request, prepare_batches, verify_model_closure


class ProductionExecutorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.ProductionPreflightTests.setUpClass()
        cls.shared = fixtures.ProductionPreflightTests

    @classmethod
    def tearDownClass(cls):
        cls.shared.tearDownClass()

    def setUp(self):
        self.fixture = self.shared('test_inventory_covers_all_six_editions_81_chapters_and_both_modes')
        self.fixture.setUp()
        self.tmp = tempfile.TemporaryDirectory(dir=self.shared.root)
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.root = self.shared.root
        self.code = Path(__file__).resolve().parent
        self.runner = self.folder / 'runners/local_tts_runner.py'
        self.runner.parent.mkdir()
        self.runner.write_text('# Synthetic renderer; tests inject its output, never execute it.\n')
        self.model = self.folder / 'model'
        self.model.mkdir()
        self.weight = self.model / 'model.safetensors'
        self.weight.write_bytes(b'Synthetic model bytes, not a loadable checkpoint')
        fixtures.save(self.model / 'config.json', {'fixture': True})
        self.closure = self.folder / 'model-closure.json'
        rows = [{'path': path.name, **{key: value for key, value in pin(path, self.root).items() if key != 'path'}}
                for path in sorted(self.model.iterdir())]
        fixtures.save(self.closure, {'schemaVersion': 1, 'kind': 'narration-model-closure',
            'bundles': [{'role': 'model', 'root': str(self.model), 'files': rows, 'links': {}}]})
        self.engine_config = self.folder / 'qwen-config.json'
        fixtures.save(self.engine_config, {'storage_mount': str(self.root), 'production_root': str(self.root),
                                          'model_path': str(self.model)})
        self.config_path = self.folder / 'executor-config.json'
        self.config = {'schemaVersion': 1, 'kind': 'narration-production-executor-config',
            'storage_mount': str(self.root), 'production_root': str(self.root),
            'runtime_roots': [str(self.root), str(self.code), str(Path(sys.executable).resolve().parent)],
            'python': str(Path(sys.executable).resolve()), 'runner_root': str(self.runner.parent),
            'queue_providers': {'qwen': 'synthetic-production-qwen', 'moss': 'synthetic-production-moss'},
            'receipts_root': str(self.folder / 'receipts'), 'timeout_seconds': 60}
        fixtures.save(self.config_path, self.config)
        self.provider = self.folder / 'provider.json'
        dependencies = [self.runner, self.engine_config, self.closure, self.config_path,
                        Path(sys.executable).resolve(), *CONTROLLER_DEPENDENCIES]
        fixtures.save(self.provider, {'protocol': 1, 'id': 'synthetic-approved-qwen', 'revision': 'test-v1',
            'argv': [self.config['python'], str(self.runner), '--config', str(self.engine_config),
                     '--request', '{request}', '--output', '{output}'],
            'dependencies': [str(path) for path in dependencies],
            'resources': {'device': 'gpu', 'min_available_gib': 16},
            'output': 'audio.wav', 'output_kind': 'audio', 'generationClosure': str(self.closure)})
        self.runtime = {'provider': pin(self.provider, self.root),
                        'dependencies': [pin(path, path.parent) for path in dependencies], 'voiceID': 'Aiden', 'assets': {}}
        self.acceptance = self.folder / 'acceptance.json'
        self.refresh_acceptance()
        self.calls = []

    def refresh_acceptance(self):
        self.runtime['provider'] = pin(self.provider, self.root)
        provider = load_json(self.provider)
        self.runtime['dependencies'] = [pin(path, Path(path).parent) for path in provider['dependencies']]
        digest = runtime_identity(self.runtime, self.root, self.config['runtime_roots'])
        for locale, record in self.fixture.approvals['editions'].items():
            record['runtime'] = copy.deepcopy(self.runtime)
            for category in ('listening', 'accent'):
                path = self.folder / f'{locale}-{category}.json'
                fixtures.save(path, {'schemaVersion': 1, 'kind': 'narration-acceptance', 'locale': locale,
                    'category': category, 'accepted': True, 'reviewerKind': 'human', 'subjectSHA256': digest,
                    'fixtureNotice': 'Synthetic unit-test acceptance only'})
                record['evidence'][category] = pin(path, self.root)
        fixtures.save(self.acceptance, self.fixture.approvals)

    def prepare(self, **options):
        return prepare_batches(self.shared.book, self.shared.core, self.acceptance, self.config_path, **options)

    def request(self):
        plan = self.prepare()
        job = copy.deepcopy(plan['batches'][0]['jobs'][0]['request'])
        job['manifest'] = plan['providerManifests'][job['provider']]
        return {'spec': job}

    def fake_render(self, argv, **options):
        self.calls.append((argv, options))
        request = load_json(argv[argv.index('--request') + 1])['spec']
        payload = request['payload']
        output = Path(argv[argv.index('--output') + 1])
        with wave.open(str(output), 'wb') as stream:
            stream.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            stream.writeframes(b'\x01\x00' * 800)
        fixtures.save(output.with_suffix('.narration.json'), {'schemaVersion': 1, 'locale': payload['locale'],
            'voice': payload['voice'], 'sampleRate': 8000, 'duration': .1,
            'textSHA256': hashlib.sha256(payload['text'].encode()).hexdigest(),
            'segments': [{'index': 0, 'text': ' '.join(payload['text'].split()), 'start': 0, 'end': .1}]})
        return subprocess.CompletedProcess(argv, 0)

    def execute(self, request=None, output=None, run=None, **kwargs):
        return execute_request(self.request() if request is None else request,
            output or self.folder / 'attempt-1/audio.wav', self.config_path,
            session_target='h3', mounted=lambda _: True, run=run or self.fake_render, **kwargs)

    def test_972_readings_split_into_queue_sized_batches_without_submission(self):
        result = self.prepare()
        self.assertEqual([len(batch['jobs']) for batch in result['batches']], [500, 472])
        self.assertFalse(result['queueSubmitted'])
        self.assertFalse(result['readyForApp'])
        self.assertTrue(all(len(json.dumps(batch).encode()) <= 4 * 1024 * 1024 for batch in result['batches']))

    def test_pending_acceptance_does_not_emit_any_executable_jobs(self):
        fixtures.save(self.acceptance, {'schemaVersion': 1, 'kind': 'narration-production-acceptance', 'editions': {}})
        result = self.prepare()
        self.assertEqual(result['batches'], [])
        self.assertEqual(result['preflight']['blockedCount'], 972)

    def test_pilot_emits_only_chapter_one_text_and_reflection_of_the_requested_region(self):
        result = self.prepare(pilot_locale='pt-PT')
        jobs = result['batches'][0]['jobs']
        payloads = [job['request']['payload'] for job in jobs]
        self.assertEqual([(p['locale'], p['chapter'], p['mode']) for p in payloads],
                         [('pt-PT', 1, 'original'), ('pt-PT', 1, 'interpretation')])
        self.assertEqual(len(result['batches']), 1)
        self.assertEqual(len(result['providerManifests']), 1)
        self.assertEqual(result['preflight']['renderCount'], 972)
        self.assertEqual(result['renderScope'], {'kind': 'first-chapter-pilot', 'locale': 'pt-PT',
            'chapter': 1, 'planned': 2, 'reused': 0, 'blocked': 0})
        self.assertFalse(result['queueSubmitted'])
        self.assertFalse(result['readyForApp'])

    def test_blocked_pilot_does_not_substitute_another_accepted_region(self):
        approvals = load_json(self.acceptance)
        del approvals['editions']['pt-PT']
        fixtures.save(self.acceptance, approvals)
        result = self.prepare(pilot_locale='pt-PT')
        self.assertGreater(result['preflight']['renderCount'], 0)
        self.assertEqual(result['renderScope'], {'kind': 'first-chapter-pilot', 'locale': 'pt-PT',
            'chapter': 1, 'planned': 0, 'reused': 0, 'blocked': 2})
        self.assertEqual(result['batches'], [])
        self.assertEqual(result['providerManifests'], {})
        self.assertFalse(result['queueSubmitted'])

    def test_pilot_omits_exact_existing_raw_render_without_marking_it_approved(self):
        result = self.prepare(pilot_locale='pt-PT')
        job = copy.deepcopy(result['batches'][0]['jobs'][0]['request'])
        job['manifest'] = result['providerManifests'][job['provider']]
        self.execute({'spec': job}, self.folder / 'pilot-text/audio.wav')
        next_plan = self.prepare(pilot_locale='pt-PT')
        job, = next_plan['batches'][0]['jobs']
        self.assertEqual(job['request']['payload']['mode'], 'interpretation')
        self.assertEqual(next_plan['renderScope']['reused'], 1)
        self.assertEqual(next_plan['renderScope']['planned'], 1)
        self.assertFalse(next_plan['readyForApp'])

    def test_pilot_excludes_the_existing_english_edition(self):
        with self.assertRaisesRegex(ValueError, 'pilot locale'):
            self.prepare(pilot_locale='en-US')

    def test_edition_render_plan_never_admits_another_approved_locale(self):
        result = self.prepare(edition_locale='fr-FR')
        payloads = [job['request']['payload'] for batch in result['batches'] for job in batch['jobs']]
        self.assertEqual({p['locale'] for p in payloads}, {'fr-FR'})
        self.assertEqual({(p['chapter'], p['mode']) for p in payloads},
                         {(n, mode) for n in range(1, 82) for mode in ('original', 'interpretation')})
        self.assertEqual(result['renderScope'], {'kind': 'one-edition', 'locale': 'fr-FR',
                                                 'planned': 162, 'reused': 0, 'blocked': 0})
        self.assertFalse(result['queueSubmitted'])
        with self.assertRaisesRegex(ValueError, 'mutually exclusive'):
            self.prepare(edition_locale='fr-FR', pilot_locale='de-DE')

    def test_plan_rejects_acceptance_changed_after_it_was_pinned(self):
        def mutate_after_inventory(*args):
            source = inventory(*args)
            self.acceptance.write_bytes(self.acceptance.read_bytes() + b' ')
            return source

        with patch('production_executor.inventory', side_effect=mutate_after_inventory):
            with self.assertRaisesRegex(ValueError, 'acceptance.*changed|changed.*acceptance'):
                self.prepare()

    def use_guarded_qwen(self, *, base_pinned=True, reserve=24):
        guard = self.runner.with_name('guarded_tts_runner.py')
        guard.write_text('# Synthetic guarded renderer; tests never execute it.\n')
        provider = load_json(self.provider)
        provider['argv'][1] = str(guard)
        provider['dependencies'].extend((str(guard), str(self.code / 'guarded_tts_runner.py')))
        if not base_pinned:
            provider['dependencies'].remove(str(self.runner))
        provider['resources']['min_available_gib'] = reserve
        fixtures.save(self.provider, provider)
        self.refresh_acceptance()
        return guard

    def test_guarded_qwen_runs_the_accepted_variant_and_cannot_reuse_the_plain_take(self):
        plain = self.execute()
        guard = self.use_guarded_qwen()
        plan = self.prepare(pilot_locale='de-DE')
        self.assertEqual(plan['renderScope']['reused'], 0)
        self.assertEqual(plan['renderScope']['planned'], 2)
        result = self.execute(output=self.folder / 'attempt-guarded/audio.wav')
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(Path(self.calls[-1][0][1]), guard)
        self.assertFalse(result['readyForApp'])
        self.assertNotEqual(load_json(plain['receiptPath'])['runtimeSHA256'],
                            load_json(result['receiptPath'])['runtimeSHA256'])

    def test_guarded_qwen_requires_its_sibling_base_renderer_pin(self):
        self.use_guarded_qwen(base_pinned=False)
        with self.assertRaisesRegex(ValueError, 'guarded Qwen.*base renderer'):
            self.prepare(pilot_locale='fr-FR')

    def test_guarded_qwen_cannot_use_a_smaller_memory_reserve(self):
        self.use_guarded_qwen(reserve=16)
        with self.assertRaisesRegex(ValueError, 'guarded Qwen.*24 GiB'):
            self.prepare(pilot_locale='fr-FR')

    def test_guarded_input_rejected_before_renderer_or_output_creation(self):
        self.use_guarded_qwen()
        request = self.request()
        output = self.folder / 'guard-rejected/audio.wav'
        with patch('guarded_tts_runner.bounded_chunks', side_effect=ValueError('unsafe for guarded chunking')) as guard:
            with self.assertRaisesRegex(ValueError, 'unsafe for guarded chunking'):
                self.execute(request, output)
        guard.assert_called_once()
        self.assertEqual(self.calls, [])
        self.assertFalse(output.parent.exists())

    def test_pins_are_revalidated_before_renderer_and_receipt_is_not_approval(self):
        result = self.execute()
        self.assertEqual(result['action'], 'rendered-awaiting-audit')
        self.assertEqual(len(self.calls), 1)
        receipt = load_json(result['receiptPath'])
        self.assertEqual(receipt['status'], 'rendered-awaiting-audit')
        self.assertFalse(result['readyForApp'])
        self.assertFalse(result['contentOrListeningApproved'])
        self.assertTrue(self.calls[0][1]['check'])
        self.assertFalse(self.calls[0][1].get('shell', False))

    def test_changed_weight_bytes_abort_before_renderer_even_when_manifest_unchanged(self):
        request = self.request()
        self.weight.write_bytes(b'Changed weights')
        with self.assertRaises(ValueError):
            self.execute(request)
        self.assertEqual(self.calls, [])

    def test_extra_weight_file_and_unsafe_model_manifest_paths_fail_closed(self):
        closure = load_json(self.closure)
        (self.model / 'extra.safetensors').write_bytes(b'Unpinned extra shard')
        with self.assertRaises(ValueError):
            verify_model_closure(closure, load_json(self.engine_config), self.config['runtime_roots'])
        (self.model / 'extra.safetensors').unlink()
        closure['bundles'][0]['files'][0]['path'] = '../escape'
        with self.assertRaises(ValueError):
            verify_model_closure(closure, load_json(self.engine_config), self.config['runtime_roots'])

    def test_stale_acceptance_aborts_before_renderer(self):
        request = self.request()
        self.acceptance.write_text('{}')
        with self.assertRaises(ValueError):
            self.execute(request)
        self.assertEqual(self.calls, [])

    def test_current_script_edit_after_planning_fails_before_renderer(self):
        request = self.request()
        path = self.root / 'scripts/de-DE-agent-ch01-v1/chapter-01-original.script.json'
        before = path.read_bytes()
        try:
            path.write_bytes(before + b' ')
            with self.assertRaises(ValueError):
                self.execute(request)
            self.assertEqual(self.calls, [])
        finally:
            path.write_bytes(before)

    def test_queue_manifest_cannot_lower_the_accepted_memory_reserve(self):
        request = self.request()
        request['spec']['manifest']['resources']['min_available_gib'] = 4
        with self.assertRaises(ValueError):
            self.execute(request)
        self.assertEqual(self.calls, [])

    def moss_fixture(self):
        codec = self.folder / 'codec'
        codec.mkdir()
        (codec / 'model.safetensors').write_bytes(b'Synthetic codec bytes')
        link = self.model / 'audio_tokenizer'
        link.symlink_to(codec, target_is_directory=True)
        closure = load_json(self.closure)
        closure['bundles'][0]['links'] = {'audio_tokenizer': str(codec)}
        codec_pin = pin(codec / 'model.safetensors', self.root)
        closure['bundles'].append({'role': 'tokenizer', 'root': str(codec), 'links': {},
            'files': [{'path': 'model.safetensors', 'bytes': codec_pin['bytes'], 'sha256': codec_pin['sha256']}]})
        fixtures.save(self.closure, closure)
        config = load_json(self.engine_config)
        config['tokenizer_path'] = str(codec)
        fixtures.save(self.engine_config, config)
        moss_runner = self.runner.with_name('moss_tts_runner.py')
        moss_runner.write_text('# Synthetic MOSS protocol fixture; not executed.\n')
        reference = self.folder / 'synthetic-reference.wav'
        with wave.open(str(reference), 'wb') as stream:
            stream.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            stream.writeframes(b'\x20\x00' * 800)
        provider = load_json(self.provider)
        provider['argv'][1] = str(moss_runner)
        provider['dependencies'].append(str(moss_runner))
        fixtures.save(self.provider, provider)
        self.runtime['voiceID'] = 'MOSS-Aiden-synthetic-reference'
        self.runtime['assets'] = {'reference_audio': pin(reference, self.root)}
        self.refresh_acceptance()
        return reference

    def test_moss_protocol_binds_reference_audio_and_both_model_bundles(self):
        reference = self.moss_fixture()
        result = self.execute()
        self.assertEqual(result['action'], 'rendered-awaiting-audit')
        self.assertIn('moss_tts_runner.py', self.calls[0][0][1])
        inner_request = load_json(self.calls[0][0][self.calls[0][0].index('--request') + 1])
        self.assertEqual(inner_request['spec']['assets']['reference_audio'], str(reference.resolve()))

    def test_smb_directory_link_classification_keeps_strict_target_checks(self):
        self.moss_fixture()
        original = os.walk
        def misclassified(root, **options):
            for directory, dirs, files in original(root, **options):
                if Path(directory).resolve() == self.model.resolve() and 'audio_tokenizer' in dirs:
                    dirs.remove('audio_tokenizer')
                    files.append('audio_tokenizer')
                yield directory, dirs, files
        with patch('production_executor.os.walk', misclassified):
            result = verify_model_closure(load_json(self.closure), load_json(self.engine_config), self.config['runtime_roots'])
            self.assertEqual(result['bundlesChecked'], 2)
            bad = load_json(self.closure)
            bad['bundles'][0]['links']['audio_tokenizer'] = str(self.root)
            with self.assertRaises(ValueError):
                verify_model_closure(bad, load_json(self.engine_config), self.config['runtime_roots'])

    def test_managed_session_and_mounted_nas_are_required(self):
        request = self.request()
        for target, mounted in ((None, lambda _: True), ('h3', lambda _: False)):
            with self.assertRaises(ValueError):
                execute_request(request, self.folder / 'no-run/audio.wav', self.config_path,
                                session_target=target, mounted=mounted, run=self.fake_render)
        self.assertEqual(self.calls, [])

    def test_output_escape_and_existing_partial_are_not_overwritten(self):
        request = self.request()
        with tempfile.TemporaryDirectory() as outside:
            with self.assertRaises(ValueError):
                self.execute(request, Path(outside) / 'audio.wav')
        output = self.folder / 'partial/audio.wav'
        output.parent.mkdir()
        output.write_bytes(b'Preserve failed attempt')
        with self.assertRaises(FileExistsError):
            self.execute(request, output)
        self.assertEqual(output.read_bytes(), b'Preserve failed attempt')

    def test_job_identity_and_free_text_cannot_override_approved_script(self):
        request = self.request()
        request['spec']['payload']['jobID'] = '0' * 64
        with self.assertRaises(ValueError):
            self.execute(request)
        request = self.request()
        request['spec']['payload']['text'] = 'Unapproved replacement'
        with self.assertRaises(ValueError):
            self.execute(request)
        self.assertEqual(self.calls, [])

    def test_subprocess_failure_preserves_partial_without_publishing_receipt(self):
        def fail(argv, **options):
            path = Path(argv[argv.index('--output') + 1])
            path.write_bytes(b'Partial audio')
            raise subprocess.CalledProcessError(1, argv)
        with self.assertRaises(subprocess.CalledProcessError):
            self.execute(run=fail)
        self.assertFalse(list((self.folder / 'receipts').rglob('*.json')))
        self.assertEqual((self.folder / 'attempt-1/audio.wav').read_bytes(), b'Partial audio')

    def test_wrong_renderer_metadata_does_not_create_a_success_receipt(self):
        def wrong_voice(argv, **options):
            result = self.fake_render(argv, **options)
            path = Path(argv[argv.index('--output') + 1]).with_suffix('.narration.json')
            data = load_json(path)
            data['voice'] = 'Not the approved fixture voice'
            fixtures.save(path, data)
            return result
        with self.assertRaises(ValueError):
            self.execute(run=wrong_voice)
        self.assertFalse(list((self.folder / 'receipts').rglob('*.json')))

    def test_complete_raw_receipt_reuses_into_new_attempt_without_inference(self):
        request = self.request()
        first = self.execute(request)
        original = pin(self.folder / 'attempt-1/audio.wav', self.root)
        second = self.execute(request, self.folder / 'attempt-2/audio.wav')
        self.assertEqual(second['action'], 'reuse-render')
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(original, pin(original['path'], self.root))
        self.assertEqual(load_json(first['receiptPath'])['jobID'], load_json(second['receiptPath'])['jobID'])

    def test_invalid_old_receipt_is_preserved_and_new_attempt_is_discovered(self):
        request = self.request()
        job_id = request['spec']['payload']['jobID']
        legacy = self.folder / f'receipts/{job_id}.json'
        fixtures.save(legacy, {'synthetic': 'bad-old-receipt'})
        before = legacy.read_bytes()
        self.execute(request)
        self.assertEqual(legacy.read_bytes(), before)
        plan = self.prepare()['preflight']
        self.assertEqual((plan['reuseCount'], plan['renderCount']), (1, 971))

    def test_changed_weight_during_render_keeps_audio_but_does_not_publish(self):
        def mutate(argv, **options):
            result = self.fake_render(argv, **options)
            self.weight.write_bytes(b'Weights changed during generation')
            return result
        with self.assertRaises(ValueError):
            self.execute(run=mutate)
        self.assertTrue((self.folder / 'attempt-1/audio.wav').is_file())
        self.assertFalse(list((self.folder / 'receipts').rglob('*.json')))

    def test_unpinned_executor_configuration_is_not_accepted_as_a_runtime(self):
        provider = load_json(self.provider)
        provider['dependencies'].remove(str(self.config_path))
        fixtures.save(self.provider, provider)
        self.refresh_acceptance()
        with self.assertRaises(ValueError):
            self.prepare()

    def test_unpinned_editorial_validation_module_blocks_execution_preparation(self):
        provider = load_json(self.provider)
        provider['dependencies'].remove(str(self.code / 'validate_editorial_pilots.py'))
        fixtures.save(self.provider, provider)
        self.refresh_acceptance()
        with self.assertRaises(ValueError):
            self.prepare()


if __name__ == '__main__':
    unittest.main()
