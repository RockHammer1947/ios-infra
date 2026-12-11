import unittest

from localize_content import EDITIONS
from scan_meaning_editorial_voice import markers, scan


class MeaningEditorialVoiceTests(unittest.TestCase):
    def test_locale_specific_candidates(self):
        for locale, text in {
            'de-DE': 'Diese Ausgabe liest den Satz so.',
            'fr-FR': "L'édition garde cette formulation.",
            'es-ES': 'Esta edición conserva la frase.',
            'it-IT': 'Questa edizione conserva la frase.',
            'pt-PT': 'Nesta leitura, o Dao fica oculto.',
            'pt-BR': 'Esta edição mantém a leitura anterior.',
        }.items():
            with self.subTest(locale=locale):
                self.assertTrue(markers(locale, text))

    def test_only_meaning_is_screened_and_flags_never_approve(self):
        rows = {f'manuscripts/{locale}/chapter-{chapter:02d}.json': {
            'current': {'sha256': '0'*64}, 'document': {
                'number': chapter, 'vernacular': ['Le texte reste clair.'],
                'interpretation': [{'paragraphs': ['Cette édition lit ainsi.']}]}}
            for locale in EDITIONS for chapter in range(1, 82)}
        rows['manuscripts/fr-FR/chapter-01.json']['document']['vernacular'].append('Cette édition lit ainsi.')
        report = scan(rows)
        self.assertEqual(sum(report['chaptersByLocale'].values()), 486)
        self.assertEqual(len(report['findings']), 1)
        self.assertEqual(report['findings'][0]['paragraph'], 2)
        self.assertFalse(report['fullSemanticReviewCompleted'])
        self.assertFalse(report['approvedForRelease'])
