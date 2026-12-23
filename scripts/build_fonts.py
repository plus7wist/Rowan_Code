#!/usr/bin/env python3
"""Build Rowan Code fonts in two steps.

Step 1 (--cjk-only): round CJK ideograph corners and cache the result.
Step 2 (default): apply the Latin glyph edits, normalize cmap-mapped advance
widths to 500/1000, mark the font as monospaced in its metadata, apply naming,
and write the final fonts to dist/.

Monospace metadata:
- post.isFixedPitch = 1
- OS/2 panose.bProportion = 9 (Monospaced)
DirectWrite uses these fields for IDWriteFont1::IsMonospacedFont, which Windows
Terminal's settings UI checks when warning about non-monospaced fonts.

Normalized advance widths:
- Half-width glyphs: 500
- Full-width glyphs: 1000
- Combining glyphs: 0 (unchanged)
This makes fontconfig classify the font as dual-width so Pango and GNOME
Console treat it as monospace.

Modified Latin glyphs:
- lowercase i (cid63237): straight stem with enlarged curved tail, dot shifted left
- uppercase I (cid63205): top bar shortened symmetrically
- digit 0 (cid63180): round dot inside the counter
"""
import argparse
import unicodedata
from collections import Counter
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

from cjk_rounding import round_cjk_glyphs

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "original"
DIST = ROOT / "dist"
CACHE = ROOT / "cache"
DIST.mkdir(parents=True, exist_ok=True)

I_GLYPH = "cid63237"
UPPER_I_GLYPH = "cid63205"
ZERO_GLYPH = "cid63180"
KAPPA = 0.5523

