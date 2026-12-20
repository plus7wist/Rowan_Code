#!/usr/bin/env python3
"""Build Rowan Code fonts from the original Noto Sans Mono CJK SC fonts.

Modified glyphs:
- lowercase i (cid63237): horizontal foot and top-left flag
- digit 0 (cid63180): round dot inside the counter
"""
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.recordingPen import RecordingPen

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "original"
DIST = ROOT / "dist"
DIST.mkdir(parents=True, exist_ok=True)

I_GLYPH = "cid63237"
ZERO_GLYPH = "cid63180"
KAPPA = 0.5523

FAMILY = "Rowan Code"

# Design parameters for the modified lowercase i.
# Coordinates are in font units (UPM 1000, advance width 500).
SPECS = {
    "regular": {
        "src": SRC / "NotoSansMonoCJKsc-Regular.otf",
        "dst": DIST / "RowanCode-Regular.otf",
        "style": "Regular",
        "ps_name": "RowanCode-Regular",
        "full_name": "Rowan Code Regular",
        # foot rectangle: x0, x1, y0, y1
        "foot": (110, 390, 0, 64),
        # stem rectangle: x0, x1, y0, y1
        "stem": (204, 296, 64, 544),
        # top-left flag rectangle: x0, x1, y0, y1 (thickness 56)
        "flag": (130, 230, 488, 544),
        # original round dot, kept unchanged
        "dot": [
            ("moveTo", (250, 656)),
            ("curveTo", (287, 656), (314, 680), (314, 716)),
            ("curveTo", (314, 752), (287, 777), (250, 777)),
            ("curveTo", (213, 777), (186, 752), (186, 716)),
            ("curveTo", (186, 680), (213, 656), (250, 656)),
        ],
        # dot inside 0: center x, center y, radius
        "zero_dot": (250, 357, 56),
    },
    "bold": {
        "src": SRC / "NotoSansMonoCJKsc-Bold.otf",
        "dst": DIST / "RowanCode-Bold.otf",
        "style": "Bold",
        "ps_name": "RowanCode-Bold",
        "full_name": "Rowan Code Bold",
        # foot rectangle: x0, x1, y0, y1
        "foot": (95, 405, 0, 84),
        # stem rectangle: x0, x1, y0, y1
        "stem": (176, 324, 84, 562),
        # top-left flag rectangle: x0, x1, y0, y1 (thickness 73)
        "flag": (110, 230, 489, 562),
        # original round dot, kept unchanged
        "dot": [
            ("moveTo", (250, 653)),
            ("curveTo", (302, 653), (338, 686), (338, 734)),
            ("curveTo", (338, 781), (302, 816), (250, 816)),
            ("curveTo", (198, 816), (162, 781), (162, 734)),
            ("curveTo", (162, 686), (198, 653), (250, 653)),
        ],
        # dot inside 0: center x, center y, radius
        "zero_dot": (250, 362, 48),
    },
}


def build_i_outline(spec, glyphset):
    """Return a T2CharStringPen with the modified i outline drawn."""
    fx0, fx1, fy0, fy1 = spec["foot"]
    sx0, sx1, sy0, sy1 = spec["stem"]
    tx0, tx1, ty0, ty1 = spec["flag"]

    # Merge foot, stem and top-left flag into one clean contour.
    # The flag overlaps the top of the stem, and the stem overlaps the foot.
    pen = T2CharStringPen(500, glyphset)
    pen.moveTo((fx0, fy0))
    pen.lineTo((fx1, fy0))
    pen.lineTo((fx1, fy1))
    pen.lineTo((sx1, fy1))
    pen.lineTo((sx1, sy1))
    pen.lineTo((tx0, ty1))
    pen.lineTo((tx0, ty0))
    pen.lineTo((sx0, ty0))
    pen.lineTo((sx0, fy1))
    pen.lineTo((fx0, fy1))
    pen.closePath()

    for op, *args in spec["dot"]:
        getattr(pen, op)(*args)
    pen.closePath()
    return pen


def add_zero_dot(f, spec):
    """Add a round dot inside the counter of digit 0."""
    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings
    glyphset = f.getGlyphSet()
    old_charstring = charstrings[ZERO_GLYPH]

    recording = RecordingPen()
    glyphset[ZERO_GLYPH].draw(recording)

    pen = T2CharStringPen(500, glyphset)
    for op, args in recording.value:
        getattr(pen, op)(*args)

    cx, cy, r = spec["zero_dot"]
    k = KAPPA * r
    pen.moveTo((cx, cy - r))
    pen.curveTo((cx + k, cy - r), (cx + r, cy - k), (cx + r, cy))
    pen.curveTo((cx + r, cy + k), (cx + k, cy + r), (cx, cy + r))
    pen.curveTo((cx - k, cy + r), (cx - r, cy + k), (cx - r, cy))
    pen.curveTo((cx - r, cy - k), (cx - k, cy - r), (cx, cy - r))
    pen.closePath()

    new_charstring = pen.getCharString()
    new_charstring.private = old_charstring.private
    charstrings[ZERO_GLYPH] = new_charstring


def rename_font(f, spec):
    name_table = f["name"]
    values = {
        1: FAMILY,
        2: spec["style"],
        3: f"1.000;PLUS7WIST;{spec['ps_name']}",
        4: spec["full_name"],
        6: spec["ps_name"],
    }
    for record in name_table.names:
        if record.nameID in values:
            record.string = values[record.nameID]

    cff = f["CFF "].cff
    cff.fontNames[0] = spec["ps_name"]
    top = cff.topDictIndex[0]
    top.FamilyName = FAMILY
    top.FullName = spec["full_name"]
    top.Weight = spec["style"]


def build(spec):
    f = TTFont(spec["src"])
    glyphset = f.getGlyphSet()
    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings
    hmtx = f["hmtx"]

    adv, _ = hmtx[I_GLYPH]
    pen = build_i_outline(spec, glyphset)
    new_charstring = pen.getCharString()
    old_charstring = charstrings[I_GLYPH]
    new_charstring.private = old_charstring.private
    charstrings[I_GLYPH] = new_charstring

    xmin = min(spec["foot"][0], spec["flag"][0])
    hmtx[I_GLYPH] = (adv, xmin)

    add_zero_dot(f, spec)

    rename_font(f, spec)
    f.save(spec["dst"])
    print(f"wrote {spec['dst']}")


if __name__ == "__main__":
    for spec in SPECS.values():
        build(spec)
