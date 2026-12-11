#!/usr/bin/env python3
"""Create offline editorial handoffs and verify returned findings, not approvals."""

import argparse
from html import escape
import json
from pathlib import Path

from production_preflight import (
    EDITIONS, PinnedJSONReader, book_chapters, inventory, load_json, require_hash, within,
)
from segmented_audio_audit import write_json

MEANING = {"unreviewed", "consistent", "revise", "uncertain"}
PROSE = {"unreviewed", "natural", "revise", "uncertain"}


def verify_return(packet, response):
    if not isinstance(response, dict) or type(response.get("schemaVersion")) is not int \
            or response["schemaVersion"] != 1 or response.get("kind") != "editorial-review-response":
        raise ValueError("Not an editorial review response")
    for field in ("locale", "editionSHA256", "chineseBookSHA256"):
        if response.get(field) != packet[field]:
            raise ValueError(f"Response belongs to a different or stale {field}")
    expected = {row["chapter"]: row["manuscriptSHA256"] for row in packet["chapters"]}
    rows, seen, follow_up, reviewed = response.get("chapters"), set(), [], 0
    if set(expected) != set(range(1, 82)) or not isinstance(rows, list) or len(rows) != 81:
        raise ValueError("Response must include all 81 chapter rows, even if unreviewed")
    for row in rows:
        if not isinstance(row, dict) or type(row.get("chapter")) is not int:
            raise ValueError("Invalid chapter row")
        number = row["chapter"]
        if number not in expected or number in seen or row.get("manuscriptSHA256") != expected[number]:
            raise ValueError(f"Chapter {number}: duplicate, wrong, or stale manuscript")
        seen.add(number)
        meaning, prose, notes = row.get("meaning"), row.get("prose"), row.get("notes")
        if not isinstance(meaning, str) or meaning not in MEANING or not isinstance(prose, str) or prose not in PROSE \
                or not isinstance(notes, str) or len(notes) > 6000:
            raise ValueError(f"Chapter {number}: invalid editorial findings")
        if {meaning, prose} & {"revise", "uncertain"} and not notes.strip():
            raise ValueError(f"Chapter {number}: note the exact passage and reason")
        reviewed += "unreviewed" not in (meaning, prose)
        if (meaning, prose) != ("consistent", "natural"):
            follow_up.append(number)
    return {"locale": packet["locale"], "editionSHA256": packet["editionSHA256"],
            "fullyReviewedChapters": reviewed, "chaptersRequiringFollowUp": sorted(follow_up),
            "productionApproval": False}


def merge_findings(packet, responses):
    """Combine independent axes, keeping disagreements open and notes intact."""
    if not 1 <= len(responses) <= 24:
        raise ValueError("Expected one to 24 current editorial responses for a region")
    grouped = {chapter: [] for chapter in range(1, 82)}
    for response in responses:
        verify_return(packet, response)
        for row in response["chapters"]:
            grouped[row["chapter"]].append(row)
    checked, findings, follow_up = 0, [], []
    for chapter, rows in grouped.items():
        meaning = sorted({row["meaning"] for row in rows} - {"unreviewed"})
        prose = sorted({row["prose"] for row in rows} - {"unreviewed"})
        notes = list(dict.fromkeys(row["notes"].strip() for row in rows if row["notes"].strip()))
        checked += bool(meaning and prose)
        open_issue = meaning != ["consistent"] or prose != ["natural"]
        if open_issue:
            follow_up.append(chapter)
        if open_issue or notes:
            findings.append({"chapter": chapter, "meaning": meaning, "prose": prose, "notes": notes})
    return {"locale": packet["locale"], "editionSHA256": packet["editionSHA256"],
            "fullyReviewedChapters": checked, "chaptersRequiringFollowUp": follow_up,
            "responsesChecked": len(responses), "findings": findings, "productionApproval": False}


