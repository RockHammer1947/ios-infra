#!/usr/bin/env python3
"""Copy exact audition WAVs to an offline regional review handoff."""

import argparse
from html import escape
import json
from pathlib import Path
import secrets
import shutil
import wave

from compare_auditions import VOICES
from package_reading import aligned_cues, canonical_text, file_sha256, verify_source
from production_preflight import EDITIONS, PinnedJSONReader, inventory, load_json, within
from segmented_audio_audit import write_json
from voice_review_response import clip_fields, export_controls, voice_packet

KNOWN_TRUNCATED = "3fa74df92e9f"  # superseded French ch01 Reflection, not a listening candidate


def spoken_script_matches(historical, current):
    return all(key in historical and key in current and historical[key] == current[key]
               for key in ("locale", "chapter", "mode", "scriptSHA256", "lines"))


def wav_pin(path, digest, seconds, root):
    path = within(path, [root], "audition WAV")
    if file_sha256(path) != digest:
        raise ValueError("Audition WAV differs from its independent audit")
    with wave.open(str(path), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getcomptype()) != (1, 2, "NONE") \
                or wav.getframerate() not in (16000, 22050, 24000, 32000, 44100, 48000) \
                or abs(wav.getnframes() / wav.getframerate() - seconds) > .01:
            raise ValueError("Audition PCM/duration differs from its audit")
    return path


def blind_panel(locale, text, takes):
    return (f'<p lang="{escape(locale)}">{escape(text)}</p>'
            + "".join(f'<p>Take {escape(row["label"])}<br><audio controls preload="none" '
                      f'src="{escape(row["path"], quote=True)}"></audio></p>'
                      + clip_fields(f'short-{row["label"]}') for row in takes))


def pilot_panel(locale, pilots):
    sections = []
    for index, take in enumerate(pilots, 1):
        notes = ("Timed alignment passed mechanically; listening is still unreviewed."
                 if take["exactCueCoverage"] else "Timed alignment has unresolved differences.")
        label = "Text" if take["mode"] == "original" else "Reflection"
        sections.append(f'<details><summary>Chapter {take["chapter"]} · {label}</summary>'
                        f'<p>{notes}</p><audio controls preload="none" src="{escape(take["path"])}"></audio>'
                        f'<div lang="{escape(locale)}">'
                        + "".join(f'<p>{escape(line)}</p>' for line in take["lines"]) + '</div>'
                        + clip_fields(f"pilot-{index:02d}") + '</details>')
    return "".join(sections)


def preserve_blind_order(candidates, prior):
    if [row["label"] for row in prior] != list("ABCD") \
            or len({row["audioSHA256"] for row in prior}) != len(prior) \
            or {row["audioSHA256"] for row in prior} != {row["audioSHA256"] for row in candidates}:
        raise ValueError("Previous blind labels refer to different short audio")
    lookup = {row["audioSHA256"]: row for row in candidates}
    ordered = []
    for row in prior:
        candidate = lookup[row["audioSHA256"]]
        if candidate["voice"] != row["voice"]:
            raise ValueError("Previous blind label does not identify the same voice")
        ordered.append(candidate)
    return ordered


def verify_prior_blind_source(prior, current, short_audit, pilot_audit, *, prior_inventory=None):
    """Verify the old packet solely as a source of blind labels, not findings."""
    original = prior_inventory if prior_inventory is not None else current
    book = current["chineseBook"]["sha256"]
    if original["chineseBook"]["sha256"] != book or prior.get("chineseBookSHA256") != book \
            or prior.get("shortAudit") != short_audit or prior.get("pilotAudit") != pilot_audit \
            or set(prior.get("editions", {})) != set(EDITIONS) \
            or any(prior["editions"][locale]["editionSHA256"] != original["editions"][locale]["editionSHA256"]
                   for locale in EDITIONS):
        raise ValueError("Previous blind packet refers to a different source revision")


