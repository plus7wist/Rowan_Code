#!/usr/bin/env python3
"""绘制 Rowan Code 各特性的修复前后对比图。

所有图片都使用 original/ 中的 Noto Sans Mono CJK SC 原字体（修复前）
和 dist/ 中的新构建 Rowan Code 字体（修复后）绘制。
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ORIGINAL = ROOT / "original"
DIST = ROOT / "dist"
EXAMPLES = ROOT / "examples"

PAD = 28
GAP = 40
BG = (16, 18, 22)
FG = (232, 235, 238)
MUTED = (150, 156, 166)
BEFORE_COLOR = (255, 145, 130)
AFTER_COLOR = (130, 235, 170)

try:
    LABEL = ImageFont.load_default(size=17)
    SMALL = ImageFont.load_default(size=13)
except TypeError:
    LABEL = ImageFont.load_default()
    SMALL = LABEL

WEIGHTS = (
    (
        "Regular",
        ORIGINAL / "NotoSansMonoCJKsc-Regular.otf",
        DIST / "RowanCode-Regular.otf",
    ),
    (
        "Bold",
        ORIGINAL / "NotoSansMonoCJKsc-Bold.otf",
        DIST / "RowanCode-Bold.otf",
    ),
)


def cell_width(ch):
    # 按默认终端排版：只有 W/F 类字符占两格。
    # 示例字符避开了仍保持全宽的共用字形特例。
    import unicodedata

    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def text_cells(text):
    return sum(cell_width(ch) for ch in text)


def load_font(path, size):
    return ImageFont.truetype(
        str(path), size, layout_engine=ImageFont.Layout.BASIC
    )


def row_metrics(size):
    regular = load_font(DIST / "RowanCode-Regular.otf", size)
    ascent, descent = regular.getmetrics()
    return ascent, descent, ascent + descent + 10


def draw_text_row(draw, font, x, baseline, text, fill=FG, show_grid=False):
    cell = font.size // 2
    for ch in text:
        w = cell_width(ch)
        if show_grid:
            draw.rectangle(
                [x, baseline - 36, x + w * cell - 1, baseline + 12],
                outline=(52, 58, 68),
            )
        draw.text((x, baseline), ch, font=font, fill=fill, anchor="ls")
        x += w * cell


def feature_rows(feature):
    if feature == "i":
        return [
            (96, "iii lll illi"),
            (32, "mini film fill hill bill Illinois Mimir"),
        ]
    if feature == "I":
        return [
            (88, "IIII IIII iIi I1"),
            (32, "Mimir Illinois liiil iIi1"),
        ]
    if feature == "0":
        return [
            (96, "00 OO 0O 01230"),
            (32, "00 OO 0O0 0123456789 100 200 300"),
        ]
    if feature == "cjk":
        return [
            (112, "口国永田回日龍"),
            (36, "中文等宽字体，统一圆角处理。"),
        ]
    raise ValueError(feature)


FEATURES = {
    "i": ("i_before_after.png", "i glyph"),
    "I": ("I_before_after.png", "I glyph"),
    "0": ("zero_before_after.png", "0 glyph"),
    "cjk": ("cjk_rounding_before_after.png", "CJK rounding"),
}


def render_feature(feature):
    filename, title = FEATURES[feature]
    rows = feature_rows(feature)

    max_row_width = 0
    for size, text in rows:
        max_row_width = max(max_row_width, text_cells(text) * (size // 2))
    panel_w = max(max_row_width + 32, 620)

    header_h = 42
    y = PAD + 62
    height_items = []
    for weight, _, _ in WEIGHTS:
        height_items.append(("label", 24))
        for size, _ in rows:
            ascent, descent, row_h = row_metrics(size)
            height_items.append(("row", row_h))
        height_items.append(("gap", 18))
    content_h = sum(h for _, h in height_items)
    img_h = y + content_h + PAD
    img_w = PAD * 2 + panel_w * 2 + GAP

    img = Image.new("RGB", (img_w, img_h), BG)
    draw = ImageDraw.Draw(img)

    def render_panel(x, header, header_color, font_paths):
        yy = PAD
        draw.rounded_rectangle(
            [x, yy, x + panel_w, yy + header_h],
            radius=8,
            fill=(24, 28, 35),
            outline=(48, 54, 64),
        )
        draw.text((x + 14, yy + 11), header, font=LABEL, fill=header_color)
        yy += 62
        for (weight, _, _), path in zip(WEIGHTS, font_paths):
            draw.text((x + 4, yy), weight, font=SMALL, fill=MUTED)
            yy += 24
            for size, text in rows:
                ascent, descent, row_h = row_metrics(size)
                font = load_font(path, size)
                baseline = yy + ascent
                draw_text_row(draw, font, x + 16, baseline, text)
                yy += row_h
            yy += 18
        return yy

    render_panel(
        PAD,
        f"Before · {title}",
        BEFORE_COLOR,
        [path for _, path, _ in WEIGHTS],
    )
    render_panel(
        PAD + panel_w + GAP,
        f"After · {title}",
        AFTER_COLOR,
        [path for _, _, path in WEIGHTS],
    )

    out_path = EXAMPLES / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"wrote {out_path} ({img_w}x{img_h})")


def render_width_fix():
    filename = "width_fix_before_after.png"
    size = 32
    cell = size // 2
    before_font = load_font(ORIGINAL / "NotoSansMonoCJKsc-Regular.otf", size)
    after_font = load_font(DIST / "RowanCode-Regular.otf", size)

    wget_lines = [
        "HTTP request sent, awaiting response... 200 OK",
        "Length: 2014889512 (1.9G) [application/octet-stream]",
        "Saving to: ‘LLVM-23.1.7-Linux-X64.tar.xz’",
    ]
    inner = 32

    def box(content):
        pad = inner - text_cells(content)
        assert pad >= 0, (content, text_cells(content))
        return "│ " + content + " " * pad + " │"

    tui_lines = [
        "┌" + "─" * (inner + 2) + "┐",
        box("build:  " + "█" * 11 + "░" * 8 + "  60%"),
        box("status: ● ○ ■ □ ▲ ▼ ★ ☆ ⚠"),
        box("path:   src/main.rs → build/app"),
        "└" + "─" * (inner + 2) + "┘",
    ]
    groups = [
        ("Punctuation", "‘ ’ “ ” … – — ‐ ― ‖ † ‡ ‥ ※"),
        ("Latin-1 symbols", "§ ± ¶ × ÷"),
        ("Arrows", "← ↑ → ↓ ↔ ↕ ↖ ↗ ↘ ↙ ⇒ ⇐ ⇄ ⇅"),
        ("Math", "∀ ∂ ∃ ∈ ∏ ∑ √ ∞ ≤ ≥ ≠ ± × ÷"),
        ("Box / Block", "─ │ ┌ ┐ └ ┘ ├ ┤ ┬ ┴ ┼ █ ▀ ▄ ░ ▒ ▓ ▖ ▗ ▘ ▝"),
        ("Geometric", "■ □ ▲ ▼ ▶ ◀ ● ○ ◆ ◇ ◈ ◉"),
        ("Misc symbols", "★ ☆ ☀ ☁ ☎ ☏ ♠ ♣ ♥ ♦ ♀ ♂ ⚠ ⌘ ⏎"),
    ]

    max_cells = 0
    for line in wget_lines + tui_lines:
        max_cells = max(max_cells, text_cells(line))
    for _, chars in groups:
        max_cells = max(max_cells, text_cells(chars))
    panel_w = max(max_cells * cell + 24, 620)
    img_w = PAD * 2 + panel_w * 2 + GAP
    img_h = PAD * 2 + 62 + (24 + 3 * 42 + 18) + (24 + 5 * 42 + 18)
    img_h += 26 + len(groups) * 42

    img = Image.new("RGB", (img_w, img_h), BG)
    draw = ImageDraw.Draw(img)

    def render_panel(x, header, header_color, font):
        yy = PAD
        draw.rounded_rectangle(
            [x, yy, x + panel_w, yy + 42],
            radius=8,
            fill=(24, 28, 35),
            outline=(48, 54, 64),
        )
        draw.text((x + 14, yy + 11), header, font=LABEL, fill=header_color)
        yy += 62
        for label, lines in (
            ("wget output", wget_lines),
            ("Box drawing / block elements / symbols in a TUI", tui_lines),
        ):
            draw.text((x + 4, yy), label, font=SMALL, fill=MUTED)
            yy += 24
            for line in lines:
                draw_text_row(draw, font, x + 8, yy + 28, line)
                yy += 42
            yy += 18
        draw.text(
            (x + 4, yy),
            "Fixed character set (cell boundaries shown)",
            font=SMALL,
            fill=MUTED,
        )
        yy += 26
        for label, chars in groups:
            draw.text((x + 4, yy + 24), label, font=SMALL, fill=MUTED)
            draw_text_row(
                draw, font, x + 170, yy + 28, chars, show_grid=True
            )
            yy += 42
        return yy

    render_panel(PAD, "Before · width fix", BEFORE_COLOR, before_font)
    render_panel(
        PAD + panel_w + GAP, "After · width fix", AFTER_COLOR, after_font
    )

    out_path = EXAMPLES / filename
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    print(f"wrote {out_path} ({img_w}x{img_h})")


def main():
    for feature in FEATURES:
        render_feature(feature)
    render_width_fix()


if __name__ == "__main__":
    main()
