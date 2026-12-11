"""Build an offline review packet for exact draft changes, never a release approval."""

import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path

from package_reading import file_sha256
from production_preflight import book_chapters, core_rows, identity, load_json, within
from segmented_audio_audit import write_json
from stage_editorial_proposals import patch, spoken


LOCALES = {'de-DE': '德语', 'fr-FR': '法语', 'es-ES': '西班牙语', 'it-IT': '意大利语',
           'pt-PT': '葡萄牙葡语', 'pt-BR': '巴西葡语'}
FIELDS = {'original': '正文', 'vernacular': '白话', 'interpretation': '解读小标题'}
CHOICES = {'pending': '待定', 'adopt': '采纳建议', 'retain': '保留原稿', 'revise': '需要再改'}


def get(document, path):
    for key in path:
        document = document[key]
    return document


def packet(chinese, rows, batches, report, pins):
    if (report.get('kind'), report.get('accepted'), report.get('coreMapSHA256')) != (
            'editorial-private-preview-impact-dry-run', False, pins['coreMapSHA256']):
        raise ValueError('Expected the current unapproved Swift reconciliation')
    evidence = [entry['proposalSHA256'] for entry in report['evidence']]
    if evidence != pins['proposalSHA256s']:
        raise ValueError('Reconciliation and proposal inputs differ')
    readings = {(r['locale'], r['chapter'], r['mode']): r for r in report['readings']}
    items, seen = [], set()
    for batch, batch_doc in enumerate(batches, 1):
        for change in batch_doc['patches']:
            proposal, locale, chapter, path = (change[k] for k in ('id', 'locale', 'chapter', 'path'))
            if proposal in seen:
                raise ValueError(f'Duplicate proposal {proposal}')
            seen.add(proposal)
            current = rows[f'manuscripts/{locale}/chapter-{chapter:02d}.json']
            before = current['document']
            after = patch(before, [change])
            old, new = spoken(before, locale), spoken(after, locale)
            modes = [mode for mode in old if old[mode] != new[mode]]
            stale = []
            for mode in old:
                readback = readings[locale, chapter, mode]
                if proposal not in readback['proposalIDs'] or (mode in modes and not readback['spokenTextChanged']):
                    raise ValueError(f'Swift reconciliation omits {proposal} {mode}')
                if mode in modes and readback['privateQA'] == 'old-preview-would-not-match':
                    stale.append(mode)
            base = chinese[chapter]
            if path[0] == 'interpretation':
                section = base['interpretation'][path[1]]
                source = ' '.join([section['heading']] + ([section['quote']] if section.get('quote') else []))
            else:
                source = base['original'][path[1]]
            items.append({'id': proposal, 'batch': batch, 'chapter': chapter, 'locale': locale, 'field': path[0],
                          'localizedTitle': before['title'], 'chineseTitle': base['title'], 'chineseSource': source,
                          'before': get(before, path), 'after': get(after, path), 'spokenModesChanged': modes,
                          'privateQAPreviewsThatWouldBeStale': stale, 'currentManuscriptSHA256': current['current']['sha256']})
    if len(items) != report['proposals'] or seen != {id for r in readings.values() for id in r['proposalIDs']}:
        raise ValueError('Packet and reconciliation cover different proposal IDs')
    result = {'schemaVersion': 1, 'kind': 'editorial-proposal-decision-packet', 'pins': pins, 'items': items}
    return {**result, 'packetSHA256': identity(result)}


