#!/usr/bin/env python3
"""从文本文件渲染 Rowan Code 图片。

文件头部（第一个空行之前）支持以下命令：
- @font PATH：主要渲染字体（Regular）
- @font-compare PATH：比较字体，可选；存在时两列渲染

正文中支持：
- @bold：后续行使用粗体
- @regular：后续行使用常规字体
"""

import argparse
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DEFAULT_FONT = DIST / "RowanCode-Regular.otf"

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
except TypeError:
    LABEL = ImageFont.load_default()


def cell_width(ch):
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def load_font(path, size):
    return ImageFont.truetype(str(path), size, layout_engine=ImageFont.Layout.BASIC)


def draw_text_row(draw, font, x, baseline, text, fill=FG):
    cell = font.size // 2
    for ch in text:
        draw.text((x, baseline), ch, font=font, fill=fill, anchor="ls")
        x += cell_width(ch) * cell


def resolve_font_path(value, source_dir):
    path = Path(value)
    if path.is_absolute():
        return path
    if path.exists():
        return path.resolve()
    candidate = source_dir / path
    if candidate.exists():
        return candidate.resolve()
    return path


def bold_font_path(path):
    path = Path(path)
    if "Bold" in path.stem:
        return path
    candidates = []
    if "Regular" in path.stem:
        candidates.append(path.with_name(path.name.replace("Regular", "Bold")))
    if "regular" in path.stem:
        candidates.append(path.with_name(path.name.replace("regular", "Bold")))
    candidates.extend(
        (
            path.with_name(f"{path.stem}-Bold{path.suffix}"),
            path.with_name(f"{path.stem}Bold{path.suffix}"),
        )
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise SystemExit(f"bold font not found for: {path}")


def parse_source(input_path):
    source = Path(input_path).read_text(encoding="utf-8")
    raw_lines = source.splitlines()

    config = {"font": None, "font_compare": None}
    index = 0
    while index < len(raw_lines):
        raw = raw_lines[index]
        if raw.strip() == "":
            index += 1
            break
        content = raw.split("#", 1)[0].strip()
        if not content:
            index += 1
            continue
        parts = content.split(None, 1)
        command = parts[0]
        argument = parts[1].strip() if len(parts) > 1 else ""
        if command == "@font":
            if not argument:
                raise SystemExit("@font requires a font path")
            config["font"] = argument
        elif command == "@font-compare":
            if not argument:
                raise SystemExit("@font-compare requires a font path")
            config["font_compare"] = argument
        else:
            raise SystemExit(f"unknown header command: {raw}")
        index += 1

    lines = []
    style = "regular"
    for raw in raw_lines[index:]:
        if raw.strip().startswith("@"):
            directive = raw.split("#", 1)[0].strip()
            if directive == "@bold":
                style = "bold"
                continue
            if directive == "@regular":
                style = "regular"
                continue
        lines.append((style, raw))

    while lines and not lines[-1][1].strip():
        lines.pop()
    if not lines:
        lines = [("regular", "")]
    return config, lines


def render(input_path, output_path, size=22):
    config, lines = parse_source(input_path)
    source_dir = Path(input_path).resolve().parent

    main_value = config["font"] or str(DEFAULT_FONT)
    main_path = resolve_font_path(main_value, source_dir)
    if not main_path.exists():
        raise SystemExit(f"font not found: {main_path}")

    compare_path = None
    if config["font_compare"]:
        compare_path = resolve_font_path(config["font_compare"], source_dir)
        if not compare_path.exists():
            raise SystemExit(f"compare font not found: {compare_path}")

    font_cache = {}

    def get_font(role, style):
        key = (role, style)
        if key not in font_cache:
            base = compare_path if role == "compare" else main_path
            if base is None:
                raise SystemExit("missing compare font")
            if style == "bold":
                base = bold_font_path(base)
            font_cache[key] = base
        return font_cache[key]

    styles_used = sorted({style for style, _ in lines})
    roles = ["main"] + (["compare"] if compare_path else [])
    ascent = 0
    descent = 0
    for role in roles:
        for style in styles_used:
            font = load_font(get_font(role, style), size)
            a, d = font.getmetrics()
            ascent = max(ascent, a)
            descent = max(descent, d)
    line_advance = ascent + descent + 6

    cell = size // 2
    max_cells = max(sum(cell_width(ch) for ch in text) for _, text in lines)
    panel_w = max(PANEL_W, max_cells * cell + 44)
    compare = compare_path is not None
    if compare:
        width = PAD * 2 + panel_w * 2 + GAP
    else:
        width = PAD * 2 + panel_w
    height = PAD + HEADER_H + 18 + line_advance * len(lines) + PAD

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    def family_name(path):
        return load_font(path, size).getname()[0]

    def draw_panel(x, role, header, header_color):
        draw.rounded_rectangle(
            [x, PAD, x + panel_w, PAD + HEADER_H],
            radius=8,
            fill=PANEL_BG,
            outline=PANEL_OUTLINE,
        )
        draw.text((x + 12, PAD + 10), header, font=LABEL, fill=header_color)
        yy = PAD + HEADER_H + 18
        for style, text in lines:
            font = load_font(get_font(role, style), size)
            draw_text_row(draw, font, x + 22, yy + ascent, text)
            yy += line_advance

    if compare:
        draw_panel(PAD, "compare", family_name(compare_path), BEFORE_COLOR)
        draw_panel(PAD + panel_w + GAP, "main", family_name(main_path), AFTER_COLOR)
    else:
        draw_panel(PAD, "main", family_name(main_path), AFTER_COLOR)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = img.quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    img.save(output_path, optimize=True)
    print(f"wrote {output_path} ({width}x{height}, {output_path.stat().st_size} bytes)")


def main():
    parser = argparse.ArgumentParser(description="Render text with Rowan Code")
    parser.add_argument("input", help="input text file")
    parser.add_argument("output", help="output image file (png, jpg, etc.)")
    parser.add_argument(
        "--size", type=int, default=22, help="font size in pixels (default: 22)"
    )
    args = parser.parse_args()
    render(args.input, args.output, size=args.size)


if __name__ == "__main__":
    main()
