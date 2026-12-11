"""Read-only French chapter 38 Text diagnostics; never create release timings."""
import argparse
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from batch_narration_qa import alignment_follow_up, source_evidence
from french_reflection_pause_ab import detect, THRESHOLDS
from package_reading import file_sha256
from production_preflight import inventory, load_json, within
from segmented_audio_audit import write_json
from verify_listening_pcm_clock import RATE, match_window, pcm


READING = {'locale': 'fr-FR', 'chapter': 38, 'mode': 'original'}


def one(rows):
    (row,) = [row for row in rows if all(row.get(k) == v for k, v in READING.items())]
    return row


def checked_preview(stage, pins, script):
    plan_path, receipt_path = (stage/name for name in ('preview-plan.json', 'cloudflare-receipt.json'))
    plan, receipt = map(load_json, (plan_path, receipt_path))
    selected = one(plan['readings'])
    if plan['kind'] != 'private-listening-qa-only' or receipt['kind'] != 'private-listening-qa-transport' \
            or plan['readyForAppStore'] is not False or receipt['readyForAppStore'] is not False \
            or receipt['bucket'] != 'changdao-narration-qa' \
            or any(pins[k] != selected['source'][k] for k in ('wav', 'metadata', 'transcript')) \
            or selected['scriptSHA256'] != script['scriptSHA256']:
        raise ValueError('Private preview is not the current spoken reading')
    files = {}
    for role in ('audio', 'timeline'):
        asset = selected[role]
        (readback,) = [row for row in receipt['objects'] if row['path'] == asset['path']]
        path = within(stage/asset['path'], [stage], role)
        if (readback['rangeReadback'], readback['unauthorized'], readback['sha256'], readback['bytes']) != (
                206, 404, asset['sha256'], asset['bytes']) or (file_sha256(path), path.stat().st_size) != (
                asset['sha256'], asset['bytes']):
            raise ValueError('Private file does not match its readback')
        files[role] = path
    cues = load_json(files['timeline'])
    if cues['scriptSHA256'] != script['scriptSHA256'] or cues['duration'] != selected['duration'] \
            or [row['text'] for row in cues['segments']] != script['segments']:
        raise ValueError('The preview cue text or duration does not match')
    return selected, files


def timing_findings(wav, cues, findings):
    quiet = {db: detect(wav, cues['duration'], db) for db in THRESHOLDS}
    result = []
    for row in findings:
        if row['reading'] != READING:
            continue
        start, end = row['segmentSwitchSeconds'], row['quietEndsSeconds']
        word = cues['segments'][row['segment']-1]['words'][0]
        if word['start'] != start:
            raise ValueError('Replay is inconsistent with the given cue')
        windows = [[hi for lo, hi in quiet[db] if lo <= start < hi] for db in THRESHOLDS]
        ends = [w[0] if len(w) == 1 else None for w in windows]
        lead = end-row['firstHighlightSeconds']
        remaining = word['end']-end
        if lead < .18:
            decision = 'below-lead-review-threshold'
        elif None in ends or max(ends)-min(ends) > .025 or abs(ends[1]-end) > .005:
            decision = 'raw-boundary-uncertain'
        elif remaining < .12:
            decision = 'insufficient-word-window-for-an-isolated-edit'
        else:
            decision = 'eligible-for-separate-ab-review'
        result.append({'segment': row['segment'], 'word': row['word'], 'cueStart': start,
                       'leadSeconds': lead, 'quietEnd': end, 'remainingWordSeconds': remaining,
                       'rawQuietEnds': ends, 'decision': decision})
    return sorted(result, key=lambda r: r['cueStart'])