def verify_return(packet, response):
    if not isinstance(response, dict) or type(response.get('schemaVersion')) is not int or (
            response.get('kind'), response.get('schemaVersion'), response.get('packetSHA256')) != (
            'editorial-proposal-selections', 1, packet['packetSHA256']):
        raise ValueError('Selection file is not for this exact packet')
    expected, seen, counts = {r['id'] for r in packet['items']}, set(), Counter()
    rows = response.get('selections')
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError('Selection file must include all proposal IDs, including pending')
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Invalid selection row')
        proposal, choice, notes = row.get('id'), row.get('choice'), row.get('notes')
        if (not isinstance(proposal, str) or proposal not in expected or proposal in seen or
                not isinstance(choice, str) or choice not in CHOICES or not isinstance(notes, str)
                or len(notes) > 2000 or (choice == 'revise' and not notes.strip())):
            raise ValueError('Invalid, duplicate or unexplained selection')
        seen.add(proposal)
        counts[choice] += 1
    if seen != expected:
        raise ValueError('Selection file must include all proposal IDs, including pending')
    return {'counts': dict(counts), 'releaseApproval': False, 'changesApplied': False}


def index_packet(packet):
    if (packet.get('kind'), packet.get('schemaVersion')) != ('editorial-proposal-decision-packet', 1):
        raise ValueError('Not an editorial decision packet')
    if identity({k: v for k, v in packet.items() if k != 'packetSHA256'}) != packet.get('packetSHA256'):
        raise ValueError('Editorial packet fingerprint does not match its contents')
    items = {item['id']: item for item in packet['items']}
    if len(items) != len(packet['items']):
        raise ValueError('Duplicate IDs in editorial decision packet')
    return items


def restore_sources(current, older):
    items = index_packet(current)
    sources = {current['packetSHA256']: {'ids': list(items), 'unchanged': list(items)}}
    for old in older:
        old_items = index_packet(old)
        fingerprint = old['packetSHA256']
        if fingerprint in sources:
            raise ValueError('Duplicate trusted editorial packet')
        same_book = old['pins']['chineseBookSHA256'] == current['pins']['chineseBookSHA256']
        sources[fingerprint] = {'ids': list(old_items), 'unchanged': [
            key for key, item in old_items.items() if same_book and item == items.get(key)
        ]}
    return sources


