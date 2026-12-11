#!/usr/bin/env python3
"""Prepare immutable audition inputs on a mounted production share."""

import argparse
import json
import os
from pathlib import Path

from local_tts_runner import validated_payload


def build_batch(texts, voices=('Ryan', 'Aiden'), provider='changdao-narration-qwen-v1',
                title_prefix='Chang Dao audition', texts_asset=None):
    if not isinstance(texts, dict) or not texts:
        raise ValueError('Supply at least one locale and audition text')
    if not voices or len(set(voices)) != len(voices):
        raise ValueError('Supply distinct audition voices')
    if not isinstance(provider, str) or not provider.strip():
        raise ValueError('A registered provider is required')
    if not isinstance(title_prefix, str) or not title_prefix.strip():
        raise ValueError('A distinct title prefix is required')
    defaults = {'provider': provider, 'profile': 'default'}
    if texts_asset is not None:
        defaults['assets'] = {'audition_texts': str(texts_asset)}
    jobs = []
    for locale, text in texts.items():
        for voice in voices:
            payload = {'locale': locale, 'text': text, 'voice': voice, 'seed': 42}
            validated_payload(payload)
            jobs.append({'title': f'{title_prefix} · {locale} · {voice}',
                         'request': {'payload': payload}})
    return {'schema_version': 1, 'defaults': defaults, 'jobs': jobs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mount", type=Path, required=True)
    parser.add_argument("--voices", nargs='+', choices=('Ryan', 'Aiden', 'Serena', 'Vivian'),
                        default=('Ryan', 'Aiden'))
    parser.add_argument("--provider", default='changdao-narration-qwen-v1')
    parser.add_argument("--title-prefix", default='Chang Dao audition')
    parser.add_argument("--texts", type=Path,
                        default=Path(__file__).with_name('audition_texts.json'))
    args = parser.parse_args()
    if not os.path.ismount(args.mount) or args.mount.resolve() not in args.output.resolve().parents:
        raise SystemExit("The NAS must be mounted; no local output fallback")
    texts = json.loads(args.texts.read_text(encoding='utf-8'))
    batch = build_batch(texts, voices=args.voices, provider=args.provider,
                        title_prefix=args.title_prefix, texts_asset=args.texts.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(json.dumps(batch, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"batch": str(args.output), "jobs": len(batch["jobs"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