def stage_packet(storage, preview, technical, core_map, book, scan_path, replay_path, output):
    current = inventory(book, core_map, storage)['editions']['fr-FR']
    request = load_json(technical)
    if request.get('kind') != 'narration-technical-qa-input' or request['sourceEditions'] != {'fr-FR': current['editionSHA256']}:
        raise ValueError('Expected the pinned French technical inventory')
    _, paths, metadata, transcript, script, pins = source_evidence(one(request['readings']), one(current['items']), storage)
    selected, files = checked_preview(preview, pins, script)
    scan, replay = map(load_json, (scan_path, replay_path))
    if scan['releaseApproved'] is not False or replay['releaseApproved'] is not False \
            or scan['planSHA256'] != file_sha256(preview/'preview-plan.json') \
            or scan['receiptSHA256'] != file_sha256(preview/'cloudflare-receipt.json') \
            or replay['scanSHA256'] != file_sha256(scan_path):
        raise ValueError('Replay must identify the same private data')
    timing = timing_findings(paths['audio'], load_json(files['timeline']), replay['findings'])
    (lexical,) = alignment_follow_up(metadata, transcript)
    if lexical['sourceChunk'] != 3:
        raise ValueError('The flagged speech chunk is not the expected closing passage')
    first, last = transcript['chunks'][lexical['sourceChunk']]['sourceFrames']
    with wave.open(str(paths['audio']), 'rb') as src:
        src.setpos(first)
        params = src.getparams()
        clip = src.readframes(last-first)
        if len(clip) != (last-first)*2:
            raise ValueError('Missing source clip frames')
    a, b = pcm(paths['audio']), pcm(files['audio'])
    windows = []
    for chunk in transcript['chunks']:
        for proportion in (.2, .5, .8):
            focus = chunk['timeOffset'] + proportion*chunk['duration']
            try:
                match = match_window(a, b, focus)
            except ValueError as exc:
                match = {'unresolved': str(exc)}
            windows.append({'chunk': chunk['index'], 'focus': focus, **match})
    packet = {'kind': 'private-french-ch38-text-diagnostic', 'reading': READING, 'source': pins,
              'editionSHA256': current['editionSHA256'], 'scriptSHA256': selected['scriptSHA256'],
              'audioSHA256': selected['audio']['sha256'], 'cueSHA256': selected['timeline']['sha256'],
              'clockSampleRate': RATE, 'clockWindows': windows, 'lexicalFlag': lexical,
              'lexicalClipFrames': [first, last], 'timingFindings': timing,
              'lexicalClipPCM_SHA256': sha256(clip).hexdigest(),
              'confirmedMisread': None, 'cueChanged': False, 'productionApproval': False}
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with TemporaryDirectory(prefix='.ch38-review-', dir=output.parent) as scratch:
        draft = Path(scratch)/'packet'
        draft.mkdir(mode=0o700)
        with wave.open(str(draft/'closing-passage.wav'), 'wb') as file:
            file.setparams(params)
            file.writeframes(clip)
        write_json(draft/'review.json', packet)
        spots = ''.join(f'<li><button type="button" data-start="{r["cueStart"]-1.4:.2f}">'
                        f'{r["cueStart"]:.2f} s · {escape(r["word"])}</button>'
                        f' 高亮较低声段结束早约 {r["leadSeconds"]*1000:.0f} ms</li>'
                        for r in timing if r['leadSeconds'] >= .18)
        (draft/'index.html').write_text('<!doctype html><html lang="zh-Hans"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>法语第 38 章 · 原文试听</title><style>body{max-width:49rem;margin:2rem auto;padding:0 1rem;'
            'font:17px/1.6 system-ui}audio{width:100%}li{margin:.6rem 0}</style>'
            '<h1>法语第 38 章 · 原文试听</h1><h2>一、核听词句（原始 WAV）</h2>'
            '<p>61.86 秒起的末段。留意 « d’avance est la fleur »、« au fruit »。不能只凭转写判定误读。</p>'
            '<audio controls preload="none" src="closing-passage.wav"></audio>'
            f'<p>{escape(lexical["expected"])}</p><details><summary>转写对照</summary>'
            f'<p>{escape(lexical["recognized"])}</p></details><h2>二、核查高亮位置（原 QA AAC）</h2>'
            '<p>低声区可能是停顿，也可能包含轻声辅音；这些点未更换时间轴。</p>'
            f'<audio id="long" controls preload="metadata" src="{escape(os.path.relpath(files["audio"], output), quote=True)}"></audio>'
            f'<ul>{spots}</ul><script>for(const b of document.querySelectorAll("[data-start]"))'
            'b.onclick=()=>{const a=document.getElementById("long");a.currentTime=Number(b.dataset.start);a.play();};</script>',
            encoding='utf-8')
        draft.rename(output)
    return packet


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('storage', 'preview', 'technical', 'core-map', 'book', 'scan', 'replay', 'output'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    mount = Path('/Volumes/local')
    if not mount.is_mount():
        raise ValueError('Mounted NAS required')
    root = within(args.storage, [mount], 'private workspace')
    selected = [within(getattr(args, f), [root], f) for f in ('preview', 'technical', 'core_map', 'scan', 'replay', 'output')]
    preview, technical, core, scan, replay, output = selected
    if output.is_relative_to(preview):
        raise ValueError('Write diagnostics outside the private media stage')
    result = stage_packet(root, preview, technical, core, args.book, scan, replay, output)
    print(json.dumps({'clockWindows': len(result['clockWindows']), 'timingFindings': len(result['timingFindings']),
                      'productionApproval': False}))
