#!/usr/bin/env python3
"""Render all characters whose advance width was normalized in Rowan Code.

Each character is placed in a cell whose width equals its new advance width,
with a light border around the cell, so overflow or alignment problems are
visible. Output is split into pages for Regular and Bold under
examples/modified_chars/.
"""
import argparse
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
ORIGINAL = ROOT / "original"

WEIGHTS = {
    "regular": (
        ORIGINAL / "NotoSansMonoCJKsc-Regular.otf",
        DIST / "RowanCode-Regular.otf",
        "Rowan Code Regular",
    ),
    "bold": (
        ORIGINAL / "NotoSansMonoCJKsc-Bold.otf",
        DIST / "RowanCode-Bold.otf",
        "Rowan Code Bold",
    ),
}


def modified_codepoints(original_path, font_path):
    original = TTFont(original_path, lazy=True)
    font = TTFont(font_path, lazy=True)
    orig_cmap = original.getBestCmap()
    new_cmap = font.getBestCmap()
    orig_hmtx = original["hmtx"]
    new_hmtx = font["hmtx"]

    codepoints = []
    advances = {}
    for cp, orig_glyph in orig_cmap.items():
        new_glyph = new_cmap.get(cp)
        if new_glyph is None:
            continue
        old_adv = orig_hmtx[orig_glyph][0]
        new_adv = new_hmtx[new_glyph][0]
        if old_adv != new_adv:
            codepoints.append(cp)
            advances[cp] = new_adv
    return sorted(codepoints), advances


def pack_pages(codepoints, advances, font_size, max_width, page_chars):
    pages = []
    for start in range(0, len(codepoints), page_chars):
        chunk = codepoints[start:start + page_chars]
        rows = []
        row = []
        row_width = 0
        for cp in chunk:
            cell_width = max(1, round(font_size * advances[cp] / 1000))
            if row and row_width + cell_width > max_width:
                rows.append(row)
                row = []
                row_width = 0
            row.append((cp, cell_width))
            row_width += cell_width
        if row:
            rows.append(row)
        pages.append(rows)
    return pages


def render_weight(weight, args):
    original_path, font_path, label = WEIGHTS[weight]
    if not font_path.exists():
        raise SystemExit(f"font not found: {font_path}")
    codepoints, advances = modified_codepoints(original_path, font_path)
    if not codepoints:
        raise SystemExit(f"no modified codepoints found for {weight}")

    font = ImageFont.truetype(
        str(font_path),
        args.size,
        layout_engine=ImageFont.Layout.BASIC,
    )
    ascent, descent = font.getmetrics()
    row_height = ascent + descent + 8
    header_height = 28
    page_width = args.page_width + args.padding * 2
    try:
        label_font = ImageFont.load_default(size=16)
    except TypeError:
        label_font = ImageFont.load_default()

    pages = pack_pages(
        codepoints,
        advances,
        args.size,
        args.page_width,
        args.page_chars,
    )
    out_dir = Path(args.output_dir) / weight
    out_dir.mkdir(parents=True, exist_ok=True)

    for page_index, rows in enumerate(pages, 1):
        page_chars = sum(len(row) for row in rows)
        first_cp = rows[0][0][0]
        last_cp = rows[-1][-1][0]
        height = (
            args.padding * 2
            + header_height
            + len(rows) * row_height
        )
        image = Image.new("RGB", (page_width, height), "white")
        draw = ImageDraw.Draw(image)
        header = (
            f"{label} | page {page_index}/{len(pages)} | "
            f"{page_chars} chars | U+{first_cp:04X}..U+{last_cp:04X}"
        )
        draw.text(
            (args.padding, args.padding),
            header,
            font=label_font,
            fill=(60, 60, 60),
        )

        y = args.padding + header_height
        for row in rows:
            x = args.padding
            for cp, cell_width in row:
                draw.rectangle(
                    [x, y, x + cell_width - 1, y + row_height - 1],
                    outline=(225, 225, 225),
                )
                draw.text(
                    (x, y + 4 + ascent),
                    chr(cp),
                    font=font,
                    fill="black",
                    anchor="ls",
                )
                x += cell_width
            y += row_height

        out_path = out_dir / f"page-{page_index:02d}.png"
        image.save(out_path)
        print(f"wrote {out_path} ({page_width}x{height}, {page_chars} chars)")

    print(f"{weight}: {len(codepoints)} modified codepoints, {len(pages)} pages")


def main():
    parser = argparse.ArgumentParser(
        description="Render all characters with normalized advance widths"
    )
    parser.add_argument(
        "--weight",
        choices=("regular", "bold", "both"),
        default="both",
        help="font weight to render (default: both)",
    )
    parser.add_argument(
        "--size", type=int, default=32, help="font size in pixels (default: 32)"
    )
    parser.add_argument(
        "--page-width",
        type=int,
        default=1800,
        help="maximum grid width in pixels (default: 1800)",
    )
    parser.add_argument(
        "--page-chars",
        type=int,
        default=2048,
        help="maximum characters per page (default: 2048)",
    )
    parser.add_argument(
        "--padding", type=int, default=24, help="page padding (default: 24)"
    )
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "examples" / "modified_chars"),
        help="output directory (default: examples/modified_chars)",
    )
    args = parser.parse_args()

    weights = ("regular", "bold") if args.weight == "both" else (args.weight,)
    for weight in weights:
        render_weight(weight, args)


if __name__ == "__main__":
    main()
