import copy
import json
from pathlib import Path
import tempfile
import unittest

from validate_metadata import load_json, validate_draft


LOCALES = {'en-US': 'en-US', 'en-GB': 'en-US', 'de-DE': 'de-DE',
           'fr-FR': 'fr-FR', 'es-ES': 'es-ES', 'it': 'it-IT',
           'pt-PT': 'pt-PT', 'pt-BR': 'pt-BR'}


def fixture():
    return {
        'schemaVersion': 1, 'status': 'draft-not-for-upload',
        'appID': '6801332005', 'bundleID': 'com.rockhammerlabs.daodejing',
        'iapID': 'com.rockhammerlabs.daodejing.fullaccess',
        'publishApproved': False, 'changeLiveStore': False, 'changeLivePrice': False,
        'commercialContract': {'freeCanonicalChapterIDs': 5, 'trialSharedAcrossEditions': True,
                               'onePermanentUnlockForAllEditions': True,
                               'futureUSUnlockPrice': '5.99',
                               'priceOnlyAfterPublicMultilingualRelease': True,
                               'excludeMainlandChina': True},
        'readerEditions': ['en-US', 'de-DE', 'fr-FR', 'es-ES', 'it-IT', 'pt-PT', 'pt-BR'],
        'languageCount': 6,
        'requiredAcceptance': ['complete-content', 'native-prose', 'approved-narration',
                               'word-cues', 'device-download-playback', 'localized-screenshots',
                               'purchase-and-restore', 'support-privacy-pages', 'store-name-availability'],
        'localizations': [
            {'storeLocale': store, 'readerLocale': reader,
             'name': 'Tao Te Ching: Chang Dao', 'subtitle': 'Read, listen and reflect',
             'promotionalText': 'Read a chapter, then follow its ideas in the reflection.',
             'description': 'Read any five chapters free. One purchase unlocks the full book.',
             'whatsNew': 'More reading editions and downloaded narration.',
             'keywords': 'laozi,philosophy,audiobook',
             'iapDisplayName': 'Unlock the full book',
             'iapDescription': 'All chapters and audio in every edition.',
             'nativeEditorialApproved': False, 'screenshotReviewApproved': False,
             'screenshots': [{'id': key, 'headline': 'Read a chapter', 'body': 'Follow the text.',
                              'captureStatus': 'not-captured'}
                             for key in ('reading', 'reflection', 'follow-audio', 'offline',
                                         'bookmarks', 'five-free')]}
            for store, reader in LOCALES.items()]
    }


