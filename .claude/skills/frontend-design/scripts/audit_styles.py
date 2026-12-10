#!/usr/bin/env python3
"""Audit hard-coded styling in a Vue/CSS source tree.

Usage: python3 audit_styles.py <src-dir> [--top N]

For each .vue/.css file, counts hex colors, rgb()/rgba() colors, raw px
values and box-shadows found inside <style> blocks (or whole .css files),
and whether the file already uses CSS custom properties (var(--...)).
Then prints the most common colors across the project: these are the
de facto palette to map onto design tokens.

Read-only: it never modifies files.
"""
import re
import sys
from collections import Counter
from pathlib import Path

HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB = re.compile(r"rgba?\([^)]*\)")
PX = re.compile(r"(?<![\w.-])\d+(?:\.\d+)?px\b")
SHADOW = re.compile(r"box-shadow\s*:")
VAR = re.compile(r"var\(--")
STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.S)


def style_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".vue":
        # Only <style> blocks: hex values in templates are usually SVG/chart data
        return "\n".join(STYLE_BLOCK.findall(text))
    return text


def normalize(color: str) -> str:
    c = color.lower()
    if len(c) == 4:  # #abc -> #aabbcc so duplicates merge
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    top = 15
    if "--top" in args:
        i = args.index("--top")
        top = int(args[i + 1])
        del args[i:i + 2]
    root = Path(args[0])
    if not root.is_dir():
        print(f"Not a directory: {root}")
        return 1

    files = sorted(p for p in root.rglob("*") if p.suffix in (".vue", ".css")
                   and "node_modules" not in p.parts)
    palette = Counter()
    rows = []
    for f in files:
        css = style_text(f)
        hexes = [normalize(h) for h in HEX.findall(css)]
        rgbs = RGB.findall(css)
        palette.update(hexes)
        rows.append((f.relative_to(root), len(hexes), len(rgbs), len(PX.findall(css)),
                     len(SHADOW.findall(css)), len(VAR.findall(css))))

    rows.sort(key=lambda r: -(r[1] + r[2] + r[3]))
    print(f"{'file':48} {'hex':>5} {'rgb':>5} {'px':>5} {'shadow':>7} {'var()':>6}")
    print("-" * 80)
    for name, h, r, px, sh, v in rows:
        print(f"{str(name):48} {h:5} {r:5} {px:5} {sh:7} {v:6}")
    totals = [sum(r[i] for r in rows) for i in range(1, 6)]
    print("-" * 80)
    print(f"{'TOTAL (' + str(len(rows)) + ' files)':48} {totals[0]:5} {totals[1]:5} "
          f"{totals[2]:5} {totals[3]:7} {totals[4]:6}")

    print(f"\nMost common colors (top {top}) - map these to tokens:")
    for color, n in palette.most_common(top):
        print(f"  {color}  x{n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
