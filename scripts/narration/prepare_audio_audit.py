#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import subprocess


def build_request(jobs, mount, title_prefix='Chang Dao audition', expected_count=12,
                  asr_provider='changdao-narration-audit-v2', kind='asr',
                  clean_control=None, degraded_control=None):
    if kind not in ('asr', 'quality') or not title_prefix.strip() or expected_count < 1:
        raise ValueError('Supply an audit kind, exact title prefix, and positive expected count')
    selected = [job for job in jobs if job.get('title', '').startswith(title_prefix + ' ·')]
    if len(selected) != expected_count or any(job.get('status') != 'completed' for job in selected):
        raise ValueError(f'All {expected_count} selected auditions must complete first')
    mount = Path(mount).resolve()
    assets, samples = {}, []
    for index, job in enumerate(selected):
        path = Path(job.get('output') or '').resolve()
        metadata = path.with_suffix('.narration.json')
        if not path.is_file() or not path.is_relative_to(mount) or not metadata.is_file():
            raise ValueError('Each sample requires an existing NAS WAV and narration sidecar')
        if not metadata.resolve().is_relative_to(mount):
            raise ValueError('Narration sidecars must stay on the NAS')
        key = f'sample{index:02d}'
        assets[key] = str(path)
        assets[key + '_metadata'] = str(metadata.resolve())
        samples.append({'asset': key, 'id': key})
    if kind == 'quality':
        if len(samples) + 2 > 24:
            raise ValueError('Quality screening accepts at most 22 samples plus calibration controls')
        for role, source in (('clean', clean_control), ('degraded', degraded_control)):
            path = Path(source).resolve() if source is not None else None
            if path is None or not path.is_file() or not path.is_relative_to(mount):
                raise ValueError('Quality screening requires both existing NAS control recordings')
            assets[role] = str(path)
            samples.append({'asset': role, 'id': role, 'control': role})
    return {'schema_version': 1,
            'provider': 'changdao-narration-mos-v1' if kind == 'quality' else asr_provider,
            'profile': 'default', 'assets': assets, 'payload': {'samples': samples}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mount", type=Path, required=True)
    parser.add_argument("--kind", choices=("asr", "quality"), default="asr")
    parser.add_argument("--clean-control", type=Path)
    parser.add_argument("--degraded-control", type=Path)
    parser.add_argument("--title-prefix", default='Chang Dao audition')
    parser.add_argument("--expected-count", type=int, default=12)
    parser.add_argument("--asr-provider", default='changdao-narration-audit-v2')
    args = parser.parse_args()
    if not os.path.ismount(args.mount) or args.mount.resolve() not in args.output.resolve().parents:
        raise SystemExit("Mounted NAS output required")
    status = json.loads(subprocess.check_output([str(args.queue), "status"]))
    request = build_request(status['jobs'], args.mount, args.title_prefix, args.expected_count,
                            args.asr_provider, args.kind, args.clean_control, args.degraded_control)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(json.dumps(request, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({'request': str(args.output), 'samples': len(request['payload']['samples']),
                      'kind': args.kind}))


if __name__ == "__main__":
    main()
