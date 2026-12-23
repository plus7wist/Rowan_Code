#!/usr/bin/env python3
"""绘制 README 使用的紧凑改动预览图并压缩文件体积。"""
from pathlib import Path
import unicodedata

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = ROOT / "original"
DIST = ROOT / "dist"
OUT_PATH = ROOT / "rowan-code-preview.png"

PAD = 20
GAP = 32
HEADER_H = 40
PANEL_W = 564
BG = (16, 18, 22)
PANEL_BG = (24, 28, 35)
PANEL_OUTLINE = (48, 54, 64)
FG = (232, 235, 238)
MUTED = (150, 156, 166)
BEFORE_COLOR = (255, 145, 130)
AFTER_COLOR = (130, 235, 170)

try:
    LABEL = ImageFont.load_default(size=15)
    SMALL = ImageFont.load_default(size=12)
except TypeError:
    LABEL = ImageFont.load_default()
    SMALL = LABEL

WEIGHTS = (
    (
        "Reg",
        ORIGINAL / "NotoSansMonoCJKsc-Regular.otf",
        DIST / "RowanCode-Regular.otf",
    ),
    (
        "Bold",
        ORIGINAL / "NotoSansMonoCJKsc-Bold.otf",
        DIST / "RowanCode-Bold.otf",
    ),
)

# (小标题, [Regular 行, Bold 行])，每行是 (字号, 文本)。
BLOCKS = (
    (
        "i / I / 0 glyph changes",
        (
            ((48, "iii III 000 O0O 1lI"),),
            ((48, "iii III 000 O0O 1lI"),),
        ),
    ),
    (
        "CJK uniform rounding",
        (
            ((44, "口国永田回日龍"),),
            ((44, "口国永田回日龍"),),
        ),
    ),
    (
        "Half-width symbols & terminal alignment",
        (
            (
                (24, "‘ ’ “ ” … — ± × ÷ ≤ ≥ ≠ ∞ ∀ ∑ √"),
                (24, "src/main.rs → build/app  ┌──┐ ● ○ ■ □"),
            ),
            (
                (24, "‘ ’ “ ” … — ± × ÷ ≤ ≥ ≠ ∞ ∀ ∑ √"),
                (24, "src/main.rs → build/app  ┌──┐ ● ○ ■ □"),
            ),
        ),
    ),
)


def cell_width(ch):
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def load_font(path, size):
    return ImageFont.truetype(
        str(path), size, layout_engine=ImageFont.Layout.BASIC
    )


def draw_text_row(draw, font, x, baseline, text, fill=FG):
    cell = font.size // 2
    for ch in text:
        draw.text((x, baseline), ch, font=font, fill=fill, anchor="ls")
        x += cell_width(ch) * cell


def row_metrics(size):
    regular = load_font(DIST / "RowanCode-Regular.otf", size)
    ascent, descent = regular.getmetrics()
    return ascent, descent, ascent + descent + 6


def render():
    height = PAD + HEADER_H + 18
    for _, weight_rows in BLOCKS:
        height += 20 + 12
        for rows in weight_rows:
            for size, _ in rows:
                height += row_metrics(size)[2]
    height += PAD - 12 + 30
    width = PAD * 2 + PANEL_W * 2 + GAP

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    def render_panel(x, header, header_color, after):
        draw.rounded_rectangle(
            [x, PAD, x + PANEL_W, PAD + HEADER_H],
            radius=8,
            fill=PANEL_BG,
            outline=PANEL_OUTLINE,
        )
        draw.text((x + 12, PAD + 10), header, font=LABEL, fill=header_color)
        yy = PAD + HEADER_H + 18
        for label, weight_rows in BLOCKS:
            draw.text((x + 4, yy), label, font=SMALL, fill=MUTED)
            yy += 20
            for weight_label, before_path, after_path in WEIGHTS:
                path = after_path if after else before_path
                start_y = yy
                for size, text in weight_rows[
                    0 if weight_label == "Reg" else 1
                ]:
                    ascent, _, row_h = row_metrics(size)
                    font = load_font(path, size)
                    draw_text_row(draw, font, x + 68, yy + ascent, text)
                    yy += row_h
                draw.text(
                    (x + 8, start_y + 18), weight_label, font=SMALL, fill=MUTED
                )
            yy += 12

    render_panel(PAD, "Before · Noto Sans Mono CJK SC", BEFORE_COLOR, False)
    render_panel(PAD + PANEL_W + GAP, "After · Rowan Code", AFTER_COLOR, True)
    draw.text(
        (PAD, height - PAD - 12),
        "Metadata: marked as monospaced · fontconfig / Pango / GNOME Console",
        font=SMALL,
        fill=MUTED,
    )

    img = img.quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    img.save(OUT_PATH, optimize=True)
    print(f"wrote {OUT_PATH} ({width}x{height}, {OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    render()