def carry_unchanged_findings(previous, current, response):
    """Resume exact chapter findings without transferring judgment to changed text."""
    verify_return(previous, response)
    if any(previous[field] != current[field] for field in ("locale", "chineseBookSHA256")):
        raise ValueError("Cannot resume across a different locale or Chinese source")
    old_rows = {row["chapter"]: row for row in response["chapters"]}
    reopened, rows = [], []
    for pin in current["chapters"]:
        number = pin["chapter"]
        prior = old_rows.get(number)
        if not prior or prior["manuscriptSHA256"] != pin["manuscriptSHA256"]:
            reopened.append(number)
            rows.append({**pin, "meaning": "unreviewed", "prose": "unreviewed", "notes": ""})
        else:
            rows.append({**pin, **{field: prior[field] for field in ("meaning", "prose", "notes")}})
    resumed = {**current, "schemaVersion": 1, "kind": "editorial-review-response", "chapters": rows,
               "carriedFromEditionSHA256": previous["editionSHA256"]}
    verify_return(current, resumed)
    return resumed, {"previousEditionSHA256": previous["editionSHA256"],
                     "currentEditionSHA256": current["editionSHA256"], "reopenedChapters": sorted(reopened),
                     "retainedChapters": len(rows) - len(reopened), "productionApproval": False}


def text_panel(document, locale, label):
    def paras(lines):
        return "".join(f"<p>{escape(line)}</p>" for line in lines)

    def reflection_section(section):
        quote = section.get("quote")
        quoted = f"<blockquote>{escape(quote)}</blockquote>" if quote else ""
        return f'<h5>{escape(section["heading"])}</h5>{quoted}{paras(section["paragraphs"])}'

    reflection = "".join(reflection_section(section) for section in document["interpretation"])
    notes = "".join(f'<p><strong>{escape(note["ref"])}</strong> — {escape(note["text"])}</p>'
                    for note in document["notes"])
    return (f'<article lang="{escape(locale)}"><h3>{label}</h3><h4>{escape(document["title"])}</h4>'
            f'<h4>Text / 原文</h4>{paras(document["original"])}'
            f'<h4>Meaning / 白话</h4>{paras(document["vernacular"])}'
            f'<h4>Reflection / 解读</h4>{reflection}<h4>Notes / 注释</h4>{notes}</article>')


def chapter_html(number, chinese, localized, locale):
    def options(kind):
        positive = ("consistent", "Consistent") if kind == "meaning" else ("natural", "Natural")
        choices = [("unreviewed", "Not reviewed"), positive, ("revise", "Revise"), ("uncertain", "Uncertain")]
        return "".join(f'<option value="{value}">{name}</option>' for value, name in choices)

    return (f'<details id="chapter-{number:02d}" data-chapter="{number}">'
            f'<summary>{number:02d}. <span lang="{escape(locale)}">{escape(localized["title"])}</span></summary>'
            '<div class="comparison">'
            + text_panel(chinese, "zh-Hans", "Chinese source")
            + text_panel(localized, locale, "Localized manuscript")
            + f'</div><div class="findings"><label>Meaning fidelity <select class="meaning">{options("meaning")}</select></label>'
            f'<label>Local prose <select class="prose">{options("prose")}</select></label>'
            '<label class="note">Findings: section, quoted passage, reason, suggested wording if useful'
            '<textarea maxlength="6000" rows="3"></textarea></label></div></details>')


