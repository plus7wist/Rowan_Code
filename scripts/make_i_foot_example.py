#!/usr/bin/env python3
"""Generate example fonts with a horizontal foot added to lowercase i."""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "original"
OUT = ROOT / "examples" / "fonts"
OUT.mkdir(parents=True, exist_ok=True)

I_GLYPH = "cid63237"

# (source, output, foot_xmin, foot_xmax, foot_top, stem_xmin, stem_xmax, stem_top, dot)
SPECS = {
    "regular": dict(
        src="NotoSansMonoCJKsc-Regular.otf",
        dst="NotoSansMonoCJKsc-Regular-i-foot.otf",
        foot=(110, 390, 64),
        stem=(204, 296, 544),
        dot=[
            ("moveTo", (250, 656)),
            ("curveTo", (287, 656), (314, 680), (314, 716)),
            ("curveTo", (314, 752), (287, 777), (250, 777)),
            ("curveTo", (213, 777), (186, 752), (186, 716)),
            ("curveTo", (186, 680), (213, 656), (250, 656)),
        ],
    ),
    "bold": dict(
        src="NotoSansMonoCJKsc-Bold.otf",
        dst="NotoSansMonoCJKsc-Bold-i-foot.otf",
        foot=(95, 405, 84),
        stem=(176, 324, 562),
        dot=[
            ("moveTo", (250, 653)),
            ("curveTo", (302, 653), (338, 686), (338, 734)),
            ("curveTo", (338, 781), (302, 816), (250, 816)),
            ("curveTo", (198, 816), (162, 781), (162, 734)),
            ("curveTo", (162, 686), (198, 653), (250, 653)),
        ],
    ),
}


def add_foot(font_path: Path, out_path: Path, spec: dict) -> None:
    f = TTFont(font_path)
    cff = f["CFF "].cff
    top = cff.topDictIndex[0]
    charstrings = top.CharStrings
    glyphset = f.getGlyphSet()
    hmtx = f["hmtx"]
    adv, _ = hmtx[I_GLYPH]

    fx0, fx1, ftop = spec["foot"]
    sx0, sx1, stop = spec["stem"]
    pen = T2CharStringPen(adv, glyphset)
    # foot + stem as one clean outline
    pen.moveTo((fx0, 0))
    pen.lineTo((fx1, 0))
    pen.lineTo((fx1, ftop))
    pen.lineTo((sx1, ftop))
    pen.lineTo((sx1, stop))
    pen.lineTo((sx0, stop))
    pen.lineTo((sx0, ftop))
    pen.lineTo((fx0, ftop))
    pen.closePath()
    # dot
    for op, *args in spec["dot"]:
        getattr(pen, op)(*args)
    pen.closePath()

    old = charstrings[I_GLYPH]
    new = pen.getCharString()
    new.private = old.private
    charstrings[I_GLYPH] = new
    hmtx[I_GLYPH] = (adv, fx0)
    f.save(out_path)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    for spec in SPECS.values():
        add_foot(SRC / spec["src"], OUT / spec["dst"], spec)
