#!/usr/bin/env python3
"""Round sharp corners of CJK glyph outlines in Rowan Code fonts.

The rounding step is intentionally independent from the font-specific glyph
edits in build_fonts.py so it can be applied to any CFF glyph outline.

Preview:
    ./venv/bin/python scripts/cjk_rounding.py --output examples/cjk_rounding_preview.png
"""
import argparse
import math
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from fontTools.misc.bezierTools import calcCubicArcLength, splitCubicAtT
from fontTools.misc.roundTools import otRound
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DEFAULT_CHARS = "口国永十人田日繁龘中木"
DEFAULT_PREVIEW = ROOT / "examples" / "cjk_rounding_preview.png"
ARC_TOLERANCE = 0.02
CJK_RANGES = (
    (0x3400, 0x4DBF),      # CJK Unified Ideographs Extension A
    (0x4E00, 0x9FFF),      # CJK Unified Ideographs
    (0x20000, 0x2A6DF),    # Extension B
    (0x2A700, 0x2B73F),    # Extension C
    (0x2B740, 0x2B81F),    # Extension D
    (0x2B820, 0x2CEAF),    # Extension E
    (0x2CEB0, 0x2EBEF),    # Extension F
    (0x2EBF0, 0x2EE5F),    # Extension I
    (0x30000, 0x3134F),    # Extension G
    (0x31350, 0x323AF),    # Extension H
)


def parse_contours(value):
    """Convert RecordingPen commands to closed contours of line/cubic segments."""
    contours = []
    segments = []
    start = None
    last = None
    for op, args in value:
        if op == "moveTo":
            if segments:
                contours.append(segments)
                segments = []
            start = args[0]
            last = start
        elif op == "lineTo":
            point = args[0]
            if point != last:
                segments.append(("L", last, point))
            last = point
        elif op == "curveTo":
            c1, c2, point = args
            if not (c1 == last and c2 == last and point == last):
                segments.append(("C", last, c1, c2, point))
            last = point
        elif op == "closePath":
            if segments:
                if last != start:
                    segments.append(("L", last, start))
                contours.append(segments)
                segments = []
            last = start
    if segments:
        if last != start:
            segments.append(("L", last, start))
        contours.append(segments)
    return contours


def seg_start(seg):
    return seg[1]


def seg_end(seg):
    return seg[-1]


def seg_length(seg):
    if seg[0] == "L":
        _, p0, p1 = seg
        return math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    _, p0, p1, p2, p3 = seg
    return calcCubicArcLength(p0, p1, p2, p3, tolerance=ARC_TOLERANCE)


def unit(dx, dy):
    length = math.hypot(dx, dy)
    if length <= 1e-12:
        return None
    return (dx / length, dy / length)


def tangent_start(seg):
    if seg[0] == "L":
        _, p0, p1 = seg
        return unit(p1[0] - p0[0], p1[1] - p0[1])
    _, p0, p1, p2, p3 = seg
    t = unit(p1[0] - p0[0], p1[1] - p0[1])
    if t is None:
        t = unit(p2[0] - p0[0], p2[1] - p0[1])
    if t is None:
        t = unit(p3[0] - p0[0], p3[1] - p0[1])
    return t


def tangent_end(seg):
    if seg[0] == "L":
        _, p0, p1 = seg
        return unit(p1[0] - p0[0], p1[1] - p0[1])
    _, p0, p1, p2, p3 = seg
    t = unit(p3[0] - p2[0], p3[1] - p2[1])
    if t is None:
        t = unit(p3[0] - p1[0], p3[1] - p1[1])
    if t is None:
        t = unit(p3[0] - p0[0], p3[1] - p0[1])
    return t


def find_t_for_length(points, distance, total_length=None, iterations=2):
    """Find curve parameter t whose arc length from the start is distance.

    Newton iteration starting from distance / total_length is much faster than
    a full binary search and accurate enough for corner trimming.
    """
    if total_length is None:
        total_length = calcCubicArcLength(*points, tolerance=ARC_TOLERANCE)
    if distance <= 0:
        return 0.0
    if distance >= total_length:
        return 1.0
    p0, p1, p2, p3 = points
    t = distance / total_length
    for _ in range(iterations):
        left = splitCubicAtT(*points, t)[0]
        current = calcCubicArcLength(*left, tolerance=ARC_TOLERANCE)
        mt = 1.0 - t
        dx = (3.0 * mt * mt * (p1[0] - p0[0])
              + 6.0 * mt * t * (p2[0] - p1[0])
              + 3.0 * t * t * (p3[0] - p2[0]))
        dy = (3.0 * mt * mt * (p1[1] - p0[1])
              + 6.0 * mt * t * (p2[1] - p1[1])
              + 3.0 * t * t * (p3[1] - p2[1]))
        speed = math.hypot(dx, dy)
        if speed <= 1e-9:
            break
        next_t = min(1.0, max(0.0, t + (distance - current) / speed))
        if abs(next_t - t) <= 1e-7:
            t = next_t
            break
        t = next_t
    return t


