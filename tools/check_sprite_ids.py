#!/usr/bin/env python3
"""Check that every sprite id named in the drawing code exists in art/manifest.json (spec 07, spec 18). Standard library only.

A sprite id is a quoted string literal made only of lowercase letters, digits and underscores that contains an underscore
(for example 'cook_stir'). Comments are skipped, so an apostrophe in a comment cannot hide or invent a literal.

  python3 tools/check_sprite_ids.py [--art PATH] [--manifest PATH]

--art is a JavaScript file or a folder of them (default: web/art.js, scenery.js, village.js, effects.js, parts.js and every .js under web/js/art/).
Prints `path:line: message` per unknown id, or `OK sprite ids`; exit 1 on any problem, including an unreadable file.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)+$")


def literals(src):
    """(line, text) of every string literal in JavaScript source, skipping // and /* */ comments. Template literals are
    scanned as plain text up to the closing backtick (no nesting)."""
    out, i, n, line = [], 0, len(src), 1
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
        elif src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            line += src.count("\n", i, j)
            i = j
        elif c in "'\"`":
            quote, start, j, buf = c, line, i + 1, []
            while j < n and src[j] != quote:
                if src[j] == "\\" and j + 1 < n:
                    buf.append(src[j:j + 2])
                    j += 2
                    continue
                if src[j] == "\n":
                    line += 1
                    if quote != "`":          # an unterminated quote: stop at the end of the line, never swallow the file
                        break
                buf.append(src[j])
                j += 1
            out.append((start, "".join(buf)))
            i = j + 1
        else:
            i += 1
    return out


def js_files(art):
    if os.path.isfile(art):
        return [art]
    return sorted(os.path.join(dp, f) for dp, _, fs in os.walk(art) for f in fs if f.endswith(".js"))


def default_art():
    found = [os.path.join(ROOT, "web", n) for n in ("art.js", "scenery.js", "village.js", "effects.js", "parts.js")]
    found += js_files(os.path.join(ROOT, "web", "js", "art")) if os.path.isdir(os.path.join(ROOT, "web", "js", "art")) else []
    return [f for f in found if os.path.exists(f)]


def check(art_paths, manifest_path):
    problems = []
    try:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
        ids = {a["id"] for a in manifest["assets"]}
    except (OSError, ValueError, KeyError, TypeError) as e:
        return ["%s: unreadable manifest (%s)" % (manifest_path, e)]
    for path in art_paths:
        try:
            src = open(path, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError) as e:
            problems.append("%s: unreadable (%s)" % (path, e))
            continue
        for line, text in literals(src):
            if ID.match(text) and text not in ids:
                problems.append("%s:%d: '%s' is not a sprite id in the manifest" % (os.path.relpath(path, ROOT), line, text))
    return problems


def main(argv):
    art, manifest = None, os.path.join(ROOT, "art", "manifest.json")
    for i, a in enumerate(argv):
        if a == "--art" and i + 1 < len(argv):
            art = argv[i + 1]
        elif a == "--manifest" and i + 1 < len(argv):
            manifest = argv[i + 1]
    paths = js_files(art) if art else default_art()
    if art and not os.path.exists(art):
        print("%s: not found" % art)
        return 1
    problems = check(paths, manifest)
    for p in problems:
        print(p)
    if not problems:
        print("OK sprite ids")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
