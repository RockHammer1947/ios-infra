"""Offline voice review form and intake; preferences and findings are not approvals."""

import argparse
from html import escape
import json
import math
from pathlib import Path
import re

from package_reading import file_sha256
from production_preflight import EDITIONS, identity, inventory, load_json, require_hash, within


RATINGS = {"unreviewed", "fits", "revise", "uncertain"}
FAMILIARITY = {"unreviewed", "native-or-equivalent", "comprehension-only"}


def voice_packet(locale, edition, chinese_hash):
    if locale not in EDITIONS or [row["label"] for row in edition["short"]] != list("ABCD"):
        raise ValueError("Expected exactly four blinded takes in a supported region")
    clips = []
    for kind, rows in (("short", edition["short"]), ("pilot", edition["pilots"])):
        for index, row in enumerate(rows, 1):
            duration = row["duration"]
            if type(duration) not in (int, float) or not math.isfinite(duration) or not 0 < duration <= 3600:
                raise ValueError("Clip duration is invalid")
            clip = {"id": f"short-{row['label']}" if kind == "short" else f"pilot-{index:02d}",
                    "kind": kind, "audioSHA256": require_hash(row["audioSHA256"], "review audio"),
                    "duration": duration}
            if kind == "pilot":
                clip.update(chapter=row["chapter"], mode=row["mode"],
                            scriptSHA256=require_hash(row["scriptSHA256"], "pilot speech script"))
            clips.append(clip)
    if len(clips) > 32:
        raise ValueError("Review packet must use a bounded number of clips")
    packet = {"schemaVersion": 1, "locale": locale, "kind": "voice-review-packet",
              "editionSHA256": require_hash(edition["editionSHA256"], "edition"),
              "chineseBookSHA256": require_hash(chinese_hash, "Chinese source"), "clips": clips}
    return {**packet, "packetSHA256": identity(packet)}


def verify_voice_return(packet, response):
    if not isinstance(response, dict) or type(response.get("schemaVersion")) is not int \
            or response["schemaVersion"] != 1 or response.get("kind") != "voice-review-response":
        raise ValueError("Not a voice review response")
    for key in ("locale", "editionSHA256", "chineseBookSHA256", "packetSHA256"):
        if response.get(key) != packet[key]:
            raise ValueError(f"Voice response has a stale or different {key}")
    familiarity, preferred = response.get("familiarity"), response.get("preferredTake")
    if not isinstance(familiarity, str) or familiarity not in FAMILIARITY or not isinstance(preferred, str) \
            or preferred not in ("", "A", "B", "C", "D"):
        raise ValueError("Invalid reviewer scope or short-take preference")
    expected = {row["id"]: row for row in packet["clips"]}
    rows = response.get("clips")
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Include every clip row, even if not reviewed")
    seen, follow_up, reviewed = set(), [], 0
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("Invalid clip row")
        clip_id = row["id"]
        if clip_id in seen or clip_id not in expected or row.get("audioSHA256") != expected[clip_id]["audioSHA256"]:
            raise ValueError("Duplicate, wrong or stale clip")
        seen.add(clip_id)
        accent, delivery, notes, seconds = (row.get(k) for k in ("accent", "delivery", "notes", "timestampSeconds"))
        if not isinstance(accent, str) or accent not in RATINGS or not isinstance(delivery, str) \
                or delivery not in RATINGS or not isinstance(notes, str) or len(notes) > 4000 \
                or (seconds is not None and (type(seconds) not in (int, float) or not math.isfinite(seconds)
                                             or not 0 <= seconds <= expected[clip_id]["duration"])):
            raise ValueError(f"{clip_id}: invalid finding or timestamp")
        if "revise" in (accent, delivery) and (seconds is None or not notes.strip()):
            raise ValueError(f"{clip_id}: revision requires a timestamp and a note")
        if accent == "fits" and familiarity != "native-or-equivalent":
            raise ValueError(f"{clip_id}: leave regional fit uncertain if outside your expertise")
        reviewed += (accent, delivery) != ("unreviewed", "unreviewed")
        if (accent, delivery) != ("fits", "fits") or notes.strip():
            follow_up.append({"id": clip_id, "accent": accent, "delivery": delivery,
                              "timestampSeconds": seconds, "notes": notes.strip()})
    if preferred and not any(row["id"] == f"short-{preferred}" and row["delivery"] != "unreviewed" for row in rows):
        raise ValueError("Review your preferred take before choosing it")
    return {"locale": packet["locale"], "editionSHA256": packet["editionSHA256"], "familiarity": familiarity,
            "reviewedClips": reviewed, "totalClips": len(expected), "preferredTake": preferred,
            "followUp": follow_up, "narratorApproved": False, "productionApproval": False}