def trim_segment(seg, trim_start, trim_end, length=None):
    if seg[0] == "L":
        _, p0, p1 = seg
        if length is None:
            length = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        if length <= 1e-9:
            return None
        s = min(max(trim_start, 0.0), length)
        e = min(max(trim_end, 0.0), length - s)
        if s <= 1e-9 and e <= 1e-9:
            return seg
        rs = s / length
        re = e / length
        q0 = (p0[0] + (p1[0] - p0[0]) * rs, p0[1] + (p1[1] - p0[1]) * rs)
        q1 = (p1[0] - (p1[0] - p0[0]) * re, p1[1] - (p1[1] - p0[1]) * re)
        if math.hypot(q1[0] - q0[0], q1[1] - q0[1]) <= 1e-9:
            return None
        return ("L", q0, q1)

    _, p0, p1, p2, p3 = seg
    points = (p0, p1, p2, p3)
    if length is None:
        length = calcCubicArcLength(*points, tolerance=ARC_TOLERANCE)
    if trim_start > 1e-9:
        t = find_t_for_length(points, trim_start, length)
        points = tuple(splitCubicAtT(*points, t)[1])
        length = max(length - trim_start, 0.0)
    if trim_end > 1e-9:
        reversed_points = tuple(reversed(points))
        t = find_t_for_length(reversed_points, trim_end, length)
        points = tuple(reversed(splitCubicAtT(*reversed_points, t)[1]))
    return ("C", *points)


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def make_arc(q1, q2, t1, t2, corner_point):
    """Return a cubic arc from q1 to q2 tangent to t1 and t2."""
    dir2 = (-t2[0], -t2[1])
    den = cross(t1, dir2)
    r = (q2[0] - q1[0], q2[1] - q1[1])
    a = b = None
    if abs(den) > 1e-9:
        a = cross(r, dir2) / den
        b = cross(r, t1) / den
    ref = max(distance(q1, corner_point), distance(q2, corner_point), 1e-6)
    if a is None or a < -1e-6 or b < -1e-6 or a > 4 * ref or b > 4 * ref:
        a = distance(q1, corner_point)
        b = distance(q2, corner_point)

    angle = math.acos(max(-1.0, min(1.0, dot(t1, t2))))
    if angle < 1e-5:
        return ("L", q1, q2)
    k = (4.0 / 3.0) * math.tan(angle / 4.0) / math.tan(angle / 2.0)
    c1 = (q1[0] + k * a * t1[0], q1[1] + k * a * t1[1])
    c2 = (q2[0] + k * b * dir2[0], q2[1] + k * b * dir2[1])
    return ("C", q1, c1, c2, q2)


def round_contour(segments, radius, angle_threshold_deg=15.0, max_angle_deg=170.0,
                  max_trim_fraction=0.85, min_trim=0.5):
    measured = [(s, seg_length(s)) for s in segments]
    measured = [(s, length) for s, length in measured if length > 1e-6]
    segments = [s for s, _ in measured]
    lengths = [length for _, length in measured]
    count = len(segments)
    if count < 2:
        return segments, False

    angles = [0.0] * count
    trims = [0.0] * count

    for i in range(count):
        prev_t = tangent_end(segments[i - 1])
        next_t = tangent_start(segments[i])
        if prev_t is None or next_t is None:
            continue
        angle = math.acos(max(-1.0, min(1.0, dot(prev_t, next_t))))
        angles[i] = angle
        if angle < math.radians(angle_threshold_deg):
            continue
        if angle > math.radians(max_angle_deg):
            continue
        trims[i] = radius * math.tan(angle / 2.0)

    for _ in range(20):
        changed = False
        for i in range(count):
            j = (i + 1) % count
            total = trims[i] + trims[j]
            limit = max_trim_fraction * lengths[i]
            if total > limit and total > 1e-9:
                scale = limit / total
                trims[i] *= scale
                trims[j] *= scale
                changed = True
        if not changed:
            break

    trims = [0.0 if t < min_trim else t for t in trims]
    if not any(t > 0 for t in trims):
        return segments, False

    trimmed = []
    for i, seg in enumerate(segments):
        trimmed_seg = trim_segment(seg, trims[i], trims[(i + 1) % count], lengths[i])
        if trimmed_seg is None:
            return segments, False
        trimmed.append(trimmed_seg)

    arcs = [None] * count
    for i in range(count):
        if trims[i] <= 0:
            continue
        q1 = seg_end(trimmed[i - 1])
        q2 = seg_start(trimmed[i])
        t1 = tangent_end(trimmed[i - 1])
        t2 = tangent_start(trimmed[i])
        if t1 is None or t2 is None:
            return segments, False
        corner_point = seg_end(segments[i - 1])
        arcs[i] = make_arc(q1, q2, t1, t2, corner_point)

    result = []
    for i in range(count):
        result.append(trimmed[i])
        arc = arcs[(i + 1) % count]
        if arc is not None:
            result.append(arc)
    return result, True


