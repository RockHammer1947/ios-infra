from copy import deepcopy
import unittest

from editorial_decision_packet import restore_sources, verify_return
from production_preflight import identity


class EditorialDecisionPacketTests(unittest.TestCase):
    def setUp(self):
        self.packet = {'packetSHA256': '1'*64, 'items': [{'id': 'F1'}, {'id': 'W1'}]}
        self.response = {'kind': 'editorial-proposal-selections', 'schemaVersion': 1,
                         'packetSHA256': self.packet['packetSHA256'],
                         'selections': [{'id': 'F1', 'choice': 'adopt', 'notes': ''},
                                        {'id': 'W1', 'choice': 'pending', 'notes': ''}]}

    def test_partial_choices_leave_pending_and_never_approve(self):
        self.assertEqual(verify_return(self.packet, self.response),
                         {'counts': {'adopt': 1, 'pending': 1}, 'releaseApproval': False, 'changesApplied': False})

    def test_rejects_stale_missing_or_duplicate_choices(self):
        for response in [{**self.response, 'packetSHA256': '2'*64},
                         {**self.response, 'selections': self.response['selections'][:1]},
                         {**self.response, 'selections': self.response['selections'][:1]*2}]:
            with self.subTest(response=response), self.assertRaises(ValueError):
                verify_return(self.packet, response)

    def test_revise_requires_a_note(self):
        response = deepcopy(self.response)
        response['selections'][0]['choice'] = 'revise'
        with self.assertRaises(ValueError):
            verify_return(self.packet, response)
        response['selections'][0]['notes'] = 'Need a clearer link to the previous sentence.'
        self.assertEqual(verify_return(self.packet, response)['counts']['revise'], 1)

    def test_legacy_sources_pin_passages_and_the_chinese_book(self):
        def packet(book, *items):
            body = {'kind': 'editorial-proposal-decision-packet', 'schemaVersion': 1,
                    'pins': {'chineseBookSHA256': book}, 'items': list(items)}
            return {**body, 'packetSHA256': identity(body)}

        f1, w1, removed = ({'id': 'F1', 'before': 'one'}, {'id': 'W1', 'after': 'two'}, {'id': 'removed'})
        current = packet('book', f1, w1)
        old = packet('book', f1, {**w1, 'after': 'old'}, removed)
        stale_book = packet('other book', f1)
        sources = restore_sources(current, [old, stale_book])
        self.assertEqual(sources[current['packetSHA256']], {'ids': ['F1', 'W1'], 'unchanged': ['F1', 'W1']})
        self.assertEqual(sources[old['packetSHA256']], {'ids': ['F1', 'W1', 'removed'], 'unchanged': ['F1']})
        self.assertEqual(sources[stale_book['packetSHA256']]['unchanged'], [])
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            restore_sources(current, [{**old, 'items': [f1]}])
        with self.assertRaisesRegex(ValueError, 'Duplicate trusted'):
            restore_sources(current, [old, old])
