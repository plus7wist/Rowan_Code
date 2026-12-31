#!/usr/bin/env python3
"""分两步构建 Rowan Code 字体。

第一步（--cjk-only）：对 CJK 汉字轮廓做圆角处理并缓存结果。
第二步（默认）：应用拉丁字形修改，将 cmap 映射字形的 advance width
规范为 500/1000，在元数据中标记为等宽字体，设置字体命名，并写入
dist/ 目录下的最终字体。

等宽元数据：
- post.isFixedPitch = 1
- OS/2 panose.bProportion = 9 (Monospaced)
- OS/2.xAvgCharWidth = 500（半宽）
DirectWrite 使用前两个字段实现 IDWriteFont1::IsMonospacedFont，Windows
Terminal 的设置界面会在字体不是等宽时给出警告。但 Windows GDI 在
panose.bProportion 为 Monospaced 时会忽略 hmtx，改用 xAvgCharWidth 作为
字宽；源字体的 xAvgCharWidth 是按全部字形（大量 CJK 全宽字形）算出的
979，导致 Windows 字体预览把西文字形也画成全宽。因此这里把
xAvgCharWidth 设为半宽 500，让 GDI 按 500/1000 渲染双宽字体。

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
- 小写 j (cid63238)：在原字形基础上于顶部左侧增加短横线
- 小写 l (cid63240)：在原字形基础上于顶部左侧增加短横线
- 大写 I (cid63205)：上横对称缩短
- 数字 0 (cid63180)：在内部增加圆点
- 星号 * (cid63174)：垂直下移，使垂直中心与加号 + (cid63175) 对齐
- 加号 + (cid63175)：缩短外伸部分并保持笔画粗细不变
- 运算符 - = < > ~：对齐 + 的横杠宽度和中心，调整等号间距以及尖括号、波浪号比例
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
J_GLYPH = "cid63238"
L_GLYPH = "cid63240"
UPPER_I_GLYPH = "cid63205"
ZERO_GLYPH = "cid63180"
STAR_GLYPH = "cid63174"
PLUS_GLYPH = "cid63175"
MINUS_GLYPH = "cid63177"
EQUAL_GLYPH = "cid63193"
LESS_GLYPH = "cid63192"
GREATER_GLYPH = "cid63194"
TILDE_GLYPH = "cid63258"
KAPPA = 0.5523

FAMILY = "Rowan Code"
HALF_WIDTH = 500
FULL_WIDTH = 1000
SIDE_MARGIN = 20
PLUS_SCALE = 0.8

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
        # j 在原字形顶部左侧增加的横线，l 在顶部左侧增加的横线
        "j_bar": {
            "stem_x": 223,
            "top": 544,
            "length": 64,
            "thickness": 64,
        },
        "l_bar": {
            "stem_x": 189,
            "top": 768,
            "length": 64,
            "thickness": 64,
        },
        # 数字 0 内部的圆点：中心 x、中心 y、半径
        "zero_dot": (250, 357, 56),
        # 运算符目标几何：- 与 + 的横杠一致，= 对齐 + 的宽度，<> 和 ~ 调整比例
        "minus_box": (71, 334, 429, 404),
        "equal_bars": (
            (71, 234, 429, 304),
            (71, 434, 429, 504),
        ),
        "angle_box": (66, 135, 434, 603),
        "tilde_box": (50, 274, 450, 464),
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
        # j 在原字形顶部左侧增加的横线，l 在顶部左侧增加的横线
        "j_bar": {
            "stem_x": 209,
            "top": 562,
            "length": 56,
            "thickness": 84,
        },
        "l_bar": {
            "stem_x": 154,
            "top": 772,
            "length": 56,
            "thickness": 84,
        },
        # 数字 0 内部的圆点：中心 x、中心 y、半径
        "zero_dot": (250, 362, 48),
        # 运算符目标几何：- 与 + 的横杠一致，= 对齐 + 的宽度，<> 和 ~ 调整比例
        "minus_box": (70, 323, 430, 428),
        "equal_bars": (
            (70, 220, 430, 325),
            (70, 426, 430, 531),
        ),
        "angle_box": (60, 126, 440, 625),
        "tilde_box": (40, 259, 460, 492),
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


def add_top_flag_to_original(f, glyph_name, bar, side):
    """在原字形轮廓的顶部插入一条横线，其余轮廓保持不变。

    side 为 "right" 时从竖干右侧向右伸出，为 "left" 时从竖干左侧向左伸出。
    """
    glyphset = f.getGlyphSet()
    recording = RecordingPen()
    glyphset[glyph_name].draw(recording)

    stem_x = bar["stem_x"]
    top_y = bar["top"]
    length = bar["length"]
    thickness = bar["thickness"]

    commands = []
    replaced = False
    for op, args in recording.value:
        if (
            not replaced
            and op == "lineTo"
            and len(args) == 1
            and args[0] == (stem_x, top_y)
        ):
            if side == "right":
                commands.extend(
                    (
                        ("lineTo", ((stem_x, top_y - thickness),)),
                        ("lineTo", ((stem_x + length, top_y - thickness),)),
                        ("lineTo", ((stem_x + length, top_y),)),
                    )
                )
            else:
                commands.extend(
                    (
                        ("lineTo", ((stem_x - length, top_y),)),
                        ("lineTo", ((stem_x - length, top_y - thickness),)),
                        ("lineTo", ((stem_x, top_y - thickness),)),
                    )
                )
            replaced = True
        else:
            commands.append((op, args))

    if not replaced:
        raise ValueError(f"top corner ({stem_x}, {top_y}) not found in {glyph_name}")

    pen = T2CharStringPen(500, glyphset)
    for op, args in commands:
        getattr(pen, op)(*args)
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

    另外，Windows GDI 在 PANOSE bProportion 为 Monospaced 时会忽略 hmtx，
    改用 OS/2.xAvgCharWidth 渲染字宽。源字体的 xAvgCharWidth 是 979
    （大量全宽 CJK 字形拉高了平均值），会让西文变成全宽；设为半宽 500
    后 GDI 才会按半宽/全宽渲染。
    """
    f["post"].isFixedPitch = 1
    f["OS/2"].panose.bProportion = 9
    f["OS/2"].xAvgCharWidth = HALF_WIDTH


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

    adv_l, _ = hmtx[L_GLYPH]
    pen_l = add_top_flag_to_original(f, L_GLYPH, spec["l_bar"], "left")
    new_l = pen_l.getCharString()
    old_l = charstrings[L_GLYPH]
    new_l.private = old_l.private
    charstrings[L_GLYPH] = new_l
    bounds_pen_l = BoundsPen(glyphset)
    new_l.draw(bounds_pen_l)
    hmtx[L_GLYPH] = (adv_l, bounds_pen_l.bounds[0])

    adv_j, _ = hmtx[J_GLYPH]
    pen_j = add_top_flag_to_original(f, J_GLYPH, spec["j_bar"], "left")
    new_j = pen_j.getCharString()
    old_j = charstrings[J_GLYPH]
    new_j.private = old_j.private
    charstrings[J_GLYPH] = new_j
    bounds_pen_j = BoundsPen(glyphset)
    new_j.draw(bounds_pen_j)
    hmtx[J_GLYPH] = (adv_j, bounds_pen_j.bounds[0])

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
    align_star_with_plus(f)
    shrink_plus_keep_stroke(f)
    adjust_operators(f, spec)


