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
PANEL_W = 580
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

CODE_SIZE = 22

# 一段逻辑完整的 C 代码；主体用 Regular，末尾少量行用 Bold 展示字重。
CODE_ROWS = (
    ("Reg", "#include <stdio.h>"),
    ("Reg", "/* I/O 统计：“空行”跳过 → 返回结果 ≤ 0 项 */"),
    ("Reg", "static int next_line(int ch, int prev);"),
    ("Reg", "int main(void) {"),
    ("Reg", "    unsigned mask = ~0u;"),
    ("Reg", "    int i = 0, j = 0, ch, prev = '\\n';"),
    ("Reg", "    while ((ch = getchar()) != EOF) {"),
    ("Reg", "        if (next_line(ch, prev)) j++;"),
    ("Reg", "        if (ch > 0 && ch < 128) mask -= ch;"),
    ("Reg", "        prev = ch;"),
    ("Reg", "    }"),
    ("Reg", "    printf(\"┌──┬─────┐\\n\");"),
    ("Reg", "    for (i = 0; i < j; i++)"),
    ("Reg", "        printf(\"│ %d │ %u │\\n\", i, mask);"),
    ("Reg", "    printf(\"└──┴─────┘\\n\");"),
    ("Reg", "    return 0;"),
    ("Reg", "}"),
    ("Bold", "static int next_line(int ch, int prev) {"),
    ("Bold", "    return ch == '\\n' && prev != '\\n';"),
    ("Bold", "}"),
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
    _, _, row_h = row_metrics(CODE_SIZE)
    content_h = row_h * len(CODE_ROWS)
    height = PAD + HEADER_H + 18 + content_h + PAD + 30
    width = PAD * 2 + PANEL_W * 2 + GAP

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    paths = {
        "Reg": (WEIGHTS[0][1], WEIGHTS[0][2]),
        "Bold": (WEIGHTS[1][1], WEIGHTS[1][2]),
    }

    def render_panel(x, header, header_color, after):
        draw.rounded_rectangle(
            [x, PAD, x + PANEL_W, PAD + HEADER_H],
            radius=8,
            fill=PANEL_BG,
            outline=PANEL_OUTLINE,
        )
        draw.text((x + 12, PAD + 10), header, font=LABEL, fill=header_color)
        yy = PAD + HEADER_H + 18
        ascent, _, _ = row_metrics(CODE_SIZE)
        for weight_label, text in CODE_ROWS:
            before_path, after_path = paths[weight_label]
            path = after_path if after else before_path
            font = load_font(path, CODE_SIZE)
            draw_text_row(draw, font, x + 22, yy + ascent, text)
            yy += row_h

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