FAMILY = "Rowan Code"
HALF_WIDTH = 500
FULL_WIDTH = 1000
SIDE_MARGIN = 20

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
            ("moveTo", (313, 0)),
            ("curveTo", (341, 0), (358, 9), (382, 23)),
            ("lineTo", (368, 80)),
            ("curveTo", (353, 67), (340, 63), (327, 63)),
            ("curveTo", (299, 63), (282, 86), (282, 141)),
            ("lineTo", (282, 544)),
            ("lineTo", (190, 544)),
            ("lineTo", (190, 146)),
            ("curveTo", (190, 50), (240, 0), (313, 0)),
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
        # uppercase I geometry: stem, bottom bar, symmetric top bar, y ranges
        "I_geom": {
            "stem": (203, 297),
            "bottom": (70, 430),
            "top": (100, 400),
            "y_bottom": (0, 77),
            "y_top": (655, 735),
        },
        # uniform corner radius for CJK ideographs
        "cjk_radius": 24.0,
    },
    "bold": {
        "src": SRC / "NotoSansMonoCJKsc-Bold.otf",
        "dst": DIST / "RowanCode-Bold.otf",
        "style": "Bold",
        "ps_name": "RowanCode-Bold",
        "full_name": "Rowan Code Bold",
        # i outline: straight stem with enlarged curved tail
        "i_outline": [
            ("moveTo", (322, 0)),
            ("curveTo", (363, 0), (384, 9), (418, 23)),
            ("lineTo", (394, 111)),
            ("curveTo", (379, 102), (367, 98), (355, 98)),
            ("curveTo", (328, 98), (308, 114), (308, 161)),
            ("lineTo", (308, 562)),
            ("lineTo", (160, 562)),
            ("lineTo", (160, 166)),
            ("curveTo", (160, 64), (219, 0), (322, 0)),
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
        # uppercase I geometry: stem, bottom bar, symmetric top bar, y ranges
        "I_geom": {
            "stem": (174, 323),
            "bottom": (51, 449),
            "top": (89, 408),
            "y_bottom": (0, 122),
            "y_top": (619, 743),
        },
        # uniform corner radius for CJK ideographs
        "cjk_radius": 32.0,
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


def build_upper_i_outline(spec, glyphset):
    """Return a T2CharStringPen with the modified uppercase I outline drawn."""
    g = spec["I_geom"]
    sx0, sx1 = g["stem"]
    bx0, bx1 = g["bottom"]
    tx0, tx1 = g["top"]
    yb0, yb1 = g["y_bottom"]
    yt0, yt1 = g["y_top"]
    pen = T2CharStringPen(500, glyphset)
    pen.moveTo((bx0, yb0))
    pen.lineTo((bx1, yb0))
    pen.lineTo((bx1, yb1))
    pen.lineTo((sx1, yb1))
    pen.lineTo((sx1, yt0))
    pen.lineTo((tx1, yt0))
    pen.lineTo((tx1, yt1))
    pen.lineTo((tx0, yt1))
    pen.lineTo((tx0, yt0))
    pen.lineTo((sx0, yt0))
    pen.lineTo((sx0, yb1))
    pen.lineTo((bx0, yb1))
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


def set_monospace_metadata(f):
    """Mark the font as monospaced for DirectWrite.

    DirectWrite's IDWriteFont1::IsMonospacedFont checks post.isFixedPitch and
    PANOSE bProportion. Windows Terminal's settings UI uses it to warn about
    non-monospaced fonts, so set both fields explicitly.
    """
    f["post"].isFixedPitch = 1
    f["OS/2"].panose.bProportion = 9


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


def normalize_cmap_widths(f):
    """Normalize cmap-mapped glyph advances to half-width or full-width.

    fontconfig 2.18 computes spacing from the distinct glyph advances in the
    Unicode cmap: one width is mono, two widths in a 2:1 ratio is dual, and
    anything else is proportional. Pango only reports a family as monospace
    for mono/dual/charcell, and GNOME Console filters its font picker by that
    property. Keep every cmap-mapped nonzero advance at 500 or 1000 so the
    font is classified as dual-width instead of proportional.
    """
    hmtx = f["hmtx"]
    glyphset = f.getGlyphSet()
    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings

    glyph_codepoints = {}
    for table in f["cmap"].tables:
        if table.platformID == 0 or (
            table.platformID == 3 and table.platEncID in (1, 10)
        ):
            for cp, glyph_name in table.cmap.items():
                glyph_codepoints.setdefault(glyph_name, set()).add(cp)

    changed_glyphs = 0
    changed_codepoints = 0
    targets = Counter()
    scaled_glyphs = 0

    for glyph_name, codepoints in sorted(glyph_codepoints.items()):
        old_adv, _ = hmtx[glyph_name]
        if old_adv == 0 or old_adv in (HALF_WIDTH, FULL_WIDTH):
            continue

        if any(
            unicodedata.east_asian_width(chr(cp)) in ("W", "F")
            for cp in codepoints
        ):
            target = FULL_WIDTH
        else:
            target = HALF_WIDTH

        bounds_pen = BoundsPen(glyphset)
        glyphset[glyph_name].draw(bounds_pen)
        bounds = bounds_pen.bounds

        old_charstring = charstrings[glyph_name]
        private = old_charstring.private
        if target == private.defaultWidthX:
            width_operand = None
        else:
            width_operand = target - private.nominalWidthX
        pen = T2CharStringPen(width_operand, glyphset)

        if bounds is not None:
            xmin, _, xmax, _ = bounds
            ink_width = xmax - xmin
            max_ink_width = target - 2 * SIDE_MARGIN
            scale_x = 1.0
            if ink_width > max_ink_width > 0:
                scale_x = max_ink_width / ink_width
                scaled_glyphs += 1
            dx = (target - ink_width * scale_x) / 2.0 - xmin * scale_x
            glyphset[glyph_name].draw(
                TransformPen(pen, (scale_x, 0, 0, 1, dx, 0))
            )

        new_charstring = pen.getCharString(
            private=private,
            globalSubrs=old_charstring.globalSubrs,
        )
        charstrings[glyph_name] = new_charstring

        if bounds is None:
            new_lsb = 0
        else:
            new_bounds_pen = BoundsPen(glyphset)
            new_charstring.draw(new_bounds_pen)
            new_lsb = new_bounds_pen.bounds[0] if new_bounds_pen.bounds else 0
        hmtx[glyph_name] = (target, new_lsb)

        changed_glyphs += 1
        changed_codepoints += len(codepoints)
        targets[target] += 1

    print(
        f"normalized widths: {changed_glyphs} glyphs / {changed_codepoints} codepoints "
        f"(half={targets[HALF_WIDTH]}, full={targets[FULL_WIDTH]}, scaled={scaled_glyphs})"
    )


def cjk_cache_path(spec):
    return CACHE / f"NotoSansMonoCJKsc-{spec['style']}-rounded-r{spec['cjk_radius']:g}.otf"


def apply_latin_edits(f, spec):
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

    adv_i, _ = hmtx[UPPER_I_GLYPH]
    pen_i = build_upper_i_outline(spec, glyphset)
    new_i = pen_i.getCharString()
    old_i = charstrings[UPPER_I_GLYPH]
    new_i.private = old_i.private
    charstrings[UPPER_I_GLYPH] = new_i
    bounds_pen_i = BoundsPen(glyphset)
    new_i.draw(bounds_pen_i)
    hmtx[UPPER_I_GLYPH] = (adv_i, bounds_pen_i.bounds[0])

    add_zero_dot(f, spec)


def build_cjk_cache(spec):
    cache_path = cjk_cache_path(spec)
    f = TTFont(spec["src"])
    total_cjk, rounded_cjk = round_cjk_glyphs(f, spec["cjk_radius"])
    print(f"rounded {rounded_cjk}/{total_cjk} CJK glyphs (radius={spec['cjk_radius']})")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    # Rounded glyphs stay inside the original global FontBBox; avoid fontTools'
    # expensive full-font recalcFontBBox pass over 65k glyphs.
    f.recalcBBoxes = False
    f.save(cache_path)
    print(f"wrote {cache_path}")
    return cache_path


def cache_is_stale(spec):
    cache_path = cjk_cache_path(spec)
    if not cache_path.exists():
        return True
    return cache_path.stat().st_mtime < spec["src"].stat().st_mtime


def build_final(spec, rebuild_cjk=False):
    if rebuild_cjk or cache_is_stale(spec):
        if not cjk_cache_path(spec).exists():
            print(f"CJK cache missing for {spec['style']}, building it first...")
        build_cjk_cache(spec)

    f = TTFont(cjk_cache_path(spec))
    apply_latin_edits(f, spec)
    normalize_cmap_widths(f)
    set_monospace_metadata(f)
    rename_font(f, spec)
    f.recalcBBoxes = False
    f.save(spec["dst"])
    print(f"wrote {spec['dst']}")


def main():
    parser = argparse.ArgumentParser(description="Build Rowan Code fonts")
    parser.add_argument(
        "--cjk-only",
        action="store_true",
        help="only build the cached rounded CJK base fonts",
    )
    parser.add_argument(
        "--rebuild-cjk",
        action="store_true",
        help="rebuild the cached rounded CJK base fonts before building final fonts",
    )
    args = parser.parse_args()

    if args.cjk_only:
        for spec in SPECS.values():
            build_cjk_cache(spec)
    else:
        for spec in SPECS.values():
            build_final(spec, rebuild_cjk=args.rebuild_cjk)


if __name__ == "__main__":
    main()
