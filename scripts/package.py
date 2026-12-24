#!/usr/bin/env python3
"""从当前字体和文档打包 Rowan Code 发布包。"""
import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
EXAMPLES = ROOT / "examples"
RELEASE = ROOT / "release"

COMPARISON_IMAGES = (
    "i_before_after.png",
    "I_before_after.png",
    "zero_before_after.png",
    "cjk_rounding_before_after.png",
    "width_fix_before_after.png",
)


def read_version(cli_version=None):
    if cli_version:
        return cli_version.strip()
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def build_fonts():
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_fonts.py")],
        cwd=ROOT,
        check=True,
    )


def make_preview(out_path):
    lines = [
        "iiii llll 1111 IIII ||||",
        "mini film fill hill bill",
        "00 OO 0O0 0123456789",
        "Mimir Illinois liiil iIi1",
        "中文等宽字体测试 0123456789",
    ]
    label_font = ImageFont.load_default()
    size = 40
    col_w, pad = 760, 20
    row_h = 24 + len(lines) * 54 + 16
    img = Image.new("RGB", (pad + 2 * col_w + pad, pad + 2 * row_h + pad), "white")
    d = ImageDraw.Draw(img)
    blocks = [
        (0, 0, "Rowan Code Regular", DIST / "RowanCode-Regular.otf"),
        (1, 0, "Original Regular", ROOT / "original" / "NotoSansMonoCJKsc-Regular.otf"),
        (0, 1, "Rowan Code Bold", DIST / "RowanCode-Bold.otf"),
        (1, 1, "Original Bold", ROOT / "original" / "NotoSansMonoCJKsc-Bold.otf"),
    ]
    for col, row, label, path in blocks:
        x = pad + col * col_w
        y = pad + row * row_h
        d.text((x, y), label, font=label_font, fill=(80, 80, 80))
        f = ImageFont.truetype(str(path), size)
        yy = y + 24
        for ln in lines:
            d.text((x, yy), ln, font=f, fill="black")
            yy += 54
    img.save(out_path)


def package(version, do_build=True):
    if do_build:
        build_fonts()

    fonts = [DIST / "RowanCode-Regular.otf", DIST / "RowanCode-Bold.otf"]
    for f in fonts:
        if not f.exists():
            raise SystemExit(f"missing font: {f}")

    docs = [
        (ROOT / "RELEASE_README.md", "README.md"),
        (ROOT / "CHANGELOG.md", "CHANGELOG.md"),
        (ROOT / "LICENSE.txt", "LICENSE.txt"),
    ]
    for source, _ in docs:
        if not source.exists():
            raise SystemExit(f"missing file: {source}")

    images = [EXAMPLES / name for name in COMPARISON_IMAGES]
    for f in images:
        if not f.exists():
            raise SystemExit(f"missing comparison image: {f}")

    RELEASE.mkdir(parents=True, exist_ok=True)
    zip_path = RELEASE / f"RowanCode-v{version}.zip"
    prefix = f"RowanCode-v{version}"

    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / prefix
        (stage / "examples").mkdir(parents=True)
        for f in fonts:
            shutil.copy2(f, stage / f.name)
        for source, name in docs:
            shutil.copy2(source, stage / name)
        for f in images:
            shutil.copy2(f, stage / "examples" / f.name)
        make_preview(stage / "preview.png")

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(p for p in stage.rglob("*") if p.is_file()):
                arcname = f"{prefix}/{f.relative_to(stage).as_posix()}"
                zf.write(f, arcname=arcname)

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    print(f"wrote {zip_path}")
    print(f"size {zip_path.stat().st_size}")
    print(f"sha256 {digest}")
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            print(f"  {name}")
    return zip_path


def main():
    parser = argparse.ArgumentParser(description="Package a Rowan Code release")
    parser.add_argument("--version", default=None, help="release version (default: VERSION file)")
    parser.add_argument("--no-build", action="store_true", help="skip running build_fonts.py")
    args = parser.parse_args()
    package(read_version(args.version), do_build=not args.no_build)


if __name__ == "__main__":
    main()