def verify_listening_copies(listening_root, locale, edition):
    for kind, rows in (("short", edition["short"]), ("pilot", edition["pilots"])):
        for row in rows:
            if not re.fullmatch(rf"audio/{re.escape(locale)}-{kind}-[0-9]{{2}}\.wav", row["path"]):
                raise ValueError("Invalid listening clip path")
            path = within(listening_root / row["path"], [listening_root], "reviewed WAV")
            if not path.is_file() or file_sha256(path) != row["audioSHA256"]:
                raise ValueError("Listening copy no longer matches its packet")


def checked_voice_packet(source, key, listening_root, locale):
    """Read the actual listening copies and bind the long pilots to the app script."""
    current = source["editions"][locale]
    edition = key["editions"][locale]
    book = source["chineseBook"]["sha256"]
    if edition["editionSHA256"] != current["editionSHA256"] or key["chineseBookSHA256"] != book:
        raise ValueError("Voice packet uses a superseded edition")
    scripts = {(row["chapter"], row["mode"]): row for row in current["items"]}
    for take in edition["pilots"]:
        item = scripts.get((take["chapter"], take["mode"]))
        if not item or take["scriptSHA256"] != item["scriptSHA256"] or take["lines"] != item["lines"]:
            raise ValueError("Voice pilot uses a different app script")
    verify_listening_copies(listening_root, locale, edition)
    return voice_packet(locale, edition, book)


def reconcile_voice_findings(locale, previous_source, previous_key, previous_listening_root,
                             current_source, current_key, current_listening_root, response):
    """Carry findings, not approval, across a revision with identical speech and audition bytes."""
    def speech(source):
        edition = source["editions"][locale]
        return (source["chineseBook"]["sha256"], edition["speechLayoutSHA256"],
                [(row["chapter"], row["mode"], row["scriptSHA256"], row["textSHA256"], row["lines"])
                 for row in edition["items"]])

    def audition_context(key):
        edition = key["editions"][locale]
        return ([require_hash(key[audit]["sha256"], audit) for audit in ("shortAudit", "pilotAudit")],
                [[{field: value for field, value in row.items() if field not in ("path", "audio")}
                  for row in edition[kind]] for kind in ("short", "pilots")])

    if speech(previous_source) != speech(current_source):
        raise ValueError("Spoken text or layout changed; keep the old findings with their source")
    previous = checked_voice_packet(previous_source, previous_key, previous_listening_root, locale)
    verify_voice_return(previous, response)
    current = checked_voice_packet(current_source, current_key, current_listening_root, locale)
    if previous["clips"] != current["clips"] or audition_context(previous_key) != audition_context(current_key):
        raise ValueError("Audition content, context or blind clip labels changed")
    carried = {**response, "editionSHA256": current["editionSHA256"], "packetSHA256": current["packetSHA256"]}
    return {**verify_voice_return(current, carried), "previousEditionSHA256": previous["editionSHA256"],
            "previousPacketSHA256": previous["packetSHA256"], "currentPacketSHA256": current["packetSHA256"]}


def clip_fields(clip_id):
    labels = [("unreviewed", "Not reviewed"), ("fits", "Fits"), ("revise", "Needs revision"),
              ("uncertain", "Uncertain")]
    options = "".join(f'<option value="{k}">{v}</option>' for k, v in labels)
    return (f'<fieldset data-clip="{escape(clip_id, quote=True)}">'
            f'<label>Regional accent <select class="accent">{options}</select></label> '
            f'<label>Accuracy and delivery <select class="delivery">{options}</select></label> '
            '<label>Timestamp (seconds) <input class="time" type="number" min="0" step="any"></label> '
            '<label>What did you hear? <textarea maxlength="4000" rows="2"></textarea></label></fieldset>')


