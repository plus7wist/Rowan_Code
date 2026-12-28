#!/usr/bin/env python3
"""分两步构建 Rowan Code 字体。

第一步（--cjk-only）：对 CJK 汉字轮廓做圆角处理并缓存结果。
第二步（默认）：应用拉丁字形修改，将 cmap 映射字形的 advance width
规范为 500/1000，在元数据中标记为等宽字体，设置字体命名，并写入
dist/ 目录下的最终字体。

等宽元数据：
- post.isFixedPitch = 1
- OS/2 panose.bProportion = 9 (Monospaced)
DirectWrite 使用这些字段实现 IDWriteFont1::IsMonospacedFont，Windows
Terminal 的设置界面会在字体不是等宽时给出警告。

advance width 规范化：
- 半宽字形：500
- 全宽字形：1000
- 组合用字形：0（保持不变）
这样 fontconfig 会把字体归类为 dual-width，Pango 和 GNOME Console
才会将其视为等宽字体。

半宽修复范围：
- 常见的 A 类和 N 类符号在默认终端中占一格，但源 CJK 字体给其中
  很多字符设置了 1000 font unit 的 advance。范围内的字符如果字形
  没有和 W 类或 F 类码位共用，就转换为半宽 500。
- Box Drawing 和 Block Elements 以格子原点水平缩放，使笔画和色块
  对齐到 500 font unit 的格子。

修改的拉丁字形：
- 小写 i (cid63237)：直竖干居中，顶部左侧加短横线，加大底部弯钩
- 大写 I (cid63205)：上横对称缩短
- 数字 0 (cid63180)：在内部增加圆点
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
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
DIST.mkdir(parents=True, exist_ok=True)

I_GLYPH = "cid63237"
UPPER_I_GLYPH = "cid63205"
ZERO_GLYPH = "cid63180"
KAPPA = 0.5523

FAMILY = "Rowan Code"
HALF_WIDTH = 500
FULL_WIDTH = 1000
SIDE_MARGIN = 20

# 这些码位范围内的 A 类/N 类字形在 wcwidth 中默认占一格，
# 但源字体中很多字符的 advance 是 1000。
HALF_WIDTH_FIX_RANGES = (
    (0x00A0, 0x00FF),  # Latin-1 补充区（仅符号；普通字母已经是 500）
    (0x2010, 0x205E),  # 通用标点
    (0x2190, 0x21FF),  # 箭头
    (0x2200, 0x22FF),  # 数学运算符
    (0x2300, 0x23FF),  # 杂项技术符号
    (0x2500, 0x257F),  # 制表符
    (0x2580, 0x259F),  # 块元素
    (0x25A0, 0x25FF),  # 几何图形
    (0x2600, 0x26FF),  # 杂项符号
)

# 修改后的小写 i 的设计参数。
# 坐标单位为 font unit（UPM 1000，advance width 500）。
SPECS = {
    "regular": {
        "src": SRC / "NotoSansMonoCJKsc-Regular.otf",
        "dst": DIST / "RowanCode-Regular.otf",
        "style": "Regular",
        "ps_name": "RowanCode-Regular",
        "full_name": "Rowan Code Regular",
        # i 轮廓：直竖干居中，顶部左侧加短横线，加大底部弯钩
        "i_outline": [
            ("moveTo", (327, 0)),
            ("curveTo", (355, 0), (372, 9), (396, 23)),
            ("lineTo", (382, 80)),
            ("curveTo", (367, 67), (354, 63), (341, 63)),
            ("curveTo", (313, 63), (296, 86), (296, 141)),
            ("lineTo", (296, 544)),
            ("lineTo", (110, 544)),
            ("lineTo", (110, 480)),
            ("lineTo", (204, 480)),
            ("lineTo", (204, 146)),
            ("curveTo", (204, 50), (254, 0), (327, 0)),
            ("closePath",),
        ],
        # 圆点居中于竖干
        "dot": [
            ("moveTo", (250, 656)),
            ("curveTo", (287, 656), (314, 680), (314, 716)),
            ("curveTo", (314, 752), (287, 777), (250, 777)),
            ("curveTo", (213, 777), (186, 752), (186, 716)),
            ("curveTo", (186, 680), (213, 656), (250, 656)),
            ("closePath",),
        ],
        # 数字 0 内部的圆点：中心 x、中心 y、半径
        "zero_dot": (250, 357, 56),
        # 大写 I 几何参数：竖干、下横、对称上横、y 范围
        "I_geom": {
            "stem": (203, 297),
            "bottom": (70, 430),
            "top": (100, 400),
            "y_bottom": (0, 77),
            "y_top": (655, 735),
        },
        # CJK 汉字的统一圆角半径
        "cjk_radius": 24.0,
    },
    "bold": {
        "src": SRC / "NotoSansMonoCJKsc-Bold.otf",
        "dst": DIST / "RowanCode-Bold.otf",
        "style": "Bold",
        "ps_name": "RowanCode-Bold",
        "full_name": "Rowan Code Bold",
        # i 轮廓：直竖干居中，顶部左侧加短横线，加大底部弯钩
        "i_outline": [
            ("moveTo", (338, 0)),
            ("curveTo", (379, 0), (400, 9), (434, 23)),
            ("lineTo", (410, 111)),
            ("curveTo", (395, 102), (383, 98), (371, 98)),
            ("curveTo", (344, 98), (324, 114), (324, 161)),
            ("lineTo", (324, 562)),
            ("lineTo", (92, 562)),
            ("lineTo", (92, 478)),
            ("lineTo", (176, 478)),
            ("lineTo", (176, 166)),
            ("curveTo", (176, 64), (235, 0), (338, 0)),
            ("closePath",),
        ],
        # 圆点居中于竖干
        "dot": [
            ("moveTo", (250, 653)),
            ("curveTo", (302, 653), (338, 686), (338, 734)),
            ("curveTo", (338, 781), (302, 816), (250, 816)),
            ("curveTo", (198, 816), (162, 781), (162, 734)),
            ("curveTo", (162, 686), (198, 653), (250, 653)),
            ("closePath",),
        ],
        # 数字 0 内部的圆点：中心 x、中心 y、半径
        "zero_dot": (250, 362, 48),
        # 大写 I 几何参数：竖干、下横、对称上横、y 范围
        "I_geom": {
            "stem": (174, 323),
            "bottom": (51, 449),
            "top": (89, 408),
            "y_bottom": (0, 122),
            "y_top": (619, 743),
        },
        # CJK 汉字的统一圆角半径
        "cjk_radius": 32.0,
    },
}


def draw_commands(pen, commands):
    for op, *args in commands:
        getattr(pen, op)(*args)


def build_i_outline(spec, glyphset):
    """返回已绘制修改后 i 轮廓的 T2CharStringPen。"""
    pen = T2CharStringPen(500, glyphset)
    draw_commands(pen, spec["i_outline"])
    draw_commands(pen, spec["dot"])
    return pen


def build_upper_i_outline(spec, glyphset):
    """返回已绘制修改后大写 I 轮廓的 T2CharStringPen。"""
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
    """在数字 0 的内部增加圆点。"""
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
    """为 DirectWrite 把字体标记为等宽字体。

    DirectWrite 的 IDWriteFont1::IsMonospacedFont 会检查 post.isFixedPitch
    和 PANOSE bProportion。Windows Terminal 的设置界面用这些字段判断字体
    是否为等宽字体，因此这里显式设置这两个字段。
    """
    f["post"].isFixedPitch = 1
    f["OS/2"].panose.bProportion = 9


def font_revision_number():
    """把版本号转换为 head.fontRevision 使用的数值。"""
    parts = VERSION.split(".")
    if len(parts) >= 3:
        return float(f"{parts[0]}.{parts[1]}{parts[2]}")
    return float(VERSION)


def rename_font(f, spec):
    name_table = f["name"]
    values = {
        1: FAMILY,
        2: spec["style"],
        3: f"{VERSION};PLUS7WIST;{spec['ps_name']}",
        4: spec["full_name"],
        5: f"Version {VERSION};PLUS7WIST;{spec['ps_name']}",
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
    revision = font_revision_number()
    f["head"].fontRevision = revision
    if "CIDFontVersion" in top.rawDict:
        top.rawDict["CIDFontVersion"] = revision


def in_half_width_fix_range(cp):
    return any(lo <= cp <= hi for lo, hi in HALF_WIDTH_FIX_RANGES)


def normalize_cmap_widths(f):
    """把 cmap 映射字形的 advance width 规范为半宽或全宽。

    fontconfig 2.18 根据 Unicode cmap 中不同的 glyph advance 判断字距：
    只有一种宽度是 mono，两种宽度且比例为 2:1 是 dual，其他情况则视为
    proportional。Pango 只会把 mono/dual/charcell 识别为等宽字体，
    GNOME Console 也据此过滤字体选择器。让所有 cmap 映射的非零 advance
    保持为 500 或 1000，字体才会被识别为 dual-width 而不是 proportional。

    HALF_WIDTH_FIX_RANGES 中的字符如果字形没有和 W 类或 F 类码位共用，
    也会从 1000 改为 500。Box Drawing 和 Block Elements 围绕 x=0 缩放，
    而不是居中，这样相邻格子可以无缝拼接。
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
    half_fix_glyphs = 0
    half_fix_codepoints = 0
    skipped_shared = 0

    for glyph_name, codepoints in sorted(glyph_codepoints.items()):
        old_adv, _ = hmtx[glyph_name]
        if old_adv == 0:
            continue

        has_full_width = any(
            unicodedata.east_asian_width(chr(cp)) in ("W", "F")
            for cp in codepoints
        )
        fix_cps = [
            cp
            for cp in codepoints
            if in_half_width_fix_range(cp)
            and unicodedata.east_asian_width(chr(cp)) not in ("W", "F")
        ]

        is_half_fix = False
        if old_adv not in (HALF_WIDTH, FULL_WIDTH):
            target = FULL_WIDTH if has_full_width else HALF_WIDTH
        elif old_adv == FULL_WIDTH and fix_cps and not has_full_width:
            target = HALF_WIDTH
            is_half_fix = True
        else:
            if old_adv == FULL_WIDTH and fix_cps and has_full_width:
                skipped_shared += len(fix_cps)
            continue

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
            is_grid_geometry = is_half_fix and any(
                0x2500 <= cp <= 0x259F for cp in fix_cps
            )
            if is_grid_geometry:
                scale_x = 0.5
                dx = 0.0
            else:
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
        if is_half_fix:
            half_fix_glyphs += 1
            half_fix_codepoints += len(fix_cps)

    print(
        f"normalized widths: {changed_glyphs} glyphs / {changed_codepoints} codepoints "
        f"(half={targets[HALF_WIDTH]}, full={targets[FULL_WIDTH]}, scaled={scaled_glyphs})"
    )
    print(
        f"half-width fixes: {half_fix_glyphs} glyphs / {half_fix_codepoints} codepoints "
        f"(skipped W/F-shared: {skipped_shared} codepoints)"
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
    # 圆角后的字形仍在原全局 FontBBox 内；跳过 fontTools 对 65k 个字形
    # 的完整 recalcFontBBox 重算。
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