PAGE_SCRIPT = """
const packet = JSON.parse(document.querySelector('#packet').textContent);
const nodes = new Map([...document.querySelectorAll('details[data-chapter]')]
  .map(n => [Number(n.dataset.chapter), n]));
const validMeaning = new Set(['unreviewed','consistent','revise','uncertain']);
const validProse = new Set(['unreviewed','natural','revise','uncertain']);
const field = (n, k) => n.querySelector('.' + k);
const status = msg => { document.querySelector('#status').textContent = msg; };
function result() {
  return {...packet, kind:'editorial-review-response', chapters:packet.chapters.map(pin => {
    const n = nodes.get(pin.chapter);
    return {...pin, meaning:field(n,'meaning').value, prose:field(n,'prose').value,
      notes:n.querySelector('textarea').value};
  })};
}
document.querySelector('#save').addEventListener('click', () => {
  const data = result();
  const missing = data.chapters.find(r => ['revise','uncertain'].some(x =>
    x === r.meaning || x === r.prose) && !r.notes.trim());
  if (missing) return status('Add a passage and reason in chapter ' + missing.chapter + ' before exporting.');
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + '\\n'], {type:'application/json'}));
  const a = document.createElement('a');
  a.href = url;
  a.download = packet.locale + '-' + packet.editionSHA256.slice(0,12) + '-editorial-review.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  status('Exported your findings. Keep this JSON to resume or return to the project.');
});
document.querySelector('#restore').addEventListener('change', async event => {
  try {
    const file = event.target.files[0];
    if (!file || file.size > 1024 * 1024) throw new Error();
    const data = JSON.parse(await file.text());
    const pins = new Map(packet.chapters.map(p => [p.chapter, p.manuscriptSHA256]));
    if (data.kind !== 'editorial-review-response' || data.schemaVersion !== 1 ||
        ['locale','editionSHA256','chineseBookSHA256'].some(k => data[k] !== packet[k]) ||
        !Array.isArray(data.chapters) || data.chapters.length !== pins.size ||
        new Set(data.chapters.map(r => r.chapter)).size !== pins.size ||
        data.chapters.some(r => pins.get(r.chapter) !== r.manuscriptSHA256 ||
          !validMeaning.has(r.meaning) || !validProse.has(r.prose) ||
          typeof r.notes !== 'string' || r.notes.length > 6000)) throw new Error();
    for (const row of data.chapters) {
      const node = nodes.get(row.chapter);
      field(node,'meaning').value = row.meaning;
      field(node,'prose').value = row.prose;
      node.querySelector('textarea').value = row.notes;
    }
    status('Findings restored from the exact same edition.');
  } catch (_) { status('That file is invalid or belongs to another manuscript version.'); }
  event.target.value = '';
});
"""


def packet_html(manifest, sections):
    locale = manifest["locale"]
    payload = json.dumps(manifest, ensure_ascii=True).replace("<", "\\u003c")
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Chang Dao editorial review · {locale}</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>body{max-width:80rem;margin:1.2rem auto;padding:0 1rem;font:1rem/1.6 system-ui}'
            'details{border-bottom:1px solid #888;padding:.5rem}summary{cursor:pointer;font-weight:bold}'
            '.comparison{display:grid;grid-template-columns:1fr 1fr;gap:1.5rem}.note{display:block}'
            'textarea{display:block;width:100%;font:inherit}label{margin-inline-end:1rem}button,select,input{font:inherit}'
            '@media(max-width:650px){.comparison{grid-template-columns:1fr}}</style>'
            f'<h1>Chang Dao editorial review · {locale}</h1>'
            '<p>Open a chapter and compare its source with the localized manuscript. Mark meaning and local '
            'prose separately. If you are reviewing only one dimension, leave the other as Not reviewed. '
            'Check terminology across chapters, cited voices, quotes, and omitted or added claims.</p>'
            '<p>Suggested first pass: chapters 1, 8, and 38. In 38, verify the source-variant note is '
            'distinguished from the main text. Then review the other chapters. Export before closing; '
            'the page sends nothing and does not automatically save or approve anything.</p>'
            '<p>If the edition changed while you were reading, keep your previous export. The project '
            'can return a resume file that keeps only findings on exact unchanged chapters.</p>'
            '<button id="save" type="button">Export findings</button> '
            '<label>Resume from JSON <input id="restore" type="file" accept=".json,application/json"></label>'
            '<p id="status" role="status"></p>'
            + "".join(sections)
            + f'<script type="application/json" id="packet">{payload}</script><script>{PAGE_SCRIPT}</script>\n')


def edition_packet(source, locale):
    edition = source["editions"][locale]
    text_items = [row for row in edition["items"] if row["mode"] == "original"]
    if [row["chapter"] for row in text_items] != list(range(1, 82)):
        raise ValueError("Editorial packet requires the complete ordered edition")
    return {"schemaVersion": 1, "kind": "editorial-review-packet", "locale": locale,
            "editionSHA256": require_hash(edition["editionSHA256"], "edition"),
            "chineseBookSHA256": require_hash(source["chineseBook"]["sha256"], "Chinese source"),
            "chapters": [{"chapter": row["chapter"], "manuscriptSHA256": row["manuscript"]["sha256"]}
                         for row in text_items]}, text_items