FORM_SCRIPT = r"""
const packet=JSON.parse(document.querySelector('#voice-packet').textContent);
const field=id=>document.querySelector('[data-clip="'+id+'"]');
document.querySelector('#save-review').onclick=()=>{
  const familiarity=document.querySelector('#familiarity').value;
  const preferredTake=document.querySelector('#preferred').value;
  const clips=packet.clips.map(({id,audioSHA256})=>{
    const n=field(id), t=n.querySelector('.time').value;
    return {id,audioSHA256,accent:n.querySelector('.accent').value,
      delivery:n.querySelector('.delivery').value,
      timestampSeconds:t===''?null:Number(t),notes:n.querySelector('textarea').value};
  });
  const status=document.querySelector('#review-status');
  for(const [i,r] of clips.entries()) {
    const t=r.timestampSeconds;
    if((t!==null && (!Number.isFinite(t)||t<0||t>packet.clips[i].duration))||
       ([r.accent,r.delivery].includes('revise')&&(t===null||!r.notes.trim())))
      {status.textContent='Check the timestamp and note for '+r.id+'.';return;}
    if(r.accent==='fits'&&familiarity!=='native-or-equivalent')
      {status.textContent='Mark regional fit uncertain if this is outside your expertise.';return;}
  }
  if(preferredTake&&!clips.some(r=>r.id==='short-'+preferredTake&&r.delivery!=='unreviewed'))
    {status.textContent='Review the preferred take before selecting it.';return;}
  const out={...packet,kind:'voice-review-response',familiarity,preferredTake,clips};
  const url=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');
  a.href=url;a.download=packet.locale+'-'+packet.packetSHA256.slice(0,12)+'-voice-review.json';
  a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  status.textContent='Exported. Return this findings file; it is not an approval.';
};
"""


def export_controls(packet):
    data = json.dumps(packet, ensure_ascii=True).replace("<", "\\u003c")
    return ('<h2>Export your findings</h2>'
            '<label>Familiarity with this region <select id="familiarity">'
            '<option value="unreviewed">Not specified</option>'
            '<option value="native-or-equivalent">Native or equivalent local proficiency</option>'
            '<option value="comprehension-only">Comprehension only</option></select></label> '
            '<label>Preferred short take <select id="preferred"><option value="">No preference</option>'
            + "".join(f'<option>{label}</option>' for label in "ABCD")
            + '</select></label><p>This page sends nothing. Export before closing.</p>'
            '<button id="save-review" type="button">Export findings</button><p id="review-status" role="status"></p>'
            f'<script type="application/json" id="voice-packet">{data}</script><script>{FORM_SCRIPT}</script>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "core-map", "storage-root", "storage-mount", "source-key", "response"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--prior-core-map", type=Path,
                        help="Verify the exact source of an older findings export before carrying it forward.")
    parser.add_argument("--prior-source-key", type=Path,
                        help="Use with --prior-core-map; both audio copies and all spoken scripts must match.")
    args = parser.parse_args()
    if not args.storage_mount.is_mount():
        parser.error("Mounted NAS required")
    if bool(args.prior_core_map) != bool(args.prior_source_key):
        parser.error("--prior-core-map and --prior-source-key must be supplied together")
    root = within(args.storage_root, [args.storage_mount], "voice review root")
    key_path = within(args.source_key, [root], "private voice source key")
    key = load_json(key_path)
    response = load_json(args.response)
    if not isinstance(response, dict) or not isinstance(response.get("locale"), str) or response["locale"] not in EDITIONS:
        parser.error("Voice response must identify a current added region")
    locale = response["locale"]
    source = inventory(args.book, args.core_map, root)
    if args.prior_core_map:
        old_key_path = within(args.prior_source_key, [root], "prior private voice source key")
        original = inventory(args.book, args.prior_core_map, root)
        result = reconcile_voice_findings(locale, original, load_json(old_key_path), old_key_path.parent / "listen",
                                          source, key, key_path.parent / "listen", response)
    else:
        packet = checked_voice_packet(source, key, key_path.parent / "listen", locale)
        result = verify_voice_return(packet, response)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
