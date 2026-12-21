#!/usr/bin/env python3
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "original"
EX = ROOT / "examples" / "fonts"
OUT = ROOT / "examples" / "i-foot-preview.png"

label_path = "original/NotoSansMonoCJKsc-Regular.otf"
try:
    label_font = ImageFont.truetype(label_path, 20)
except Exception:
    label_font = ImageFont.load_default()

lines = [
    "iiii llll 1111 IIII ||||",
    "mini film fill hill bill",
    "The quick brown fox jumps",
    "Mimir Illinois liiil iIi1",
]
text_size = 44
col_w, pad = 720, 20
row_h = 30 + len(lines) * 60 + 20
W = pad + 2 * col_w + pad
H = pad + 2 * row_h + pad
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

blocks = [
    (0, 0, "Original Regular", ORIG / "NotoSansMonoCJKsc-Regular.otf"),
    (1, 0, "Tweaked Regular (i with foot)", EX / "NotoSansMonoCJKsc-Regular-i-foot.otf"),
    (0, 1, "Original Bold", ORIG / "NotoSansMonoCJKsc-Bold.otf"),
    (1, 1, "Tweaked Bold (i with foot)", EX / "NotoSansMonoCJKsc-Bold-i-foot.otf"),
]
for col, row, label, path in blocks:
    x = pad + col * col_w
    y = pad + row * row_h
    d.text((x, y), label, font=label_font, fill=(80, 80, 80))
    f = ImageFont.truetype(str(path), text_size)
    yy = y + 32
    for ln in lines:
        d.text((x, yy), ln, font=f, fill="black")
        yy += 60

img.save(OUT)
print("wrote", OUT, img.size)
