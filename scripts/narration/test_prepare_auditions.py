import unittest

from prepare_auditions import build_batch


class PrepareAuditionsTests(unittest.TestCase):
    def setUp(self):
        self.texts = {locale: f'Text for {locale}.' for locale in
                      ('de-DE', 'fr-FR', 'es-ES', 'it-IT', 'pt-PT', 'pt-BR')}

    def test_legacy_defaults_keep_twelve_male_auditions(self):
        batch = build_batch(self.texts)
        self.assertEqual(len(batch['jobs']), 12)
        self.assertEqual(batch['defaults']['provider'], 'changdao-narration-qwen-v1')
        self.assertEqual(batch['jobs'][0]['title'], 'Chang Dao audition · de-DE · Ryan')

    def test_female_expansion_keeps_exact_source_text_and_protected_provider(self):
        batch = build_batch(self.texts, voices=('Serena', 'Vivian'),
                            provider='changdao-narration-qwen-24gib-v2',
                            title_prefix='Chang Dao voice expansion v1',
                            texts_asset='/Volumes/local/test/texts.json')
        self.assertEqual(len(batch['jobs']), 12)
        self.assertEqual(batch['defaults']['provider'], 'changdao-narration-qwen-24gib-v2')
        self.assertEqual(batch['defaults']['assets']['audition_texts'], '/Volumes/local/test/texts.json')
        for job in batch['jobs']:
            payload = job['request']['payload']
            self.assertEqual(payload['text'], self.texts[payload['locale']])
            self.assertIn(payload['voice'], ('Serena', 'Vivian'))
            self.assertTrue(job['title'].startswith('Chang Dao voice expansion v1 ·'))

    def test_rejects_duplicate_or_unknown_voices(self):
        for voices in (('Serena', 'Serena'), ('not-a-voice',), ()):
            with self.subTest(voices=voices), self.assertRaises(ValueError):
                build_batch(self.texts, voices=voices)

    def test_rejects_invalid_locale_and_empty_text(self):
        for texts in ({'unsupported': 'Hello.'}, {'de-DE': ''}, {}):
            with self.subTest(texts=texts), self.assertRaises(ValueError):
                build_batch(texts)


if __name__ == '__main__':
    unittest.main()
