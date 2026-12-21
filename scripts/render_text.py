#!/usr/bin/env python3
"""Render a text file as an image using the latest Rowan Code font."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FONT = ROOT / "dist" / "RowanCode-Regular.otf"


def render(input_path, output_path, font_path, font_size=32, padding=24, line_spacing=1.4, background="white", color="black"):
    text = Path(input_path).read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines:
        lines = [""]

    font = ImageFont.truetype(str(font_path), font_size)
    ascent, descent = font.getmetrics()
    line_height = int(round((ascent + descent) * line_spacing))

    widths = []
    for line in lines:
        if not line:
            widths.append(0)
        else:
            widths.append(int(round(font.getlength(line))))
    max_width = max(widths) if widths else 0
    img_w = max_width + padding * 2
    img_h = line_height * len(lines) + padding * 2

    img = Image.new("RGB", (img_w, img_h), background)
    draw = ImageDraw.Draw(img)
    y = padding
    for line in lines:
        draw.text((padding, y), line, font=font, fill=color)
        y += line_height

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    print(f"wrote {output_path} ({img_w}x{img_h})")


def main():
    parser = argparse.ArgumentParser(description="Render a text file with Rowan Code")
    parser.add_argument("input", help="input text file")
    parser.add_argument("output", help="output image file (png, jpg, etc.)")
    parser.add_argument("--font", default=str(DEFAULT_FONT), help="font file (default: dist/RowanCode-Regular.otf)")
    parser.add_argument("--size", type=int, default=32, help="font size in pixels (default: 32)")
    parser.add_argument("--padding", type=int, default=24, help="padding in pixels (default: 24)")
    parser.add_argument("--line-spacing", type=float, default=1.4, help="line height multiplier (default: 1.4)")
    parser.add_argument("--background", default="white", help="background color (default: white)")
    parser.add_argument("--color", default="black", help="text color (default: black)")
    args = parser.parse_args()

    font_path = Path(args.font)
    if not font_path.exists():
        raise SystemExit(f"font not found: {font_path}")

    render(
        args.input,
        args.output,
        font_path,
        font_size=args.size,
        padding=args.padding,
        line_spacing=args.line_spacing,
        background=args.background,
        color=args.color,
    )


if __name__ == "__main__":
    main()
