import unittest

from plan_editorial_selections import merge, verify_selected_readings
from production_preflight import identity


def packet(*items, book='source'):
    data = {'kind': 'editorial-proposal-decision-packet', 'schemaVersion': 1,
            'pins': {'chineseBookSHA256': book}, 'items': list(items)}
    return {**data, 'packetSHA256': identity(data)}


def response(source, choices):
    return {'kind': 'editorial-proposal-selections', 'schemaVersion': 1, 'packetSHA256': source['packetSHA256'],
            'selections': [{'id': item['id'], 'choice': choices.get(item['id'], ('pending', ''))[0],
                            'notes': choices.get(item['id'], ('pending', ''))[1]} for item in source['items']]}


class EditorialIntakeTests(unittest.TestCase):
    def setUp(self):
        self.first = {'id': 'F1', 'locale': 'fr-FR', 'chapter': 1, 'batch': 1, 'after': 'First.'}
        self.second = {'id': 'C71P2-1', 'locale': 'de-DE', 'chapter': 71, 'batch': 9, 'after': 'Second.'}
        self.prior, self.current = packet(self.first), packet(self.first, self.second)

    def test_unchanged_item_transfers_and_pending_does_not_revoke(self):
        results = merge(self.current, [self.prior], [response(self.prior, {'F1': ('adopt', '')}), response(self.current, {})])
        self.assertEqual([row['action'] for row in results], ['adopt-requested', 'pending'])

    def test_conflicting_actions_and_qualified_adoptions_are_held(self):
        results = merge(self.current, [self.prior], [response(self.prior, {'F1': ('retain', '')}),
                        response(self.current, {'F1': ('adopt', ''), 'C71P2-1': ('adopt', 'Only if wording is changed')})])
        self.assertEqual([row['action'] for row in results], ['conflict', 'adopt-with-notes-review'])

    def test_changed_old_item_or_chinese_source_rejected(self):
        for prior in (packet({**self.first, 'after': 'Old.'}), packet(self.first, book='prior source')):
            with self.subTest(prior=prior), self.assertRaisesRegex(ValueError, 'older choice'):
                merge(self.current, [prior], [response(prior, {'F1': ('adopt', '')})])

    def test_tampered_packet_or_unrecognized_response_rejected(self):
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            merge({**self.current, 'items': [self.first]}, [], [])
        with self.assertRaisesRegex(ValueError, 'unrecognized'):
            merge(self.current, [], [response(self.prior, {'F1': ('adopt', '')})])

    def test_swift_readback_must_confirm_both_modes_and_preview_impact(self):
        chapter = {'locale': 'fr-FR', 'chapter': 38}
        original = {**chapter, 'mode': 'original', 'spokenTextChanged': True,
                    'privateQA': 'old-preview-would-not-match'}
        reflection = {**chapter, 'mode': 'interpretation', 'spokenTextChanged': False,
                      'privateQA': 'not-in-private-qa'}
        predicted = [{**chapter, 'mode': 'original', 'privateQAPreviewWouldBeStale': True}]
        verify_selected_readings({'readings': [original, reflection]}, [chapter], predicted)
        for invalid in ([original], [original, original, reflection],
                        [{**original, 'privateQA': 'not-in-private-qa'}, reflection],
                        [original, {**reflection, 'spokenTextChanged': True}]):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, 'exact selected subset'):
                verify_selected_readings({'readings': invalid}, [chapter], predicted)