def round_contours(contours, radius, angle_threshold_deg=15.0):
    result = []
    any_changed = False
    for contour in contours:
        rounded, changed = round_contour(contour, radius, angle_threshold_deg)
        result.append(rounded)
        any_changed = any_changed or changed
    return result, any_changed


def cubic_value(p0, p1, p2, p3, t):
    mt = 1.0 - t
    mt2 = mt * mt
    t2 = t * t
    return (
        mt2 * mt * p0[0] + 3.0 * mt2 * t * p1[0] + 3.0 * mt * t2 * p2[0] + t2 * t * p3[0],
        mt2 * mt * p0[1] + 3.0 * mt2 * t * p1[1] + 3.0 * mt * t2 * p2[1] + t2 * t * p3[1],
    )


def cubic_axis_extrema(p0, p1, p2, p3):
    a = p3 - 3.0 * p2 + 3.0 * p1 - p0
    b = 2.0 * (p2 - 2.0 * p1 + p0)
    c = p1 - p0
    if abs(a) <= 1e-12:
        if abs(b) <= 1e-12:
            return ()
        t = -c / b
        return (t,) if 0.0 < t < 1.0 else ()
    discriminant = b * b - 4.0 * a * c
    if discriminant < 0.0:
        return ()
    root = math.sqrt(discriminant)
    result = []
    for t in ((-b - root) / (2.0 * a), (-b + root) / (2.0 * a)):
        if 0.0 < t < 1.0:
            result.append(t)
    return result


def contour_bounds(contours):
    min_x = min_y = math.inf
    max_x = max_y = -math.inf

    def include(x, y):
        nonlocal min_x, min_y, max_x, max_y
        if x < min_x:
            min_x = x
        if x > max_x:
            max_x = x
        if y < min_y:
            min_y = y
        if y > max_y:
            max_y = y

    for segments in contours:
        for seg in segments:
            if seg[0] == "L":
                _, p0, p1 = seg
                for x, y in (p0, p1):
                    include(otRound(x), otRound(y))
            else:
                _, p0, p1, p2, p3 = seg
                rp0 = (otRound(p0[0]), otRound(p0[1]))
                rp1 = (otRound(p1[0]), otRound(p1[1]))
                rp2 = (otRound(p2[0]), otRound(p2[1]))
                rp3 = (otRound(p3[0]), otRound(p3[1]))
                include(rp0[0], rp0[1])
                include(rp3[0], rp3[1])
                for t in cubic_axis_extrema(rp0[0], rp1[0], rp2[0], rp3[0]):
                    x = cubic_value(rp0, rp1, rp2, rp3, t)[0]
                    if x < min_x:
                        min_x = x
                    if x > max_x:
                        max_x = x
                for t in cubic_axis_extrema(rp0[1], rp1[1], rp2[1], rp3[1]):
                    y = cubic_value(rp0, rp1, rp2, rp3, t)[1]
                    if y < min_y:
                        min_y = y
                    if y > max_y:
                        max_y = y
    return (min_x, min_y, max_x, max_y)


def draw_contours(pen, contours):
    for segments in contours:
        if not segments:
            continue
        pen.moveTo(seg_start(segments[0]))
        for seg in segments:
            if seg[0] == "L":
                pen.lineTo(seg[2])
            else:
                pen.curveTo(seg[2], seg[3], seg[4])
        pen.closePath()


def vertical_origin(font, glyph_name):
    if "VORG" not in font:
        return None
    vorg = font["VORG"]
    return vorg.VOriginRecords.get(glyph_name, vorg.defaultVertOriginY)


def round_glyphs(font, glyph_names, radius, angle_threshold_deg=15.0):
    """Round glyphs in place. Returns the list of glyph names that changed."""
    charstrings = font["CFF "].cff.topDictIndex[0].CharStrings
    glyphset = font.getGlyphSet()
    hmtx = font["hmtx"]
    vmtx = font["vmtx"] if "vmtx" in font else None
    vorg = font["VORG"] if "VORG" in font else None
    changed_names = []

    for glyph_name in glyph_names:
        old_charstring = charstrings[glyph_name]
        recording = RecordingPen()
        glyphset[glyph_name].draw(recording)

        contours = parse_contours(recording.value)
        rounded, changed = round_contours(contours, radius, angle_threshold_deg)
        if not changed:
            continue

        advance, _ = hmtx[glyph_name]
        pen = T2CharStringPen(advance, glyphset)
        draw_contours(pen, rounded)
        new_charstring = pen.getCharString(optimize=False)
        new_charstring.private = old_charstring.private
        charstrings[glyph_name] = new_charstring

        bounds = contour_bounds(rounded)
        hmtx[glyph_name] = (advance, bounds[0])
        if vmtx is not None:
            v_advance, _ = vmtx[glyph_name]
            if vorg is not None:
                origin = vorg.VOriginRecords.get(glyph_name, vorg.defaultVertOriginY)
            else:
                origin = None
            if origin is not None:
                vmtx[glyph_name] = (v_advance, origin - bounds[3])
        changed_names.append(glyph_name)
    return changed_names