SCRIPT = r"""
const packet = JSON.parse(document.querySelector('#packet').textContent);
const cards = new Map([...document.querySelectorAll('[data-id]')].map(x => [x.dataset.id,x]));
const values = new Set(['pending','adopt','retain','revise']);
const f = id => document.getElementById(id);
const tell = message => f('status').textContent = message;
const blank = row => row.choice === 'pending' && !row.notes.trim();
function choices() {
  return [...cards].map(([id,c]) => ({id,choice:c.querySelector('select').value,notes:c.querySelector('textarea').value}));
}
function batchTargets() {
  if (!f('batch').value) return [];
  return choices().filter(row => {
    const card = cards.get(row.id);
    return !card.hidden && card.dataset.speech === '0' && blank(row);
  });
}
function filter() {
  let visible = 0;
  for (const card of cards.values()) {
    card.hidden = (f('locale').value && f('locale').value !== card.dataset.locale) ||
      (f('batch').value && f('batch').value !== card.dataset.batch) ||
      (f('speech').value && f('speech').value !== card.dataset.speech);
    if (!card.hidden) visible++;
  }
  f('visible').textContent = '显示 ' + visible + ' / ' + cards.size + ' 条；已选择 ' +
    choices().filter(x=>x.choice!=='pending').length + ' 条';
  const count = batchTargets().length;
  f('batch-adopt').disabled = !count;
  f('batch-adopt').textContent = '采纳可见的不改朗读项' + (count ? '（' + count + ' 条）' : '');
}
document.addEventListener('change', filter);
document.addEventListener('input', filter);
f('batch-adopt').addEventListener('click', () => {
  const targets = batchTargets();
  if (!targets.length || !window.confirm('确认将当前批次筛选结果中 ' + targets.length +
      ' 条未选、无备注且不改朗读的建议标为采纳？这只修改本页的选择，仍需导出。')) return;
  for (const row of targets) cards.get(row.id).querySelector('select').value = 'adopt';
  filter();
  tell('已标记 ' + targets.length + ' 条为采纳，尚未导出。');
});
f('save').addEventListener('click', () => {
  const selections = choices();
  const missing = selections.find(r => r.choice === 'revise' && !r.notes.trim());
  if (missing) return tell('请先补写 ' + missing.id + ' 的修改意见。');
  const data = {schemaVersion:1,kind:'editorial-proposal-selections',packetSHA256:packet.packetSHA256,selections};
  const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a'); a.href=url; a.download='changdao-审阅选择.json'; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
  tell('选择已导出。把 JSON 发回即可；未选择的条目仍是待定。');
});
f('restore').addEventListener('change', async event => {
  const file = event.target.files[0];
  event.target.value = '';
  try {
    if (!file) return;
    if (file.size > 1024*1024) throw Error();
    const r=JSON.parse(await file.text());
    const source = typeof r.packetSHA256 === 'string' && Object.hasOwn(packet.sources, r.packetSHA256)
      ? packet.sources[r.packetSHA256] : null;
    if (r.kind !== 'editorial-proposal-selections' || r.schemaVersion !== 1 || !source) throw Error();
    const expected = new Set(source.ids);
    if (!Array.isArray(r.selections) || r.selections.length !== expected.size ||
        r.selections.some(x => !x || !expected.delete(x.id) || !values.has(x.choice) ||
          typeof x.notes !== 'string' || x.notes.length > 2000 ||
          (x.choice === 'revise' && !x.notes.trim()))) throw Error();
    const chosen = r.selections.filter(row => !blank(row));
    const unchanged = new Set(source.unchanged);
    const stale = chosen.filter(row => !unchanged.has(row.id));
    if (stale.length) return tell('原文或提案有变化，未导入。请重新核对：' + stale.map(x => x.id).join('、'));
    const current = new Map(choices().map(row => [row.id,row]));
    const conflict = chosen.filter(row => {
      const active = current.get(row.id);
      return !blank(active) && (active.choice !== row.choice || active.notes !== row.notes);
    });
    if (conflict.length) return tell('以下条目和本页已有选择不同，未导入，请先核对：' + conflict.map(x => x.id).join('、'));
    for (const row of chosen) {
      const c=cards.get(row.id); c.querySelector('select').value=row.choice; c.querySelector('textarea').value=row.notes;
    }
    filter(); tell('已带入 ' + chosen.length + ' 条选择或备注。原文件中的空白项不会覆盖本页。');
  } catch(_) { tell('文件无效，或不是可带入的审阅版本。当前选择未改动。'); }
});
filter();
"""


