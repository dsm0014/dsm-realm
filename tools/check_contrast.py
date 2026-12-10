#!/usr/bin/env python3
"""WCAG contrast check for the realm's palette (spec 14). Standard library only.

Reads the CSS custom properties from web/style.css and the colours in `art.COL` (web/js/art/core.js), then checks fixed pairs of
text and background (at least 4.5:1) and graphic and background (at least 3:1). Prints one line per failing pair and
`OK contrast` when all pass; exit 1 on any failure or unreadable input.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEX = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# (foreground, background, minimum ratio, what it is). Names: css:<var> or art:<key>.
PAIRS = [
    ("css:ink", "css:bg", 4.5, "body text on the page"), ("css:ink", "css:panel", 4.5, "text on a panel"),
    ("css:ink", "css:panel-2", 4.5, "text on a button"), ("css:muted", "css:bg", 4.5, "muted text on the page"),
    ("css:muted", "css:panel", 4.5, "muted text on a panel"), ("css:gold", "css:bg", 4.5, "title and badges"),
    ("css:ok", "css:bg", 4.5, "ok status text"), ("css:fail", "css:bg", 4.5, "failed status text"),
    ("css:capped", "css:bg", 4.5, "capped status text"), ("css:skip", "css:bg", 4.5, "skipped status text"),
    ("css:focus", "css:bg", 3.0, "focus outline"), ("css:line", "css:bg", 1.0, "borders (decorative)"),
    ("art:ink", "art:ground", 4.5, "village labels on the ground"), ("art:muted", "art:ground", 4.5, "muted map text on the ground"),
    ("art:ink", "art:bg", 4.5, "map text on the background"), ("art:gold", "art:ground", 3.0, "selection edge"),
]


def parse(color):
    m = HEX.match(color.strip())
    if not m:
        return None
    h = m.group(1)
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def css_vars(path):
    src = open(path, encoding="utf-8").read()
    root = re.search(r":root\s*\{(.*?)\}", src, re.S)
    return {k: v.strip() for k, v in re.findall(r"--([\w-]+)\s*:\s*([^;]+);", root.group(1))} if root else {}


def art_colors(path):
    src = open(path, encoding="utf-8").read()
    block = re.search(r"(?:var|const) COL = \{(.*?)\};", src, re.S)
    return {k: v for k, v in re.findall(r"(\w+):\s*'([^']+)'", block.group(1))} if block else {}


def main(root=ROOT):
    try:
        palette = {"css": css_vars(os.path.join(root, "web", "style.css")), "art": art_colors(os.path.join(root, "web", "js", "art", "core.js"))}
    except OSError as e:
        print("unreadable input: %s" % e)
        return 1
    problems = []
    for fg, bg, need, what in PAIRS:
        vals = []
        for ref in (fg, bg):
            kind, name = ref.split(":")
            rgb = parse(palette[kind].get(name, ""))
            if rgb is None:
                problems.append("%s: not a plain hex colour in %s (%s)" % (ref, kind, what))
            vals.append(rgb)
        if None in vals:
            continue
        r = ratio(*vals)
        if r < need:
            problems.append("%s on %s: %.2f:1, needs %.1f:1 (%s)" % (fg, bg, r, need, what))
    for p in problems:
        print(p)
    if not problems:
        print("OK contrast")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