def align_star_with_plus(f):
    """把 * 的垂直中心移到与 + 相同，符合常见编程字体的做法。"""
    glyphset = f.getGlyphSet()
    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings

    def bounds(glyph_name):
        pen = BoundsPen(glyphset)
        glyphset[glyph_name].draw(pen)
        return pen.bounds

    star_bounds = bounds(STAR_GLYPH)
    plus_bounds = bounds(PLUS_GLYPH)
    dy = round(
        (plus_bounds[1] + plus_bounds[3] - star_bounds[1] - star_bounds[3]) / 2
    )
    if dy == 0:
        return

    old_charstring = charstrings[STAR_GLYPH]
    recording = RecordingPen()
    glyphset[STAR_GLYPH].draw(recording)
    pen = T2CharStringPen(500, glyphset)
    transform_pen = TransformPen(pen, (1, 0, 0, 1, 0, dy))
    for op, args in recording.value:
        getattr(transform_pen, op)(*args)

    new_charstring = pen.getCharString()
    new_charstring.private = old_charstring.private
    charstrings[STAR_GLYPH] = new_charstring


def shrink_plus_keep_stroke(f, scale=PLUS_SCALE):
    """缩小 + 的外伸长度，保持竖干和横杠的笔画粗细不变。"""
    glyphset = f.getGlyphSet()
    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings
    recording = RecordingPen()
    glyphset[PLUS_GLYPH].draw(recording)

    xs = sorted({pt[0] for op, args in recording.value for pt in args})
    ys = sorted({pt[1] for op, args in recording.value for pt in args})
    old_xmin, old_xmax = xs[0], xs[-1]
    old_ymin, old_ymax = ys[0], ys[-1]
    cx = (old_xmin + old_xmax) / 2
    cy = (old_ymin + old_ymax) / 2
    new_xmin = round(cx - (cx - old_xmin) * scale)
    new_xmax = round(cx + (old_xmax - cx) * scale)
    new_ymin = round(cy - (cy - old_ymin) * scale)
    new_ymax = round(cy + (old_ymax - cy) * scale)

    def remap(x, y):
        if x == old_xmin:
            x = new_xmin
        elif x == old_xmax:
            x = new_xmax
        if y == old_ymin:
            y = new_ymin
        elif y == old_ymax:
            y = new_ymax
        return (x, y)

    pen = T2CharStringPen(500, glyphset)
    for op, args in recording.value:
        new_args = tuple(remap(x, y) for x, y in args)
        getattr(pen, op)(*new_args)

    old_charstring = charstrings[PLUS_GLYPH]
    new_charstring = pen.getCharString()
    new_charstring.private = old_charstring.private
    charstrings[PLUS_GLYPH] = new_charstring

    bounds_pen = BoundsPen(glyphset)
    new_charstring.draw(bounds_pen)
    hmtx = f["hmtx"]
    adv, _ = hmtx[PLUS_GLYPH]
    hmtx[PLUS_GLYPH] = (adv, bounds_pen.bounds[0])