class MetadataDraftTests(unittest.TestCase):
    def assertIssue(self, value, code):
        result = validate_draft(value)
        self.assertFalse(result['validDraft'])
        self.assertIn(code, [item['code'] for item in result['issues']])
        self.assertIs(result['uploadAllowed'], False)

    def test_eight_store_localizations_cover_seven_editions_in_six_languages(self):
        result = validate_draft(fixture())
        self.assertTrue(result['validDraft'], result)
        self.assertEqual(result['storeLocalizations'], 8)
        self.assertEqual(result['readerEditions'], 7)
        self.assertEqual(result['languages'], 6)
        self.assertIs(result['uploadAllowed'], False)

    def test_real_draft_matches_the_mechanical_contract(self):
        path = Path(__file__).resolve().parents[2] / 'store/drafts/changdao-multilingual-v1.json'
        self.assertTrue(validate_draft(load_json(path))['validDraft'])

    def french_draft(self):
        path = Path(__file__).resolve().parents[2] / 'store/drafts/changdao-french-first-v1.json'
        return load_json(path)

    def test_french_first_uses_two_localizations_and_cannot_be_used_as_a_general_draft(self):
        draft = self.french_draft()
        result = validate_draft(draft, 'french-first')
        self.assertTrue(result['validDraft'], result)
        self.assertEqual((result['releaseScope'], result['storeLocalizations'], result['readerEditions']),
                         ('french-first', 2, 2))
        self.assertIs(result['uploadAllowed'], False)
        for other, expected in ((draft, 'all-regions'), (fixture(), 'french-first')):
            invalid = validate_draft(other, expected)
            self.assertFalse(invalid['validDraft'])
            self.assertIn('release-scope', [issue['code'] for issue in invalid['issues']])

    def test_french_first_rejects_other_locale_rows_and_claims(self):
        draft = self.french_draft()
        draft['localizations'].append(copy.deepcopy(fixture()['localizations'][2]))
        self.assertIssue(draft, 'locale-coverage')
        draft = self.french_draft()
        draft['localizations'][1]['whatsNew'] = 'Le texte est disponible en allemand.'
        draft['localizations'][0]['screenshots'][0]['body'] = 'Also available in Portuguese.'
        invalid = validate_draft(draft, 'french-first')
        self.assertEqual([issue['code'] for issue in invalid['issues']], ['language-claim', 'language-claim'])

    def test_french_first_does_not_change_the_existing_purchase_metadata(self):
        draft = self.french_draft()
        draft['updateExistingIAPMetadata'] = True
        self.assertIssue(draft, 'iap-scope')

    def test_missing_and_repeated_store_locales_are_rejected(self):
        for change in ('missing', 'repeat'):
            value = fixture()
            if change == 'missing':
                value['localizations'].pop()
            else:
                value['localizations'][-1] = copy.deepcopy(value['localizations'][0])
            self.assertIssue(value, 'locale-coverage')

    def test_italian_store_locale_does_not_silently_become_reader_locale(self):
        value = fixture()
        value['localizations'][5]['storeLocale'] = 'it-IT'
        self.assertIssue(value, 'locale-coverage')

    def test_english_uk_metadata_keeps_the_existing_english_reader(self):
        value = fixture()
        value['localizations'][1]['readerLocale'] = 'en-GB'
        self.assertIssue(value, 'reader-locale')

    def test_keywords_are_bounded_in_utf8_bytes_not_only_characters(self):
        value = fixture()
        value['localizations'][0]['keywords'] = 'é' * 51
        self.assertLess(len(value['localizations'][0]['keywords']), 100)
        self.assertIssue(value, 'keywords-bytes')

    def test_keyword_terms_are_nonempty_and_more_than_two_characters(self):
        for keywords in ('laozi,,philosophy', 'ab,philosophy', 'laozi, philosophy'):
            value = fixture()
            value['localizations'][0]['keywords'] = keywords
            self.assertIssue(value, 'keywords-format')

    def test_keyword_duplicates_are_case_insensitive(self):
        value = fixture()
        value['localizations'][0]['keywords'] = 'laozi,LAOZI'
        self.assertIssue(value, 'keywords-duplicate')

    def test_keywords_do_not_repeat_name_or_company_words(self):
        for keyword in ('chang', 'rockhammer'):
            value = fixture()
            value['localizations'][0]['keywords'] = keyword + ',philosophy'
            self.assertIssue(value, 'keywords-name-duplicate')

    def test_each_apple_field_limit_is_enforced(self):
        for field, limit in (('name', 30), ('subtitle', 30), ('promotionalText', 170),
                             ('description', 4000), ('whatsNew', 4000),
                             ('iapDisplayName', 30), ('iapDescription', 45)):
            value = fixture()
            value['localizations'][0][field] = 'x' * (limit + 1)
            self.assertIssue(value, 'field-length')

    def test_non_bmp_characters_use_conservative_utf16_limits(self):
        value = fixture()
        value['localizations'][0]['subtitle'] = '\U0001f600' * 16
        self.assertIssue(value, 'field-length')

    def test_public_copy_requires_nfc_and_no_hidden_controls(self):
        for text, code in (('Cafe\u0301', 'unicode-nfc'), ('Read\u202etext', 'control-character'),
                           ('Read\x00text', 'control-character')):
            value = fixture()
            value['localizations'][0]['description'] = text
            self.assertIssue(value, code)

    def test_markup_and_placeholder_copy_are_rejected(self):
        for text, code in (('<b>Read</b>', 'plain-text'), ('TODO: title', 'placeholder')):
            value = fixture()
            value['localizations'][0]['description'] = text
            self.assertIssue(value, code)

    def test_humanizer_dash_constraint_applies_to_all_public_fields(self):
        value = fixture()
        value['localizations'][0]['screenshots'][0]['body'] = 'Read\u2014then listen.'
        self.assertIssue(value, 'editorial-dash')

    def test_hardcoded_price_is_not_allowed_in_localized_marketing_copy(self):
        for text in ('$5.99 unlock', 'Unlock for 5,99 EUR'):
            value = fixture()
            value['localizations'][0]['description'] = text
            self.assertIssue(value, 'hardcoded-price')

    def test_unknown_localized_keys_do_not_hide_a_typo(self):
        value = fixture()
        value['localizations'][0]['promtionalText'] = 'Read'
        self.assertIssue(value, 'unknown-field')

    def test_screenshot_plan_requires_all_six_distinct_states(self):
        value = fixture()
        value['localizations'][0]['screenshots'][2]['id'] = 'reading'
        self.assertIssue(value, 'screenshot-states')

    def test_copy_lint_cannot_claim_real_screenshot_or_native_acceptance(self):
        for field in ('nativeEditorialApproved', 'screenshotReviewApproved'):
            value = fixture()
            value['localizations'][0][field] = True
            self.assertIssue(value, 'draft-approval')

    def test_draft_cannot_authorize_upload_or_change_live_price(self):
        for field in ('publishApproved', 'changeLiveStore', 'changeLivePrice'):
            value = fixture()
            value[field] = True
            self.assertIssue(value, 'draft-only')

    def test_product_contract_is_not_replaced_by_a_language_upsell(self):
        for field, wrong in (('freeCanonicalChapterIDs', 6), ('trialSharedAcrossEditions', False),
                             ('onePermanentUnlockForAllEditions', False),
                             ('priceOnlyAfterPublicMultilingualRelease', False),
                             ('excludeMainlandChina', False)):
            value = fixture()
            value['commercialContract'][field] = wrong
            self.assertIssue(value, 'commercial-contract')

    def test_existing_iap_identity_is_preserved(self):
        value = fixture()
        value['iapID'] += '.german'
        self.assertIssue(value, 'app-identity')

    def test_commercial_flags_must_be_json_booleans_not_truthy_numbers(self):
        for field in ('trialSharedAcrossEditions', 'onePermanentUnlockForAllEditions',
                      'priceOnlyAfterPublicMultilingualRelease', 'excludeMainlandChina'):
            value = fixture()
            value['commercialContract'][field] = 1
            self.assertIssue(value, 'commercial-contract')

    def test_seven_editions_are_not_advertised_as_seven_languages(self):
        value = fixture()
        value['languageCount'] = 7
        self.assertIssue(value, 'edition-coverage')

    def test_missing_acceptance_gate_cannot_look_like_completion(self):
        value = fixture()
        value['requiredAcceptance'].remove('approved-narration')
        self.assertIssue(value, 'acceptance-gates')

    def test_non_object_and_invalid_field_types_return_issues(self):
        self.assertIssue([], 'schema')
        value = fixture()
        value['localizations'][0]['description'] = None
        self.assertIssue(value, 'field-type')

    def test_json_loader_refuses_duplicate_keys_and_nonfinite_values(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'invalid.json'
            for data in ('{"status":1,"status":2}', '{"value":NaN}'):
                path.write_text(data)
                with self.assertRaises(ValueError):
                    load_json(path)


if __name__ == '__main__':
    unittest.main()
