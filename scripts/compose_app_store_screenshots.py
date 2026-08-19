#!/usr/bin/env python3
"""Compose App Store marketing screenshots from XCTest attachments.

The input directory is expected to contain PNG files plus the manifest.json
produced by `xcresulttool export attachments`. The script keeps the captured
application UI intact and adds only App Store marketing copy around it.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


CANVAS_SIZE = (1242, 2688)
BACKGROUND = "#F3EFE3"
INK = "#233027"
SECONDARY_INK = "#5E685F"
GOLD = "#95741B"
CARD = "#F8F5EB"

SERIF_FONT = Path("/System/Library/Fonts/NewYork.ttf")
SANS_FONT = Path("/System/Library/Fonts/SFNS.ttf")


@dataclass(frozen=True)
class Slide:
    output_name: str
    attachment_prefix: str
    title: str
    subtitle: str | None


SLIDES = (
    Slide(
        "01-clearly-explained.png",
        "05-reader-interpretation",
        "The Tao Te Ching,\nClearly Explained",
        "Ancient wisdom for modern life.",
    ),
    Slide(
        "02-all-81-chapters.png",
        "02-contents",
        "Read All 81 Chapters",
        "Original passages with clear modern commentary.",
    ),
    Slide(
        "03-listen-chapter-by-chapter.png",
        "03-reader-original",
        "Listen Chapter by Chapter",
        "Calm English narration whenever you need it.",
    ),
    Slide(
        "04-wisdom-for-everyday-life.png",
        "01-today",
        "Wisdom for Everyday Life",
        "Explore simplicity, balance, and Wu Wei.",
    ),
    Slide(
        "05-offline-ad-free-unhurried.png",
        "04-reader-reveal",
        "Offline. Ad-Free. Unhurried.",
        None,
    ),
)


def load_attachment_map(source: Path) -> dict[str, Path]:
    manifest = json.loads((source / "manifest.json").read_text())
    attachments: dict[str, Path] = {}
    for test in manifest:
        for attachment in test.get("attachments", []):
            suggested = attachment.get("suggestedHumanReadableName", "")
            exported = attachment.get("exportedFileName")
            if not exported:
                continue
            prefix = suggested.split("_", 1)[0]
            attachments[prefix] = source / exported
    return attachments


def fitted_font(path: Path, text: str, max_size: int, min_size: int, max_width: int) -> ImageFont.FreeTypeFont:
    probe = Image.new("RGB", (1, 1))
    draw = ImageDraw.Draw(probe)
    longest_line = max(text.splitlines(), key=len)
    for size in range(max_size, min_size - 1, -1):
        font = ImageFont.truetype(str(path), size)
        box = draw.textbbox((0, 0), longest_line, font=font)
        if box[2] - box[0] <= max_width:
            return font
    return ImageFont.truetype(str(path), min_size)


def rounded_image(image: Image.Image, radius: int) -> Image.Image:
    result = image.convert("RGBA")
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, image.width, image.height), radius=radius, fill=255)
    result.putalpha(mask)
    return result


def compose(slide: Slide, source_image: Path, output: Path) -> None:
    canvas = Image.new("RGB", CANVAS_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(canvas)

    brand_font = ImageFont.truetype(str(SANS_FONT), 29)
    title_font = fitted_font(SERIF_FONT, slide.title, 88, 66, 1090)
    subtitle_font = (
        fitted_font(SANS_FONT, slide.subtitle, 36, 29, 1050)
        if slide.subtitle
        else None
    )

    brand = "CHANG DAO  ·  TAO TE CHING"
    brand_box = draw.textbbox((0, 0), brand, font=brand_font)
    brand_width = brand_box[2] - brand_box[0]
    draw.text(((CANVAS_SIZE[0] - brand_width) / 2, 82), brand, font=brand_font, fill=GOLD)
    draw.rounded_rectangle((566, 137, 676, 143), radius=3, fill=GOLD)

    title_top = 176 if "\n" in slide.title else 194
    draw.multiline_text(
        (CANVAS_SIZE[0] / 2, title_top),
        slide.title,
        font=title_font,
        fill=INK,
        anchor="ma",
        align="center",
        spacing=0,
    )

    if slide.subtitle and subtitle_font:
        title_box = draw.multiline_textbbox(
            (CANVAS_SIZE[0] / 2, title_top),
            slide.title,
            font=title_font,
            anchor="ma",
            align="center",
            spacing=0,
        )
        subtitle_y = title_box[3] + 33
        draw.text(
            (CANVAS_SIZE[0] / 2, subtitle_y),
            slide.subtitle,
            font=subtitle_font,
            fill=SECONDARY_INK,
            anchor="ma",
        )

    captured = Image.open(source_image).convert("RGB")
    screenshot_width = 1032
    screenshot_height = round(captured.height * screenshot_width / captured.width)
    captured = captured.resize((screenshot_width, screenshot_height), Image.Resampling.LANCZOS)
    captured = rounded_image(captured, radius=60)

    image_x = (CANVAS_SIZE[0] - screenshot_width) // 2
    image_y = 535

    shadow = Image.new("RGBA", CANVAS_SIZE, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle(
        (image_x - 3, image_y + 8, image_x + screenshot_width + 3, image_y + screenshot_height + 14),
        radius=64,
        fill=(35, 45, 37, 46),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), shadow)

    frame = Image.new("RGBA", (screenshot_width + 10, screenshot_height + 10), CARD)
    frame_mask = Image.new("L", frame.size, 0)
    ImageDraw.Draw(frame_mask).rounded_rectangle((0, 0, frame.width - 1, frame.height - 1), radius=65, fill=255)
    frame.putalpha(frame_mask)
    canvas.alpha_composite(frame, (image_x - 5, image_y - 5))
    canvas.alpha_composite(captured, (image_x, image_y))

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output, "PNG", optimize=True)


def prepare_iap_review_screenshot(source_image: Path, output: Path) -> None:
    """Create a clean, full-screen paywall image for App Review."""
    captured = Image.open(source_image).convert("RGB")
    rendered = ImageOps.fit(captured, CANVAS_SIZE, method=Image.Resampling.LANCZOS)
    output.parent.mkdir(parents=True, exist_ok=True)
    rendered.save(output, "PNG", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="xcresult attachment export directory")
    parser.add_argument("output", type=Path, help="destination directory")
    parser.add_argument("--iap-output", type=Path, help="optional full-access review screenshot")
    args = parser.parse_args()

    attachments = load_attachment_map(args.source)
    for slide in SLIDES:
        source_image = attachments.get(slide.attachment_prefix)
        if not source_image or not source_image.exists():
            raise FileNotFoundError(f"Missing screenshot attachment: {slide.attachment_prefix}")
        target = args.output / slide.output_name
        compose(slide, source_image, target)
        with Image.open(target) as rendered:
            if rendered.size != CANVAS_SIZE:
                raise ValueError(f"Unexpected output dimensions for {target}: {rendered.size}")
        print(target)

    if args.iap_output:
        gate_image = attachments.get("07-gate")
        if not gate_image or not gate_image.exists():
            raise FileNotFoundError("Missing screenshot attachment: 07-gate")
        prepare_iap_review_screenshot(gate_image, args.iap_output)
        print(args.iap_output)


if __name__ == "__main__":
    main()