def replace_glyph_with_rects(f, glyph_name, boxes):
    """用若干矩形轮廓替换字形，用于调整 - 和 =。"""
    glyphset = f.getGlyphSet()
    pen = T2CharStringPen(500, glyphset)
    min_x = None
    for x0, y0, x1, y1 in boxes:
        pen.moveTo((x0, y0))
        pen.lineTo((x1, y0))
        pen.lineTo((x1, y1))
        pen.lineTo((x0, y1))
        pen.closePath()
        min_x = x0 if min_x is None else min(min_x, x0)

    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings
    old_charstring = charstrings[glyph_name]
    new_charstring = pen.getCharString()
    new_charstring.private = old_charstring.private
    charstrings[glyph_name] = new_charstring

    hmtx = f["hmtx"]
    adv, _ = hmtx[glyph_name]
    hmtx[glyph_name] = (adv, min_x)


def rescale_glyph_to_box(f, glyph_name, target_box):
    """把字形轮廓线性映射到目标边界框，用于调整 < > ~ 的尺寸和位置。"""
    glyphset = f.getGlyphSet()
    bounds_pen = BoundsPen(glyphset)
    glyphset[glyph_name].draw(bounds_pen)
    old_x0, old_y0, old_x1, old_y1 = bounds_pen.bounds
    new_x0, new_y0, new_x1, new_y1 = target_box
    sx = (new_x1 - new_x0) / (old_x1 - old_x0)
    sy = (new_y1 - new_y0) / (old_y1 - old_y0)
    tx = new_x0 - old_x0 * sx
    ty = new_y0 - old_y0 * sy

    recording = RecordingPen()
    glyphset[glyph_name].draw(recording)
    pen = T2CharStringPen(500, glyphset)
    transform_pen = TransformPen(pen, (sx, 0, 0, sy, tx, ty))
    for op, args in recording.value:
        getattr(transform_pen, op)(*args)

    charstrings = f["CFF "].cff.topDictIndex[0].CharStrings
    old_charstring = charstrings[glyph_name]
    new_charstring = pen.getCharString()
    new_charstring.private = old_charstring.private
    charstrings[glyph_name] = new_charstring

    new_bounds = BoundsPen(glyphset)
    new_charstring.draw(new_bounds)
    hmtx = f["hmtx"]
    adv, _ = hmtx[glyph_name]
    hmtx[glyph_name] = (adv, new_bounds.bounds[0])


def adjust_operators(f, spec):
    """调整 - = < > ~ 的大小和位置，使运算符与 + 的视觉风格一致。"""
    replace_glyph_with_rects(f, MINUS_GLYPH, (spec["minus_box"],))
    replace_glyph_with_rects(f, EQUAL_GLYPH, spec["equal_bars"])
    rescale_glyph_to_box(f, LESS_GLYPH, spec["angle_box"])
    rescale_glyph_to_box(f, GREATER_GLYPH, spec["angle_box"])
    rescale_glyph_to_box(f, TILDE_GLYPH, spec["tilde_box"])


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
    # 原字体的 DSIG 数字签名在修改字形后已经失效，移除它，
    # 避免 Windows 继续显示“已数字签名”。
    if "DSIG" in f:
        del f["DSIG"]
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
