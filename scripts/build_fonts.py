#!/usr/bin/env python3
"""Build Rowan Code fonts from the original Noto Sans Mono CJK SC fonts.

Modified glyphs:
- lowercase i (cid63237): straight stem with enlarged curved tail, dot shifted left
- digit 0 (cid63180): round dot inside the counter
"""
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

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
        # i outline: straight stem with enlarged curved tail
        "i_outline": [
            ("moveTo", (313, -12)),
            ("curveTo", (341, -12), (358, -3), (382, 11)),
            ("lineTo", (368, 68)),
            ("curveTo", (353, 55), (340, 51), (327, 51)),
            ("curveTo", (299, 51), (282, 74), (282, 129)),
            ("lineTo", (282, 544)),
            ("lineTo", (190, 544)),
            ("lineTo", (190, 134)),
            ("curveTo", (190, 38), (240, -12), (313, -12)),
            ("closePath",),
        ],
        # round dot shifted left, centered on stem
        "dot": [
            ("moveTo", (236, 656)),
            ("curveTo", (273, 656), (300, 680), (300, 716)),
            ("curveTo", (300, 752), (273, 777), (236, 777)),
            ("curveTo", (199, 777), (172, 752), (172, 716)),
            ("curveTo", (172, 680), (199, 656), (236, 656)),
            ("closePath",),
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
        # i outline: straight stem with enlarged curved tail
        "i_outline": [
            ("moveTo", (322, -12)),
            ("curveTo", (363, -12), (384, -3), (418, 11)),
            ("lineTo", (394, 99)),
            ("curveTo", (379, 90), (367, 86), (355, 86)),
            ("curveTo", (328, 86), (308, 102), (308, 149)),
            ("lineTo", (308, 562)),
            ("lineTo", (160, 562)),
            ("lineTo", (160, 154)),
            ("curveTo", (160, 52), (219, -12), (322, -12)),
            ("closePath",),
        ],
        # round dot shifted left, centered on stem
        "dot": [
            ("moveTo", (234, 653)),
            ("curveTo", (286, 653), (322, 686), (322, 734)),
            ("curveTo", (322, 781), (286, 816), (234, 816)),
            ("curveTo", (182, 816), (146, 781), (146, 734)),
            ("curveTo", (146, 686), (182, 653), (234, 653)),
            ("closePath",),
        ],
        # dot inside 0: center x, center y, radius
        "zero_dot": (250, 362, 48),
    },
}


def draw_commands(pen, commands):
    for op, *args in commands:
        getattr(pen, op)(*args)


def build_i_outline(spec, glyphset):
    """Return a T2CharStringPen with the modified i outline drawn."""
    pen = T2CharStringPen(500, glyphset)
    draw_commands(pen, spec["i_outline"])
    draw_commands(pen, spec["dot"])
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

    bounds_pen = BoundsPen(glyphset)
    new_charstring.draw(bounds_pen)
    xmin = bounds_pen.bounds[0]
    hmtx[I_GLYPH] = (adv, xmin)

    add_zero_dot(f, spec)

    rename_font(f, spec)
    # All modified outlines stay within the original global FontBBox, so skip
    # fontTools' expensive full-font recalcFontBBox pass over 65k glyphs.
    f.recalcBBoxes = False
    f.save(spec["dst"])
    print(f"wrote {spec['dst']}")


if __name__ == "__main__":
    for spec in SPECS.values():
        build(spec)
