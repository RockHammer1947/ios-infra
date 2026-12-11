#!/usr/bin/env python3
"""Lint isolated App Store drafts. Passing never authorizes upload or proves acceptance."""
import argparse
import json
import os
from pathlib import Path
import re
import unicodedata


STORE_TO_READER = {'en-US': 'en-US', 'en-GB': 'en-US', 'de-DE': 'de-DE',
                   'fr-FR': 'fr-FR', 'es-ES': 'es-ES', 'it': 'it-IT',
                   'pt-PT': 'pt-PT', 'pt-BR': 'pt-BR'}
EDITIONS = ['en-US', 'de-DE', 'fr-FR', 'es-ES', 'it-IT', 'pt-PT', 'pt-BR']
FRENCH_FIRST_LOCALES = {'en-US': 'en-US', 'fr-FR': 'fr-FR'}
FRENCH_FIRST_EDITIONS = list(FRENCH_FIRST_LOCALES)
OUT_OF_SCOPE_LANGUAGE = re.compile(
    r'\b(?:german|spanish|italian|portuguese|chinese|allemand(?:e?s?)?|espagnol(?:e?s?)?|'
    r'italien(?:ne?s?)?|portugais(?:e?s?)?|chinois(?:e?s?)?|deutsch|español|italiano|português)\b', re.I)
STATES = ['reading', 'reflection', 'follow-audio', 'offline', 'bookmarks', 'five-free']
GATES = ['complete-content', 'native-prose', 'approved-narration', 'word-cues',
         'device-download-playback', 'localized-screenshots', 'purchase-and-restore',
         'support-privacy-pages', 'store-name-availability']
CONTRACT = {'freeCanonicalChapterIDs': 5, 'trialSharedAcrossEditions': True,
            'onePermanentUnlockForAllEditions': True, 'futureUSUnlockPrice': '5.99',
            'priceOnlyAfterPublicMultilingualRelease': True, 'excludeMainlandChina': True}
LIMITS = {'name': 30, 'subtitle': 30, 'promotionalText': 170, 'description': 4000,
          'whatsNew': 4000, 'keywords': 100, 'iapDisplayName': 30, 'iapDescription': 45}
ROW_KEYS = set(LIMITS) | {'storeLocale', 'readerLocale', 'nativeEditorialApproved',
                               'screenshotReviewApproved', 'screenshots'}
PRICE = re.compile(r'[$€£¥₹]|\b(?:USD|EUR|GBP|BRL)\b|\b\d+[.,]\d{2}\b', re.I)
PLACEHOLDER = re.compile(r'\b(?:TODO|TBD|PLACEHOLDER|lorem ipsum)\b|[{}]', re.I)


def load_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result

    def constant(value):
        raise ValueError('Non-finite JSON number: ' + value)

    return json.loads(Path(path).read_bytes(), object_pairs_hook=pairs, parse_constant=constant)