def prepare(source, root, comparison_path, pilot_path, output, prior_source_key=None, *, prior_inventory=None):
    reader = PinnedJSONReader()

    def read(path, expected=None):
        return reader.read(path, [root], expected=expected)

    comparison_pin, comparison = read(comparison_path)
    pilot_pin, pilot = read(pilot_path)
    prior = None
    if prior_inventory is not None and prior_source_key is None:
        raise ValueError("A prior inventory is only used with the previous blind packet")
    if prior_source_key is not None:
        _, prior = read(prior_source_key)
        verify_prior_blind_source(prior, source, comparison_pin, pilot_pin, prior_inventory=prior_inventory)
    for pinned in comparison["sourceReports"]:
        report_pin, _ = read(pinned["path"])
        if report_pin["sha256"] != pinned["sha256"]:
            raise ValueError("Short-audition diagnostic source changed")
    region_rows = {row["locale"]: row for row in comparison["locales"]}
    if set(region_rows) != set(EDITIONS) or len(comparison["locales"]) != len(EDITIONS):
        raise ValueError("Missing or duplicate short audition region")
    pilots = {locale: [] for locale in EDITIONS}
    excluded = []
    for row in pilot["recordings"]:
        locale = row["locale"]
        index = {(x["chapter"], x["mode"]): x for x in source["editions"][locale]["items"]}
        current = index[row["chapter"], row["mode"]]
        _, historical = read(row["appScript"])
        # First confirm the current script is still on the exact pinned revision.
        _, current_script = read(current["script"]["path"], expected=current["script"])
        matched = spoken_script_matches(historical, current_script)
        audio = within(row["audio"], [root], "pilot audio")
        if not matched or KNOWN_TRUNCATED in audio.parts:
            excluded.append({"locale": locale, "chapter": row["chapter"], "mode": row["mode"],
                             "audio": str(audio), "reason": "stale-script" if not matched else "known-truncation"})
            continue
        audit_pin, audit = read(row["auditFile"])
        sample, = [x for x in audit["samples"] if x["audio"] == str(audio)]
        if audit["expectedTextProvidedToASR"] is not False or sample["expectedTextProvidedToASR"] is not False:
            raise ValueError("Pilot requires an independent timed audit")
        metadata_pin, metadata = read(sample["metadata"])
        if metadata_pin["sha256"] != sample["metadataSHA256"] \
                or (metadata["locale"], metadata["voice"]) != (locale, row["voice"]):
            raise ValueError("Pilot metadata changed since its audit")
        transcript_path = Path(audit_pin["path"]).parent / Path(row["transcriptFile"]).parent.name / "merged.asr.json"
        transcript_pin, transcript = read(transcript_path)
        verify_source(audio, Path(metadata_pin["path"]), transcript)
        path = wav_pin(audio, sample["audioSHA256"], row["duration"], root)
        if transcript["sourceAudioSHA256"] != sample["audioSHA256"]:
            raise ValueError("Pilot audit and timed source disagree")
        if canonical_text([s["text"] for s in metadata["segments"]]) != canonical_text(current_script["lines"]):
            raise ValueError("Pilot was not generated from the matching spoken text")
        try:
            aligned_cues(metadata, transcript, current_script)
            exact_cues = True
        except ValueError:
            exact_cues = False
        if row["exactCueCoverage"] is not exact_cues:
            raise ValueError("Pilot alignment flag differs from the current cue check")
        pilots[locale].append({"audio": str(path), "audioSHA256": sample["audioSHA256"], "voice": row["voice"],
                               "duration": row["duration"], "chapter": row["chapter"], "mode": row["mode"],
                               "exactCueCoverage": exact_cues, "lines": current_script["lines"],
                               "scriptSHA256": current["scriptSHA256"], "timedSHA256": transcript_pin["sha256"]})

    shorts = {}
    for locale, region in region_rows.items():
        candidates = list(region["candidates"])
        if len(candidates) != len(VOICES) or {row["voice"] for row in candidates} != set(VOICES) \
                or len({row["expected"] for row in candidates}) != 1 \
                or len({row["audioSHA256"] for row in candidates}) != len(VOICES):
            raise ValueError("Short comparison must use distinct, same-script voices")
        shorts[locale] = []
        if prior is None:
            secrets.SystemRandom().shuffle(candidates)
        else:
            candidates = preserve_blind_order(candidates, prior["editions"][locale]["short"])
        for label, row in zip("ABCD", candidates):
            path = wav_pin(row["audio"], row["audioSHA256"], row["duration"], root)
            meta_pin, meta = read(path.with_suffix(".narration.json"))
            if row["locale"] != locale or (meta["locale"], meta["voice"]) != (locale, row["voice"]) \
                    or meta["textSHA256"] != region["referenceTextSHA256"]:
                raise ValueError("Short audition locale, voice or script identity changed")
            shorts[locale].append({"label": label, "audio": str(path), "audioSHA256": row["audioSHA256"],
                                   "metadataSHA256": meta_pin["sha256"], "voice": row["voice"],
                                   "duration": row["duration"]})

    reader.verify_unchanged()
    output = within(output, [root], "regional handoff output")
    output.mkdir(exist_ok=False)
    listening = output / "listen"
    (listening / "audio").mkdir(parents=True)
    editions = {}
    for locale in EDITIONS:
        for prefix, rows in (("short", shorts[locale]), ("pilot", pilots[locale])):
            for index, row in enumerate(rows):
                row["path"] = f"audio/{locale}-{prefix}-{index+1:02d}.wav"
                destination = listening / row["path"]
                with Path(row["audio"]).open("rb") as source_file, destination.open("xb") as target:
                    shutil.copyfileobj(source_file, target)
                if file_sha256(destination) != row["audioSHA256"]:
                    raise ValueError("Copied WAV hash differs from the original")
        editions[locale] = {"editionSHA256": source["editions"][locale]["editionSHA256"],
                            "short": shorts[locale], "pilots": pilots[locale]}
        packet = voice_packet(locale, editions[locale], source["chineseBook"]["sha256"])
        with (listening / f"{locale}.html").open("x", encoding="utf-8") as page:
            page.write(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Chang Dao · {locale}</title>'
                       '<meta name="viewport" content="width=device-width,initial-scale=1">'
                       '<style>body{max-width:48rem;margin:2rem auto;padding:0 1rem;font:1rem/1.6 system-ui}'
                       'audio{max-width:100%}details{border-bottom:1px solid #aaa;padding:.5rem}'
                       'fieldset{margin:0 0 1rem;padding:.6rem}textarea{display:block;width:100%;font:inherit}'
                       'button,select,input{font:inherit}</style>'
                       f'<h1>Regional listening · {locale}</h1>'
                       '<h2>Short same-script comparison</h2>'
                       '<p>Listen without the source key. For each take, note ease of listening, phrases '
                       'that sound unnatural, and whether the regional accent fits this locale. Cite what '
                       'you heard. Level-match by ear if necessary; these are unprocessed WAVs. A preference '
                       'is not approval. Report uncertain if you cannot judge this accent.</p>'
                       + blind_panel(locale, region_rows[locale]["candidates"][0]["expected"], shorts[locale])
                       + '<h2>Current-script long-form pilots</h2><p>These are separate diagnostic takes, '
                         'not a matched voice comparison. Review sustained pace and clarity; quote and timestamp '
                         'any omissions or misread words. A script match is not approval of the recording.</p>'
                       + pilot_panel(locale, pilots[locale]) + export_controls(packet) + '</html>\n')
    links = "".join(f'<li><a href="{locale}.html">{locale} · four short takes, '
                    f'{len(pilots[locale])} long pilots</a></li>' for locale in EDITIONS)
    with (listening / "index.html").open("x", encoding="utf-8") as page:
        page.write('<!doctype html><html lang="en"><meta charset="utf-8"><title>Chang Dao regional review</title>'
                   '<h1>Chang Dao regional review</h1><p>Select the region you can assess. Keep the source '
                   'key closed. Use the player page to export findings as JSON.</p><ul>' + links + '</ul></html>\n')
    write_json(output / "source-key.json", {"schemaVersion": 1, "shortAudit": comparison_pin, "pilotAudit": pilot_pin,
        "chineseBookSHA256": source["chineseBook"]["sha256"],
        "editions": editions,
        "excluded": excluded, "narratorApproved": False, "readyForApp": False})
    return sum(map(len, shorts.values())), sum(map(len, pilots.values())), len(excluded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "core-map", "storage-root", "storage-mount", "comparison", "pilots", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--prior-source-key", type=Path)
    parser.add_argument("--prior-core-map", type=Path,
        help="Revalidate the previous source before carrying over only A–D labels into a new edition.")
    args = parser.parse_args()
    if not args.storage_mount.is_mount():
        parser.error("Mounted NAS required")
    if args.prior_core_map and not args.prior_source_key:
        parser.error("--prior-core-map requires --prior-source-key")
    root = within(args.storage_root, [args.storage_mount], "regional review root")
    original = inventory(args.book, args.prior_core_map, root) if args.prior_core_map else None
    result = prepare(inventory(args.book, args.core_map, root), root, args.comparison, args.pilots,
                     args.output, args.prior_source_key, prior_inventory=original)
    print(json.dumps(dict(zip(("shortAuditions", "currentPilots", "excludedPilots"), result, strict=True))))


if __name__ == "__main__":
    main()
