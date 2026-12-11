"""Pair real simulator frames with the French store draft; never mark them approved."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = (1320, 2868)
SERIF = "/System/Library/Fonts/Supplemental/Georgia.ttf"
SANS = "/System/Library/Fonts/SFNS.ttf"
SCENES = (
    ("reading", "fr-store-01-text", "01-lire"),
    ("follow-audio", "loopback-pilot-fr-FR-Reflection-playing", "02-ecouter"),
    ("reflection", "fr-store-02-reflection", "03-commentaire"),
    ("offline", "loopback-pilot-fr-FR-Reflection-offline-resumed", "04-hors-connexion"),
    ("bookmarks", "fr-store-05-bookmarks", "05-signets"),
    ("contents", "fr-store-03-contents", "06-sommaire"),
)


def attachments(folder):
    result = {}
    for test in json.loads((folder / "manifest.json").read_bytes()):
        for item in test["attachments"]:
            label = item["suggestedHumanReadableName"].split("_", 1)[0]
            path = (folder / item["exportedFileName"]).resolve(strict=True)
            if label in result or path.parent != folder.resolve():
                raise ValueError(f"Ambiguous or escaped attachment: {label}")
            result[label] = path
    return result


def wrap(draw, text, font, max_width):
    lines, row = [], ""
    for word in text.split():
        candidate = f"{row} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width:
            row = candidate
        elif not row or draw.textlength(word, font=font) > max_width:
            raise ValueError(f"Cannot fit {word!r}")
        else:
            lines.append(row)
            row = word
    return lines + [row]


def compose(frame, headline, body, number, target):
    w, h = SIZE
    page = Image.new("RGB", SIZE)
    draw = ImageDraw.Draw(page)
    base, wash = (14, 22, 19), (30, 43, 35)
    for y in range(h):
        weight = (1 - y / h) ** 2
        shade = tuple(round(b + (v - b) * weight) for b, v in zip(base, wash))
        draw.line((0, y, w, y), fill=shade)
    gold, ivory, muted = "#D4B47E", "#FCF3DC", "#D0CDBF"
    draw.text((116, 100), "C H A N G   D A O", fill=gold,
              font=ImageFont.truetype(SANS, 29), anchor="lt")
    draw.text((1204, 102), f"{number:02} / {len(SCENES):02}", fill=gold,
              font=ImageFont.truetype(SANS, 24), anchor="rt")
    draw.line((116, 160, 1204, 160), fill="#52594A", width=2)
    title_font = ImageFont.truetype(SERIF, 87)
    body_font = ImageFont.truetype(SANS, 34)
    title = wrap(draw, headline, title_font, 1088)
    detail = wrap(draw, body, body_font, 1068)
    if len(title) > 2 or len(detail) > 2:
        raise ValueError(f"Text does not fit its reserved area: {headline}")
    for i, line in enumerate(title):
        draw.text((116, 223 + i * 107), line, font=title_font, fill=ivory, anchor="lt")
    for i, line in enumerate(detail):
        draw.text((120, 346 + (len(title) - 1) * 107 + i * 47),
                  line, font=body_font, fill=muted, anchor="lt")

    with Image.open(frame) as png:
        if png.size != SIZE or png.format != "PNG":
            raise ValueError(f"Expected a native iPhone 17 Pro Max PNG: {frame}")
        phone_w = 968
        phone_h = round(png.height * phone_w / png.width)
        phone = png.convert("RGB").resize((phone_w, phone_h), Image.Resampling.LANCZOS)
    x, y = (w - phone_w) // 2, 631
    mask = Image.new("L", phone.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, phone_w - 1, phone_h - 1), radius=86, fill=255)
    shadow = Image.new("L", SIZE)
    ImageDraw.Draw(shadow).rounded_rectangle((x-10, y+8, x+phone_w+10, y+phone_h+32), radius=96, fill=190)
    page.paste((2, 5, 3), (0, 0, w, h), shadow.filter(ImageFilter.GaussianBlur(24)))
    ImageDraw.Draw(page).rounded_rectangle((x-4, y-4, x+phone_w+3, y+phone_h+3), radius=90, fill="#676351")
    page.paste(phone, (x, y), mask)
    page.save(target, "PNG", optimize=True)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("reader", "playback", "draft", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    in_reader, in_playback = attachments(args.reader), attachments(args.playback)
    draft = json.loads(args.draft.read_bytes())
    if draft["releaseScope"] != "french-first":
        raise ValueError("French-first store copy is required")
    fr, = (x for x in draft["localizations"] if x["storeLocale"] == "fr-FR")
    copy = {row["id"]:row for row in fr["screenshots"]}
    # The local trial gate may show a fixture price. Replace that slide with
    # the real contents screen; only capture the trial gate for submission
    # once the selected French TestFlight build loads live storefront terms.
    copy["contents"] = {"headline":"Le livre en entier", "body":"Parcourez les 81 chapitres à votre rythme."}
    args.output.mkdir()
    evidence = []
    thumb_width = 206
    thumb_height = round(thumb_width * SIZE[1] / SIZE[0])
    sheet = Image.new("RGB", (3 * thumb_width + 4 * 18, 2 * thumb_height + 3 * 18), "#1B211D")
    for number, (state, label, name) in enumerate(SCENES, 1):
        frame = (in_reader | in_playback)[label]
        shot = copy[state]
        out = args.output / (name + ".png")
        compose(frame, shot["headline"], shot["body"], number, out)
        with Image.open(out) as check:
            if check.size != SIZE or check.mode != "RGB":
                raise ValueError("Invalid composite dimensions or color mode")
            thumb = check.resize((thumb_width, thumb_height), Image.Resampling.LANCZOS)
            row, col = divmod(number - 1, 3)
            sheet.paste(thumb, (18 + col*(thumb_width+18), 18 + row*(thumb_height+18)))
        evidence.append({"state":state, "capture":label, "source":str(frame), "sourceSHA256":digest(frame),
                         "file":out.name, "sha256":digest(out), "headline":shot["headline"], "body":shot["body"]})
    sheet.save(args.output / "preview.png", optimize=True)
    review = {"kind":"french-ios-store-screenshot-review", "locale":"fr-FR",
              "dimensions":list(SIZE), "mode":"RGB", "simulator": "iPhone 17 Pro Max",
              "draftSHA256":digest(args.draft), "screenshots":evidence,
              "trialGateExcludedUntilStorefrontVerified":True,
              "releaseCandidate":False, "nativeEditorialApproved":False, "uploaded":False}
    (args.output / "review.json").write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