def validate_draft(bundle, expected_scope=None):
    issues, metrics = [], []

    def issue(code, path, message):
        issues.append({'code': code, 'path': path, 'message': message})

    def public_text(text, path, limit, multiline=False, minimum=1, byte_limit=False):
        if not isinstance(text, str):
            issue('field-type', path, 'A nonempty plain-text string is required')
            return None
        try:
            utf8, utf16 = len(text.encode('utf-8')), len(text.encode('utf-16-le')) // 2
        except UnicodeError:
            issue('unicode-invalid', path, 'Invalid Unicode scalar value')
            return None
        sizes = {'characters': len(text), 'utf8Bytes': utf8, 'utf16Units': utf16}
        if len(text.strip()) < minimum or text != text.strip() or (not byte_limit and utf16 > limit):
            issue('field-length', path, 'Empty, untrimmed or over the conservative UTF-16 field limit')
        if byte_limit and utf8 > limit:
            issue('keywords-bytes', path, 'Keywords exceed the 100-byte Connect reference limit')
        if unicodedata.normalize('NFC', text) != text:
            issue('unicode-nfc', path, 'Normalize source copy to NFC before review')
        if any(unicodedata.category(char) in ('Cc', 'Cf') and not (multiline and char == '\n')
               for char in text):
            issue('control-character', path, 'Hidden controls and unsupported line breaks are not copy')
        if re.search(r'<[^>]*>', text):
            issue('plain-text', path, 'HTML markup is not supported')
        if PLACEHOLDER.search(text):
            issue('placeholder', path, 'Unfinished drafting placeholder')
        if '\u2014' in text or '\u2013' in text:
            issue('editorial-dash', path, 'The selected editorial pass removes em and en dashes')
        if PRICE.search(text):
            issue('hardcoded-price', path, 'Do not embed a regional or future price in marketing copy')
        return sizes

    if not isinstance(bundle, dict):
        return {'validDraft': False, 'uploadAllowed': False,
                'issues': [{'code': 'schema', 'path': '$', 'message': 'Expected a JSON object'}]}
    if type(bundle.get('schemaVersion')) is not int or bundle['schemaVersion'] != 1:
        issue('schema', 'schemaVersion', 'Unsupported draft schema')
    if bundle.get('status') != 'draft-not-for-upload' or any(
            bundle.get(field) is not False for field in ('publishApproved', 'changeLiveStore', 'changeLivePrice')):
        issue('draft-only', '$', 'This tool only lints explicitly unpublished drafts')
    scope = bundle.get('releaseScope', 'all-regions')
    if scope not in ('all-regions', 'french-first') or (expected_scope is not None and scope != expected_scope):
        issue('release-scope', 'releaseScope', 'Check the intended iOS release scope, not just the draft filename')
    french_first = scope == 'french-first'
    planned_locales = FRENCH_FIRST_LOCALES if french_first else STORE_TO_READER
    if french_first and bundle.get('updateExistingIAPMetadata') is not False:
        issue('iap-scope', 'updateExistingIAPMetadata', 'Keep existing product metadata unchanged in this draft')
    for field, expected in (('appID', '6801332005'), ('bundleID', 'com.rockhammerlabs.daodejing'),
                             ('iapID', 'com.rockhammerlabs.daodejing.fullaccess')):
        if bundle.get(field) != expected:
            issue('app-identity', field, 'Retain the existing Chang Dao identity and permanent product')
    contract = bundle.get('commercialContract')
    if not isinstance(contract, dict) or contract != CONTRACT \
            or type(contract.get('freeCanonicalChapterIDs')) is not int \
            or any(type(contract.get(field)) is not type(expected) for field, expected in CONTRACT.items()):
        issue('commercial-contract', 'commercialContract', 'The approved shared allowance, unlock and price timing must not change')
    editions = bundle.get('readerEditions')
    if editions != (FRENCH_FIRST_EDITIONS if french_first else EDITIONS) \
            or type(bundle.get('languageCount')) is not int or bundle['languageCount'] != (2 if french_first else 6):
        issue('edition-coverage', 'readerEditions', 'Use exactly the reader editions for the chosen release scope')
    gates = bundle.get('requiredAcceptance')
    if not isinstance(gates, list) or len(gates) != len(GATES) or set(map(str, gates)) != set(GATES):
        issue('acceptance-gates', 'requiredAcceptance', 'Copy lint does not replace the nine real acceptance gates')
    rows = bundle.get('localizations')
    if not isinstance(rows, list):
        issue('locale-coverage', 'localizations', 'Expected all planned App Store localizations for this scope')
        rows = []
    locales = [row.get('storeLocale') if isinstance(row, dict) else None for row in rows]
    if len(locales) != len(planned_locales) or sorted(map(str, locales)) != sorted(planned_locales):
        issue('locale-coverage', 'localizations', 'Store locales must be distinct and cover the planned markets')
    for index, row in enumerate(rows[:16]):
        path = f'localizations[{index}]'
        if not isinstance(row, dict):
            issue('schema', path, 'Expected a localization object')
            continue
        for field in row.keys() - ROW_KEYS:
            issue('unknown-field', path + '.' + field, 'Unexpected localized field; check spelling')
        store = row.get('storeLocale')
        if not isinstance(store, str) or store not in planned_locales or planned_locales[store] != row.get('readerLocale'):
            issue('reader-locale', path, 'App Store locale and reader edition have separate identifiers')
        if any(row.get(field) is not False for field in ('nativeEditorialApproved', 'screenshotReviewApproved')):
            issue('draft-approval', path, 'A linted draft cannot assert native or screenshot acceptance')
        sizes = {}
        for field, limit in LIMITS.items():
            sizes[field] = public_text(row.get(field), path + '.' + field, limit,
                                       multiline=field in ('description', 'whatsNew'),
                                       minimum=2 if field in ('name', 'iapDisplayName') else 1,
                                       byte_limit=field == 'keywords')
            if french_first and isinstance(row.get(field), str) and OUT_OF_SCOPE_LANGUAGE.search(row[field]):
                issue('language-claim', path + '.' + field, 'Extra-language wording requires separate review')
        keywords = row.get('keywords')
        if isinstance(keywords, str):
            terms = keywords.split(',')
            if any(len(term) <= 2 or term != term.strip() for term in terms):
                issue('keywords-format', path + '.keywords', 'Use comma-separated terms longer than two characters without edge spaces')
            folded = [term.casefold() for term in terms]
            if len(set(folded)) != len(folded):
                issue('keywords-duplicate', path + '.keywords', 'Do not spend bytes on duplicate terms')
            name = row.get('name', '')
            forbidden = set(re.findall(r'[^\W_]+', (name if isinstance(name, str) else '').casefold()))
            forbidden.update(('rockhammer', 'labs'))
            if any(forbidden.intersection(re.findall(r'[^\W_]+', term.casefold())) for term in terms):
                issue('keywords-name-duplicate', path + '.keywords', 'Do not repeat app-name or company terms')
        shots = row.get('screenshots')
        ids = [shot.get('id') if isinstance(shot, dict) else None for shot in shots] if isinstance(shots, list) else []
        if ids != STATES:
            issue('screenshot-states', path + '.screenshots', 'Keep the six ordered, distinct real-app capture states')
        if isinstance(shots, list):
            for offset, shot in enumerate(shots[:10]):
                location = f'{path}.screenshots[{offset}]'
                if not isinstance(shot, dict) or set(shot) != {'id', 'headline', 'body', 'captureStatus'}:
                    issue('screenshot-states', location, 'Malformed planned screenshot copy')
                    continue
                public_text(shot['headline'], location + '.headline', 42)
                public_text(shot['body'], location + '.body', 90)
                if french_first and any(isinstance(shot[k], str) and OUT_OF_SCOPE_LANGUAGE.search(shot[k])
                                        for k in ('headline', 'body')):
                    issue('language-claim', location, 'Extra-language wording requires separate review')
                if shot['captureStatus'] != 'not-captured':
                    issue('draft-approval', location, 'This draft has no verified screenshot captures')
        metrics.append({'storeLocale': store, 'readerLocale': row.get('readerLocale'), 'fields': sizes})
    return {'schemaVersion': 1, 'assessment': 'mechanical-draft-lint-only',
            'validDraft': not issues, 'uploadAllowed': False, 'nativeCopyApproved': False,
            'renderedScreenshotFitVerified': False, 'keywordVolumeMeasured': False,
            'storeLocalizations': len(rows), 'readerEditions': len(editions) if isinstance(editions, list) else 0,
            'languages': bundle.get('languageCount'), 'releaseScope': scope, 'issues': issues, 'metrics': metrics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--scope', choices=('all-regions', 'french-first'))
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = validate_draft(load_json(args.input), args.scope)
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if args.report:
        mount = Path('/Volumes/local').resolve()
        if not os.path.ismount(mount) or not args.report.resolve().is_relative_to(mount):
            raise SystemExit('Keep generated reports on the mounted NAS; no local fallback')
        with args.report.open('x', encoding='utf-8') as output:
            output.write(encoded)
    print(encoded, end='')
    raise SystemExit(0 if report['validDraft'] else 1)


if __name__ == '__main__':
    main()
