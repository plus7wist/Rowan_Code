#!/usr/bin/env python3
"""Build Rowan Code fonts from the original Noto Sans Mono CJK SC fonts.

Modified glyphs:
- lowercase i (cid63237): curved tail, rounded top flag, dot shifted right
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
        # i outline: curved tail + rounded top flag, drawn as Bezier segments
        "i_outline": [
            ("moveTo", (352, -12)),
            ("curveTo", (366, -12), (374, -3), (386, 10)),
            ("lineTo", (379, 60)),
            ("curveTo", (371, 49), (365, 45), (359, 45)),
            ("curveTo", (345, 45), (336, 65), (336, 114)),
            ("lineTo", (336, 544)),
            ("lineTo", (182, 544)),
            ("curveTo", (164, 544), (150, 529), (150, 512)),
            ("curveTo", (150, 495), (164, 480), (182, 480)),
            ("lineTo", (244, 480)),
            ("lineTo", (244, 119)),
            ("curveTo", (244, 34), (294, -12), (352, -12)),
            ("closePath",),
        ],
        # round dot shifted right by 40
        "dot": [
            ("moveTo", (290, 656)),
            ("curveTo", (327, 656), (354, 680), (354, 716)),
            ("curveTo", (354, 752), (327, 777), (290, 777)),
            ("curveTo", (253, 777), (226, 752), (226, 716)),
            ("curveTo", (226, 680), (253, 656), (290, 656)),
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
        # i outline: curved tail + rounded top flag, drawn as Bezier segments
        "i_outline": [
            ("moveTo", (372, -12)),
            ("curveTo", (394, -12), (406, -3), (424, 10)),
            ("lineTo", (411, 90)),
            ("curveTo", (403, 82), (396, 78), (390, 78)),
            ("curveTo", (375, 78), (364, 93), (364, 135)),
            ("lineTo", (364, 562)),
            ("lineTo", (172, 562)),
            ("curveTo", (149, 562), (130, 544), (130, 520)),
            ("curveTo", (130, 496), (149, 478), (172, 478)),
            ("lineTo", (216, 478)),
            ("lineTo", (216, 141)),
            ("curveTo", (216, 47), (275, -12), (372, -12)),
            ("closePath",),
        ],
        # round dot shifted right by 40
        "dot": [
            ("moveTo", (290, 653)),
            ("curveTo", (342, 653), (378, 686), (378, 734)),
            ("curveTo", (378, 781), (342, 816), (290, 816)),
            ("curveTo", (238, 816), (202, 781), (202, 734)),
            ("curveTo", (202, 686), (238, 653), (290, 653)),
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
    f.save(spec["dst"])
    print(f"wrote {spec['dst']}")


if __name__ == "__main__":
    for spec in SPECS.values():
        build(spec)
