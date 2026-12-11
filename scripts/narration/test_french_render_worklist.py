from copy import deepcopy
from hashlib import sha256
import unittest

from french_render_worklist import EXPECTED, LOCALE, MODES, make_worklist


class FrenchRenderWorklistTests(unittest.TestCase):
    def fixture(self):
        rows = [{'locale': LOCALE, 'chapter': chapter, 'mode': mode, 'lines': ['Un texte.'],
                 'textSHA256': sha256(b'Un texte.').hexdigest(), 'scriptSHA256': f'{chapter:064x}',
                 'sourceSHA256': 'a'*64} for chapter, mode in sorted(EXPECTED)]
        source = {'editions': {LOCALE: {'editionSHA256': 'b'*64, 'items': rows}}, 'coreMap': {'sha256': 'c'*64}}
        qa = {'kind': 'narration-technical-qa-report', 'sourceEditions': {LOCALE: 'b'*64}, 'readyForApp': False,
              'readings': [{**row, 'state': 'alignment-review' if row['chapter'] in (1, 8, 38)
                            and (row['chapter'], row['mode']) not in ((8, 'interpretation'), (38, 'interpretation'))
                            else 'missing-input'} for row in rows]}
        capacity = {'kind': 'narration-capacity-estimate-not-approval', 'readyForApp': False, 'pilotSamples': [
            {'locale': LOCALE, 'chapter': chapter, 'mode': mode, 'voice': 'Aiden', 'words': 2,
             'audioSeconds': 1, 'wallSeconds': .5} for mode in MODES for chapter in (1, 8)]}
        queued = {'locale': LOCALE, 'voice': 'Aiden', 'seed': 42, 'minimumAvailableGiB': 24, 'frEditionSHA256': 'b'*64,
                  'productionApproval': False,
                  'readings': [{'chapter': chapter, 'mode': 'interpretation',
                                'scriptSHA256': f'{chapter:064x}', 'chunks': 1} for chapter in (8, 38)]}
        return source, qa, capacity, queued

    def test_isolated_waves_cover_book_without_an_executable_batch(self):
        result = make_worklist(*self.fixture())
        self.assertFalse(result['queueSubmitted'])
        self.assertFalse(result['runtimeAccepted'])
        self.assertNotIn('batches', result)
        self.assertEqual(len(result['readings']), 162)
        self.assertEqual(sorted(n for wave in result['waves'] for n in wave['chapters']), list(range(1, 82)))
        self.assertEqual(result['waves'][0]['nextActions'], {
            'existing-guarded-diagnostic-do-not-duplicate': 2,
            'verify-retained-diagnostic-before-possible-reuse': 4})

    def test_stale_ledger_or_existing_task_is_rejected(self):
        args = self.fixture()
        stale = deepcopy(args[1])
        stale['readings'][0]['scriptSHA256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'mixes revisions'):
            make_worklist(args[0], stale, args[2], args[3])
        args[3]['readings'][0]['chunks'] = 2
        with self.assertRaisesRegex(ValueError, 'fresh reconciliation'):
            make_worklist(*args)

    def test_wrong_scope_sampling_and_safety_floor_fail_closed(self):
        args = self.fixture()
        args[3]['minimumAvailableGiB'] = 16
        with self.assertRaisesRegex(ValueError, 'guarded French diagnostic pair'):
            make_worklist(*args)
        args = self.fixture()
        args[2]['pilotSamples'].append(args[2]['pilotSamples'][0])
        with self.assertRaisesRegex(ValueError, 'double-count'):
            make_worklist(*args)

    def test_a_long_sentence_stays_one_passage_and_is_flagged(self):
        args = self.fixture()
        row = next(x for x in args[0]['editions'][LOCALE]['items'] if x['chapter'] == 15)
        text = ' '.join(['barrière'] * 54) + '.'
        row.update(lines=[text], textSHA256=sha256(text.encode()).hexdigest())
        result = make_worklist(*args)
        scoped = next(x for x in result['readings'] if (x['chapter'], x['mode']) == (15, row['mode']))
        self.assertEqual(scoped['guardedPassages'], 1)
        self.assertEqual(scoped['passagesAboveTarget'], [{'passage': 1, 'words': 54}])
