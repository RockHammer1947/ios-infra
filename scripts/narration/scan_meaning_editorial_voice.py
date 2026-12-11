"""Flag edition/translation language inside Meaning; never assign approvals."""

import argparse
from collections import Counter
from pathlib import Path
import re

from localize_content import EDITIONS
from package_reading import file_sha256
from production_preflight import core_rows, within
from segmented_audio_audit import write_json


RULES = {
    'de-DE': r'(?:diese[rsmn]?|unsere) (?:ausgabe|übersetzung|lesart)|wir (?:lesen|übersetzen)|(?:hier|wörtlich) (?:ist|heißt|bedeutet|meint) .{1,100}(?:übersetz|lesart)|im (?:original|chinesischen|wortlaut)|die ausgabe folgt',
    'fr-FR': r'(?:cette|notre) (?:édition|traduction|lecture)|nous (?:lisons|traduisons)|(?:dans|selon) (?:le texte|la version) (?:chinois|ancien|de wang)|littéralement|l[’\']édition garde',
    'es-ES': r'(?:esta|nuestra) (?:edición|traducción|lectura)|(?:leemos|traducimos) aquí|(?:en|según) el (?:original|texto chino)|literalmente',
    'it-IT': r'(?:questa|la nostra) (?:edizione|traduzione|lettura)|(?:leggiamo|traduciamo) qui|(?:nell[’\']originale|nel testo cinese)|letteralmente',
    'pt-BR': r'(?:esta|nesta|nossa) (?:edição|tradução|leitura)|(?:lemos|traduzimos) aqui|no (?:original|texto chinês)|literalmente',
    'pt-PT': r'(?:esta|nesta|nossa) (?:edição|tradução|leitura)|(?:lemos|traduzimos) aqui|no (?:original|texto chinês)|literalmente',
}


def markers(locale, text):
    return [match.group() for match in re.finditer(RULES[locale], text, re.IGNORECASE)]


def scan(rows):
    chapters, paragraphs, matches, findings = Counter(), Counter(), Counter(), []
    for locale in sorted(EDITIONS):
        for chapter in range(1, 82):
            file = rows[f'manuscripts/{locale}/chapter-{chapter:02d}.json']
            doc = file['document']
            if doc['number'] != chapter or not isinstance(doc['vernacular'], list) or not doc['vernacular']:
                raise ValueError('Meaning inventory has incorrect chapter structure')
            chapters[locale] += 1
            for index, text in enumerate(doc['vernacular']):
                paragraphs[locale] += 1
                hit = markers(locale, text)
                if hit:
                    matches[locale] += 1
                    findings.append({'locale': locale, 'chapter': chapter, 'paragraph': index + 1,
                                     'markers': hit, 'text': text, 'manuscriptSHA256': file['current']['sha256']})
    return {'schemaVersion': 1, 'kind': 'meaning-editorial-voice-keyword-screen',
            'chaptersByLocale': dict(chapters), 'paragraphsByLocale': dict(paragraphs),
            'flaggedParagraphsByLocale': dict(matches), 'findings': findings,
            'fullSemanticReviewCompleted': False, 'approvedForRelease': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('root', 'core-map', 'output'):
        parser.add_argument('--'+field, required=True, type=Path)
    args = parser.parse_args()
    if not Path('/Volumes/local').is_mount():
        raise ValueError('Mounted NAS required')
    root = within(args.root, ['/Volumes/local'], 'project root')
    core, output = (within(p, [root], 'editorial evidence') for p in (args.core_map, args.output))
    if output.exists():
        raise ValueError('Choose a fresh output path')
    report = scan(core_rows(core, root))
    report['coreMapSHA256'] = file_sha256(core)
    write_json(output, report)
    print(f"Scanned {sum(report['chaptersByLocale'].values())} chapters, "
          f"{sum(report['paragraphsByLocale'].values())} Meaning paragraphs; {len(report['findings'])} flags")


if __name__ == '__main__':
    main()