def page(data, older=()):
    batch_numbers = sorted({row['batch'] for row in data['items']})
    edition = f'第 {batch_numbers[0]}–{batch_numbers[-1]} 批' if len(batch_numbers) > 1 else f'第 {batch_numbers[0]} 批'
    def options(labels):
        return ''.join(f'<option value="{escape(str(v), quote=True)}">{escape(label)}</option>' for v, label in labels.items())

    def card(row):
        changed = bool(row['spokenModesChanged'])
        impact = '会改朗读' if changed else '不改朗读'
        if row['privateQAPreviewsThatWouldBeStale']:
            impact += ' · 当前手机试听只对应旧稿'
        return (f'<details data-id="{escape(row["id"], quote=True)}" data-locale="{row["locale"]}" '
                f'data-batch="{row["batch"]}" data-speech="{int(changed)}">'
                f'<summary>{escape(row["id"])} · 第 {row["chapter"]} 章 · {LOCALES[row["locale"]]} · '
                f'{FIELDS[row["field"]]} <small>{impact}</small></summary>'
                f'<p><strong>中文底本 · {escape(row["chineseTitle"])}</strong><br>{escape(row["chineseSource"])}</p>'
                f'<div class="compare" lang="{row["locale"]}"><div><h3 lang="zh-Hans">现稿</h3>{escape(row["before"])}</div>'
                f'<div><h3 lang="zh-Hans">建议</h3>{escape(row["after"])}</div></div>'
                f'<label>选择 <select>{options(CHOICES)}</select></label> '
                '<label>备注<textarea maxlength="2000" rows="2"></textarea></label></details>')

    payload = json.dumps({'packetSHA256': data['packetSHA256'], 'sources': restore_sources(data, older)},
                         ensure_ascii=True).replace('<', '\\u003c')
    return ('<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">'
            f'<title>《道德经》六语修订审阅 · {edition}</title><style>'
            'body{max-width:68rem;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui;color:#222;background:#faf8f3}'
            'details{padding:.7rem;border-bottom:1px solid #b9b5ac}summary{cursor:pointer}small{color:#655534}'
            '.compare{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin:1rem 0}.compare div{background:white;padding:.8rem}'
            'h3{font-size:1rem;margin:0 0 .4rem}label{display:inline-block;margin:.35rem}textarea{display:block;width:min(26rem,76vw)}'
            'button,select,textarea{font:inherit}@media(max-width:650px){.compare{grid-template-columns:1fr}}</style>'
            f'<h1>《道德经》六语修订审阅</h1><p>{edition}待审。展开一项看完整段落。可只确认一部分；未选条目不视为同意。此页离线运行，不上传、不定稿，也不会触发音频生成。</p>'
            f'<label>地区 <select id="locale"><option value="">全部</option>{options(LOCALES)}</select></label>'
            f'<label>批次 <select id="batch"><option value="">全部</option>{options({i: str(i) for i in batch_numbers})}</select></label>'
            f'<label>朗读 <select id="speech"><option value="">全部</option>{options({0:"不改朗读",1:"会改朗读"})}</select></label>'
            '<p id="visible" aria-live="polite"></p><button type="button" id="save">导出选择 JSON</button> '
            '<label>带入旧选择 <input id="restore" type="file" accept=".json,application/json"></label> '
            '<button type="button" id="batch-adopt" disabled>采纳可见的不改朗读项</button>'
            '<p>先选批次才可批量采纳。已有选择、备注、隐藏项和会改朗读的条目不参与。</p><p id="status" role="status"></p>'
            + ''.join(card(r) for r in data['items'])
            + f'<script type="application/json" id="packet">{payload}</script><script>{SCRIPT}</script></html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('root', 'book', 'core-map', 'reconciliation', 'output'):
        parser.add_argument('--'+field, required=True, type=Path)
    parser.add_argument('--proposal', required=True, type=Path, action='append')
    parser.add_argument('--older-packet', type=Path, action='append', default=[])
    parser.add_argument('--response', type=Path, help='Read-only verification of a returned selection JSON')
    args = parser.parse_args()
    if not Path('/Volumes/local').is_mount():
        raise ValueError('Mounted NAS required')
    root = within(args.root, ['/Volumes/local'], 'project root')
    core, reconcile, output = (within(p, [root], 'review artifacts') for p in
                               (args.core_map, args.reconciliation, args.output))
    pins = {'coreMapSHA256': file_sha256(core), 'chineseBookSHA256': file_sha256(args.book),
            'proposalSHA256s': [file_sha256(p) for p in args.proposal], 'reconciliationSHA256': file_sha256(reconcile)}
    data = packet(book_chapters(load_json(args.book)), core_rows(core, root), [load_json(p) for p in args.proposal],
                  load_json(reconcile), pins)
    if args.response:
        print(json.dumps(verify_return(data, load_json(args.response))))
        return
    older = [load_json(within(p, [root], 'prior editorial packet')) for p in args.older_packet]
    html = page(data, older)
    output.mkdir()
    with (output/'index.html').open('x', encoding='utf-8') as f:
        f.write(html)
    write_json(output/'packet.json', data)
    print(f"Prepared {len(data['items'])} exact editorial choices; no decisions applied")


if __name__ == '__main__':
    main()