def prepare(source, book_path, root, output):
    reader = PinnedJSONReader()
    _, book = reader.read(book_path, [book_path.resolve().parent], expected=source["chineseBook"])
    chinese = book_chapters(book)
    pages = {}
    for locale in EDITIONS:
        manifest, items = edition_packet(source, locale)
        sections = []
        for item in items:
            number = item["chapter"]
            _, local = reader.read(item["manuscript"]["path"], [root], expected=item["manuscript"])
            if local["number"] != number:
                raise ValueError(f"{locale} chapter mismatch: {number}")
            sections.append(chapter_html(number, chinese[number], local, locale))
        pages[locale] = (manifest, packet_html(manifest, sections))
    reader.verify_unchanged()
    output = within(output, [root], "editorial review output")
    output.mkdir(exist_ok=False)
    links = []
    for locale, (manifest, page) in pages.items():
        with (output / f"{locale}.html").open("x", encoding="utf-8") as f:
            f.write(page)
        write_json(output / f"{locale}.manifest.json", manifest)
        links.append(f'<li><a href="{locale}.html">{locale} · 81 chapters</a></li>')
    with (output / "index.html").open("x", encoding="utf-8") as f:
        f.write('<!doctype html><html lang="en"><meta charset="utf-8"><title>Chang Dao editorial review</title>'
                '<h1>Chang Dao editorial review</h1><p>Open your region’s offline review sheet. '
                'Return its exported findings, not the manuscript or an approval.</p><ul>'
                + "".join(links) + '</ul></html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "check"])
    for key in ("book", "core-map", "storage-root", "storage-mount"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--response", type=Path, action="append")
    parser.add_argument("--prior-core-map", type=Path, help="Validate a known older findings export before resuming.")
    parser.add_argument("--resume-output", type=Path,
                        help="Write one revalidated findings file for offline resume; requires --prior-core-map.")
    args = parser.parse_args()
    if not args.storage_mount.is_mount():
        parser.error("Mounted NAS required")
    if args.action != "check" and (args.prior_core_map or args.resume_output):
        parser.error("Resume options are only for check")
    if args.resume_output and (not args.prior_core_map or len(args.response or []) != 1):
        parser.error("--resume-output requires a prior core map and one response")
    root = within(args.storage_root, [args.storage_mount], "review storage")
    source = inventory(args.book, args.core_map, root)
    if args.action == "prepare":
        if not args.output:
            parser.error("prepare needs --output")
        prepare(source, args.book, root, args.output)
        print(json.dumps({"editions": len(EDITIONS), "chapters": source["manuscriptsChecked"],
                          "productionApproval": False, "index": str(args.output / "index.html")}))
    else:
        if not args.response:
            parser.error("check needs --response")
        responses = [load_json(path) for path in args.response]
        response = responses[0]
        if not isinstance(response, dict) or response.get("locale") not in EDITIONS:
            raise ValueError("Response must identify a current added locale")
        locale = response["locale"]
        manifest, _ = edition_packet(source, locale)
        migrations = []
        if args.prior_core_map:
            prior, _ = edition_packet(inventory(args.book, args.prior_core_map, root), locale)
            for i, row in enumerate(responses):
                if isinstance(row, dict) and row.get("editionSHA256") != manifest["editionSHA256"]:
                    responses[i], receipt = carry_unchanged_findings(prior, manifest, row)
                    migrations.append(receipt)
        result = verify_return(manifest, responses[0]) if len(responses) == 1 else merge_findings(manifest, responses)
        if migrations:
            result["resumedFindings"] = migrations
        if args.resume_output:
            if not migrations:
                parser.error("The response already matches the current edition; resume with the original")
            output = within(args.resume_output, [root], "resumed findings")
            with output.open("x", encoding="utf-8") as out:
                json.dump(responses[0], out, ensure_ascii=False, indent=2, allow_nan=False)
                out.write("\n")
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