def round_glyph(font, glyph_name, radius, angle_threshold_deg=15.0):
    """Round one glyph in place. Returns True when the glyph changed."""
    return bool(round_glyphs(font, [glyph_name], radius, angle_threshold_deg))


def cjk_glyph_names(font):
    cmap = font.getBestCmap()
    names = []
    seen = set()
    for cp in sorted(cmap):
        if not any(lo <= cp <= hi for lo, hi in CJK_RANGES):
            continue
        glyph_name = cmap[cp]
        if glyph_name not in seen:
            seen.add(glyph_name)
            names.append(glyph_name)
    return names


def round_cjk_glyphs(font, radius, angle_threshold_deg=15.0):
    names = cjk_glyph_names(font)
    changed = round_glyphs(font, names, radius, angle_threshold_deg)
    return len(names), len(changed)


def build_rounded_preview_font(source_path, output_path, chars, radius, angle_threshold_deg=15.0):
    font = TTFont(source_path)
    cmap = font.getBestCmap()
    glyph_names = []
    for ch in chars:
        glyph_name = cmap.get(ord(ch))
        if glyph_name is None:
            print(f"warning: {ch!r} missing from {source_path.name}")
            continue
        glyph_names.append(glyph_name)
    rounded = len(round_glyphs(font, glyph_names, radius, angle_threshold_deg))
    font.recalcBBoxes = False
    font.save(output_path)
    print(f"wrote {output_path} ({rounded} glyphs rounded, radius={radius})")
    return rounded


def make_comparison_image(rows, chars, output_path, sizes=(64, 32, 18)):
    padding = 24
    gap = 24
    label_font = ImageFont.load_default()
    probe = ImageFont.truetype(str(rows[0][1]), sizes[0])
    col_w = int(max(probe.getlength(chars) + padding * 2, 700))
    line_heights = [int(size * 1.35) for size in sizes]
    row_h = 28 + sum(line_heights) + padding

    img = Image.new("RGB", (padding + 2 * col_w + gap + padding,
                              padding + 2 * row_h + gap + padding), "white")
    draw = ImageDraw.Draw(img)

    for index, (label, font_path) in enumerate(rows):
        col = index % 2
        row = index // 2
        x = padding + col * (col_w + gap)
        y = padding + row * (row_h + gap)
        draw.text((x, y), label, font=label_font, fill=(70, 70, 70))
        yy = y + 24
        for size, line_h in zip(sizes, line_heights):
            font = ImageFont.truetype(str(font_path), size)
            draw.text((x, yy), chars, font=font, fill="black")
            yy += line_h

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    print(f"wrote {output_path} ({img.width}x{img.height})")


def preview(args):
    chars = "".join(dict.fromkeys(args.chars))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for style, radius in (("Regular", args.radius_regular), ("Bold", args.radius_bold)):
            source = ROOT / "original" / f"NotoSansMonoCJKsc-{style}.otf"
            if not source.exists():
                raise SystemExit(f"missing font: {source}")
            rounded = tmp_dir / f"NotoSansMonoCJKsc-{style}-rounded.otf"
            build_rounded_preview_font(source, rounded, chars, radius, args.angle_threshold)
            rows.append((f"CJK {style} original", source))
            rows.append((f"CJK {style} rounded R={radius}", rounded))
        # Reorder into 2x2: Regular original/rounded on top, Bold below.
        ordered = [rows[0], rows[1], rows[2], rows[3]]
        make_comparison_image(ordered, chars, args.output)
    print(f"preview chars: {chars}")


def main():
    parser = argparse.ArgumentParser(description="Preview CJK corner rounding on Rowan Code")
    parser.add_argument("--chars", default=DEFAULT_CHARS, help="characters to preview")
    parser.add_argument("--radius-regular", type=float, default=24.0, help="Regular radius in font units")
    parser.add_argument("--radius-bold", type=float, default=32.0, help="Bold radius in font units")
    parser.add_argument("--angle-threshold", type=float, default=15.0, help="minimum corner angle in degrees")
    parser.add_argument("--output", default=str(DEFAULT_PREVIEW), help="output preview image")
    args = parser.parse_args()
    preview(args)


if __name__ == "__main__":
    main()
