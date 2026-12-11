"""Synthetic file-boundary fixtures; these never approve actual manuscripts or voices."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import wave

from localize_content import EDITIONS
from production_preflight import build_plan, identity, inventory, load_json, pin, receipt_decision, runtime_identity


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


class ProductionPreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.book = cls.root / 'book.json'
        source = {'number': 1, 'title': 'Example', 'original': ['Water.'], 'vernacular': ['Water.'],
                  'pairs': [], 'notes': [], 'interpretation': [{'index': 0, 'heading': 'Reflection',
                                                               'paragraphs': ['A sentence.']}]}
        save(cls.book, {'chapters': [{**source, 'number': number} for number in range(1, 82)]})
        rows = []
        for locale in EDITIONS:
            for number in range(1, 82):
                chapter = {**source, 'number': number}
                manuscript = cls.root / f'content/{locale}/chapter-{number:02d}.json'
                review = manuscript.with_name(f'chapter-{number:02d}.review.json')
                save(manuscript, chapter)
                scripts = {}
                directory = f'{locale}-agent-ch{number:02d}-v1'
                for mode, label, lines in [('original', 'Text', ['Water.']),
                                           ('interpretation', 'Reflection', ['Reflection', 'A sentence.'])]:
                    path = cls.root / f'scripts/{directory}/chapter-{number:02d}-{mode}.script.json'
                    digest = hashlib.sha256(' '.join(lines).encode()).hexdigest()
                    save(path, {'schemaVersion': 1, 'locale': locale, 'chapter': number, 'mode': mode,
                        'sourceSHA256': pin(manuscript, cls.root)['sha256'], 'scriptSHA256': digest,
                        'lines': lines, 'segments': lines})
                    scripts[label] = {'segments': len(lines), 'sha256': digest}
                    rows.append({'key': f'scripts/{locale}/chapter-{number:02d}-{mode}.script.json',
                                 'currentPath': str(path), 'snapshotPath': str(path),
                                 'bytes': path.stat().st_size, 'sha256': pin(path, cls.root)['sha256']})
                save(review, {'schemaVersion': 1, 'locale': locale, 'chapter': number,
                    'status': 'agent-edited-awaiting-cross-edition-and-audio-acceptance',
                    'humanApproval': False, 'readyForApp': False,
                    'chapterSHA256': pin(manuscript, cls.root)['sha256'],
                    'chineseBookSHA256': pin(cls.book, cls.root)['sha256'],
                    'scriptsDirectory': directory, 'scripts': scripts})
                for path in (manuscript, review):
                    rows.append({'key': f'manuscripts/{locale}/{path.name}', 'currentPath': str(path),
                                 'snapshotPath': str(path), 'bytes': path.stat().st_size,
                                 'sha256': pin(path, cls.root)['sha256']})
        cls.core = cls.root / 'core.json'
        save(cls.core, {'schemaVersion': 1, 'files': rows})
        cls.base = inventory(cls.book, cls.core, cls.root)
        cls.dependency = cls.root / 'runtime.py'
        cls.dependency.write_text('# Synthetic test runtime, never executed.\n')
        cls.provider = cls.root / 'provider.json'
        save(cls.provider, {'protocol': 1, 'id': 'synthetic-test-provider', 'revision': 'test-v1',
            'dependencies': [str(cls.dependency)], 'output': 'audio.wav', 'output_kind': 'audio',
            'argv': ['synthetic-not-executable'], 'resources': {'device': 'gpu', 'min_available_gib': 16}})
        cls.runtime = {'provider': pin(cls.provider, cls.root),
                       'dependencies': [pin(cls.dependency, cls.root)], 'voiceID': 'Synthetic fixture', 'assets': {}}
        cls.runtime_hash = runtime_identity(cls.runtime, cls.root, [cls.root])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.source = copy.deepcopy(self.base)
        self.approvals = {'schemaVersion': 1, 'kind': 'narration-production-acceptance', 'editions': {}}
        for locale in EDITIONS:
            evidence = {}
            for category in ('editorial', 'listening', 'accent'):
                path = self.root / f'evidence/{locale}-{category}.json'
                save(path, {'schemaVersion': 1, 'kind': 'narration-acceptance', 'locale': locale,
                    'category': category, 'accepted': True, 'reviewerKind': 'human',
                    'subjectSHA256': self.source['editions'][locale]['editionSHA256'] if category == 'editorial' else self.runtime_hash,
                    'fixtureNotice': 'Synthetic unit-test decision, not a real acceptance'})
                evidence[category] = pin(path, self.root)
            self.approvals['editions'][locale] = {'sourceEditionSHA256': self.source['editions'][locale]['editionSHA256'],
                'runtime': copy.deepcopy(self.runtime), 'evidence': evidence}

    def plan(self, approvals=None):
        return build_plan(self.source, self.approvals if approvals is None else approvals,
                          self.root / 'receipts', self.root, [self.root])

    def test_inventory_covers_all_six_editions_81_chapters_and_both_modes(self):
        self.assertEqual(self.base['manuscriptsChecked'], 486)
        self.assertEqual(self.base['readingsChecked'], 972)
        self.assertTrue(all(len(value['items']) == 162 for value in self.base['editions'].values()))
        self.assertFalse(self.base['readyForApp'])
        for locale, edition in self.base['editions'].items():
            book = {'chapters': [load_json(self.root / f'content/{locale}/chapter-{n:02d}.json')
                                 for n in range(1, 82)]}
            self.assertEqual(edition['editorialBookSHA256'], identity(book))
            layout = {f"{item['chapter']}.{item['mode']}": identity(load_json(item['script']['path'])['segments'])
                      for item in edition['items']}
            self.assertEqual(edition['speechLayoutSHA256'], identity(layout))

    def test_pending_voices_block_every_item_without_default_selection(self):
        result = self.plan({'schemaVersion': 1, 'kind': 'narration-production-acceptance', 'editions': {}})
        self.assertEqual((result['renderCount'], result['blockedCount']), (0, 972))
        self.assertFalse(result['allRenderGatesAccepted'])
        self.assertIsNone(result['queueBatch'])

    def test_pinned_acceptance_makes_a_plan_not_an_inference_or_publication(self):
        result = self.plan()
        self.assertEqual((result['renderCount'], result['reuseCount'], result['blockedCount']), (972, 0, 0))
        self.assertTrue(result['allRenderGatesAccepted'])
        self.assertFalse(result['queueSubmitted'])
        self.assertFalse(result['readyForApp'])
        self.assertIsNone(result['queueBatch'])

    def test_stale_edition_approval_blocks_that_full_edition(self):
        self.approvals['editions']['fr-FR']['sourceEditionSHA256'] = '0' * 64
        result = self.plan()
        self.assertEqual(result['blockedCount'], 162)
        self.assertEqual(result['renderCount'], 810)

    def test_pending_source_choice_cannot_be_overridden_by_an_approval(self):
        self.source['editions']['de-DE']['pendingChoices'] = [{'chapter': 38, 'id': 'lower-virtue'}]
        self.assertEqual(self.plan()['blockedCount'], 162)

    def test_accent_evidence_cannot_be_reused_between_portuguese_regions(self):
        self.approvals['editions']['pt-PT']['evidence']['accent'] = self.approvals['editions']['pt-BR']['evidence']['accent']
        self.assertEqual(self.plan()['blockedCount'], 162)

    def test_source_or_runtime_evidence_must_match_its_exact_subject(self):
        self.approvals['editions']['it-IT']['evidence']['editorial'] = self.approvals['editions']['it-IT']['evidence']['listening']
        self.assertEqual(self.plan()['blockedCount'], 162)

    def test_model_review_requires_calibration_not_just_accepted_true(self):
        path = self.root / 'model-review.json'
        evidence = {'schemaVersion': 1, 'kind': 'narration-acceptance', 'locale': 'de-DE',
                    'category': 'listening', 'accepted': True, 'reviewerKind': 'calibrated-audio-model',
                    'subjectSHA256': self.runtime_hash, 'calibrationPassed': False}
        save(path, evidence)
        self.approvals['editions']['de-DE']['evidence']['listening'] = pin(path, self.root)
        self.assertEqual(self.plan()['blockedCount'], 162)

    def test_runtime_dependency_mutation_or_missing_dependency_is_rejected(self):
        runtime = copy.deepcopy(self.runtime)
        runtime['dependencies'] = []
        with self.assertRaises(ValueError):
            runtime_identity(runtime, self.root, [self.root])
        runtime = copy.deepcopy(self.runtime)
        runtime['dependencies'][0]['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            runtime_identity(runtime, self.root, [self.root])

    def test_provider_identity_and_reference_audio_affect_the_generation_key(self):
        provider = load_json(self.provider)
        provider['revision'] = 'test-v2'
        revised = self.root / 'revised-provider.json'
        save(revised, provider)
        runtime = copy.deepcopy(self.runtime)
        runtime['provider'] = pin(revised, self.root)
        self.assertNotEqual(runtime_identity(runtime, self.root, [self.root]), self.runtime_hash)
        reference = self.root / 'reference.wav'
        reference.write_bytes(b'Synthetic unit-test reference')
        runtime = copy.deepcopy(self.runtime)
        runtime['assets']['reference_audio'] = pin(reference, self.root)
        self.assertNotEqual(runtime_identity(runtime, self.root, [self.root]), self.runtime_hash)

    def test_no_bool_schema_duplicate_keys_nan_or_unsafe_paths(self):
        for text in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}'):
            path = self.root / 'invalid.json'
            path.write_text(text)
            with self.assertRaises(ValueError):
                load_json(path)
        with self.assertRaises(ValueError):
            pin(self.book, self.root / 'not-the-book-root')
        self.approvals['schemaVersion'] = True
        with self.assertRaises(ValueError):
            self.plan()

    def test_stale_or_duplicate_core_rows_fail_closed(self):
        data = load_json(self.core)
        data['files'][0]['sha256'] = '0' * 64
        path = self.root / 'bad-core.json'
        save(path, data)
        with self.assertRaises(ValueError):
            inventory(self.book, path, self.root)
        data = load_json(self.core)
        data['files'][0] = data['files'][1]
        save(path, data)
        with self.assertRaises(ValueError):
            inventory(self.book, path, self.root)

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / 'outside'
            target.write_bytes(b'outside')
            link = self.root / 'outside-link'
            link.symlink_to(target)
            try:
                with self.assertRaises(ValueError):
                    pin(link, self.root)
            finally:
                link.unlink()

    def altered_review_core(self, chapter, change, name):
        """Keep the shared fixture immutable when exercising legacy/audit input."""
        data = load_json(self.core)
        row = next(row for row in data['files']
                   if row['key'] == f'manuscripts/de-DE/chapter-{chapter:02d}.review.json')
        review = load_json(row['currentPath'])
        change(review)
        path = self.root / f'{name}.review.json'
        save(path, review)
        record = pin(path, self.root)
        row.update({'currentPath': record['path'], 'snapshotPath': record['path'],
                    'bytes': record['bytes'], 'sha256': record['sha256']})
        core = self.root / f'{name}.core.json'
        save(core, data)
        return core

    def test_omitted_legacy_directory_uses_only_the_validated_default(self):
        core = self.altered_review_core(1, lambda review: review.pop('scriptsDirectory'), 'legacy-directory')
        result = inventory(self.book, core, self.root)
        self.assertEqual(result['readingsChecked'], 972)

    def test_inventory_preserves_pinned_unresolved_source_choices(self):
        audit = self.root / 'source-choice-audit.json'
        save(audit, {'schemaVersion': 1, 'chapters': [8, 38], 'locales': ['de-DE'],
            'chineseBookSHA256': pin(self.book, self.root)['sha256'],
            'decisions': [{'id': 'chapter38-base-text', 'pendingChoice': 'Synthetic choice',
                           'choiceConfirmed': False, 'bulkSynthesisAllowed': False}]})
        def update(review):
            review['sourceAudit'] = {**pin(audit, self.root), 'chapter': 38}
        core = self.altered_review_core(38, update, 'pending-source')
        result = inventory(self.book, core, self.root)
        self.assertEqual(result['editions']['de-DE']['pendingChoices'],
                         [{'chapter': 38, 'id': 'chapter38-base-text', 'choice': 'Synthetic choice'}])

    def test_historical_audit_requires_pinned_unchanged_chapter(self):
        previous = self.root / 'prior-source-book.json'
        old_book = load_json(self.book)
        old_book['chapters'][37]['interpretation'][0]['paragraphs'] = ['Prior commentary.']
        save(previous, old_book)
        previous_pin = pin(previous, self.root)
        for chapter, compatible in ((1, True), (38, False)):
            with self.subTest(chapter=chapter):
                audit = self.root / f'historical-audit-{chapter}.json'
                save(audit, {'schemaVersion': 1, 'chapter': chapter, 'locales': ['de-DE'],
                             'fixedChineseBookSHA256': previous_pin['sha256']})
                core = self.altered_review_core(chapter, lambda review: review.update(
                    sourceAudit={'path': str(audit), 'sha256': pin(audit, self.root)['sha256'],
                                 'chapter': chapter}), f'historical-{chapter}')
                with self.assertRaisesRegex(ValueError, 'source audit'):
                    inventory(self.book, core, self.root)
                data = load_json(core)
                save(core, {**data, 'sourceBookHistory': [previous_pin]})
                if compatible:
                    self.assertEqual(inventory(self.book, core, self.root)['readingsChecked'], 972)
                else:
                    with self.assertRaisesRegex(ValueError, 'source audit'):
                        inventory(self.book, core, self.root)

    def receipt(self):
        item = copy.deepcopy(self.source['editions']['de-DE']['items'][0])
        plan = self.plan()
        entry = next(row for row in plan['items'] if row['locale'] == item['locale']
                     and row['chapter'] == item['chapter'] and row['mode'] == item['mode'])
        folder = self.root / 'render-fixture'
        folder.mkdir(exist_ok=True)
        audio = folder / 'audio.wav'
        with wave.open(str(audio), 'wb') as output:
            output.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
            output.writeframes(b'\x01\x00' * 800)
        metadata = folder / 'audio.narration.json'
        save(metadata, {'schemaVersion': 1, 'locale': item['locale'], 'voice': self.runtime['voiceID'],
            'sampleRate': 8000, 'duration': .1, 'textSHA256': item['textSHA256'],
            'segments': [{'index': 0, 'text': ' '.join(item['lines']), 'start': 0, 'end': .1}]})
        receipt = {'schemaVersion': 1, 'kind': 'narration-render-receipt', 'status': 'rendered-awaiting-audit',
            'jobID': entry['jobID'], 'locale': item['locale'], 'chapter': item['chapter'], 'mode': item['mode'],
            'sourceSHA256': item['sourceSHA256'], 'scriptSHA256': item['scriptSHA256'],
            'runtimeSHA256': self.runtime_hash, 'files': {'audio': pin(audio, self.root), 'metadata': pin(metadata, self.root)}}
        return item, entry, receipt, audio, metadata

    def test_complete_receipt_reuses_raw_audio_but_never_approves_it(self):
        item, entry, receipt, _, _ = self.receipt()
        result = receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)
        self.assertEqual(result['action'], 'reuse-render')
        self.assertFalse(result['contentOrListeningApproved'])
        self.assertFalse(result['readyForApp'])

    def test_resume_plan_reuses_one_complete_raw_render_without_overwriting(self):
        _, entry, receipt, audio, metadata = self.receipt()
        receipt_path = self.root / f'receipts/{entry["jobID"]}.json'
        save(receipt_path, receipt)
        before = [pin(path, self.root) for path in (receipt_path, audio, metadata)]
        try:
            result = self.plan()
            self.assertEqual((result['reuseCount'], result['renderCount'], result['blockedCount']), (1, 971, 0))
            self.assertEqual(before, [pin(path, self.root) for path in (receipt_path, audio, metadata)])
            self.assertFalse(result['queueSubmitted'])
        finally:
            receipt_path.unlink()

    def test_partial_wrong_source_wrong_model_or_changed_audio_needs_new_render(self):
        item, entry, receipt, audio, _ = self.receipt()
        for key in ('sourceSHA256', 'scriptSHA256', 'runtimeSHA256', 'jobID'):
            bad = copy.deepcopy(receipt)
            bad[key] = '0' * 64
            self.assertEqual(receipt_decision(bad, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')
        audio.write_bytes(b'partial WAV')
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')
        self.assertEqual(receipt_decision(None, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')

    def test_rejected_output_or_changed_metadata_is_never_reused(self):
        item, entry, receipt, _, metadata = self.receipt()
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'reuse-render')
        receipt['status'] = 'rejected'
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')
        receipt['status'] = 'rendered-awaiting-audit'
        data = load_json(metadata)
        data['segments'][0]['text'] = 'Wrong words.'
        save(metadata, data)
        receipt['files']['metadata'] = pin(metadata, self.root)
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')

    def test_repinned_truncated_waveform_and_wrong_voice_are_not_reused(self):
        item, _, receipt, audio, metadata = self.receipt()
        data = load_json(metadata)
        data['voice'] = 'Wrong fixture voice'
        save(metadata, data)
        receipt['files']['metadata'] = pin(metadata, self.root)
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')
        data['voice'] = self.runtime['voiceID']
        save(metadata, data)
        receipt['files']['metadata'] = pin(metadata, self.root)
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'reuse-render')
        audio.write_bytes(audio.read_bytes()[:-2])
        receipt['files']['audio'] = pin(audio, self.root)
        self.assertEqual(receipt_decision(receipt, item, self.runtime_hash, self.runtime['voiceID'], self.root)['action'], 'render-new-attempt')


if __name__ == '__main__':
    unittest.main()
