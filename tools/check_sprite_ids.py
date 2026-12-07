#!/usr/bin/env python3
"""Check that sprite ids used in art JavaScript sources exist in the asset manifest.

Standard library only. Every quoted string literal in the art sources that
contains an underscore and only lowercase letters, digits and underscores must
be an id in the manifest. Problems are printed as "path: message" and the
script exits 1; when there are none it prints "OK sprite ids" and exits 0.
"""

import argparse
import json
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_MANIFEST = os.path.join('art', 'manifest.json')
DEFAULT_ART_FILE = os.path.join('web', 'art.js')
DEFAULT_ART_DIR = os.path.join('web', 'js', 'art')
SPRITE_ID_RE = re.compile(r'[a-z0-9_]*_[a-z0-9_]*')


def describe(exc):
    text = str(exc)
    return text or type(exc).__name__


def load_manifest(open_path, display, problems):
    """Return the set of string ids in the manifest, or None if unusable."""
    try:
        with open(open_path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        problems.append((display, f'cannot read manifest: {describe(exc)}'))
        return None
    if not isinstance(data, dict) or not isinstance(data.get('assets'), list):
        problems.append((display, "invalid manifest: expected an object with an 'assets' list"))
        return None
    ids = set()
    for entry in data['assets']:
        if isinstance(entry, dict) and isinstance(entry.get('id'), str):
            ids.add(entry['id'])
    return ids


def iter_string_literals(text):
    """Yield the content of each single- or double-quoted literal in text.

    Backslash escapes are handled simply: the escaped character is taken
    literally. A literal that is not closed before the end of its line is
    skipped.
    """
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in ('"', "'"):
            quote = ch
            i += 1
            chars = []
            closed = False
            while i < n:
                c = text[i]
                if c == '\\':
                    if i + 1 < n:
                        chars.append(text[i + 1])
                    i += 2
                    continue
                if c == quote:
                    closed = True
                    i += 1
                    break
                if c == '\n':
                    break
                chars.append(c)
                i += 1
            if closed:
                yield ''.join(chars)
        else:
            i += 1


def check_source(open_path, display, ids, problems):
    try:
        with open(open_path, 'r', encoding='utf-8') as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        problems.append((display, f'cannot read file: {describe(exc)}'))
        return
    if ids is None:
        # The manifest could not be loaded; its problem is already reported.
        return
    for literal in iter_string_literals(text):
        if SPRITE_ID_RE.fullmatch(literal) and literal not in ids:
            problems.append((display, f"unknown sprite id '{literal}'"))


def add_folder(open_dir, display_dir, sources, problems):
    """Append (open_path, display_path) for every .js file under open_dir."""
    errors = []
    found = []
    for dirpath, dirnames, filenames in os.walk(open_dir, onerror=errors.append):
        dirnames.sort()
        for name in sorted(filenames):
            if name.endswith('.js'):
                found.append(os.path.join(dirpath, name))
    for err in errors:
        problems.append((display_dir, f'cannot list folder: {describe(err)}'))
    for full in found:
        rel = os.path.relpath(full, open_dir)
        sources.append((full, os.path.join(display_dir, rel)))


def collect_sources(art_arg, problems):
    """Return a list of (open_path, display_path) for the art sources to check."""
    sources = []
    if art_arg is None:
        sources.append((os.path.join(REPO_ROOT, DEFAULT_ART_FILE), DEFAULT_ART_FILE))
        art_dir = os.path.join(REPO_ROOT, DEFAULT_ART_DIR)
        if os.path.isdir(art_dir):
            add_folder(art_dir, DEFAULT_ART_DIR, sources, problems)
    elif os.path.isdir(art_arg):
        add_folder(art_arg, art_arg, sources, problems)
    else:
        sources.append((art_arg, art_arg))
    return sources


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Check that sprite ids used in art JavaScript exist in the asset manifest.')
    parser.add_argument('--art', metavar='PATH', default=None,
                        help='a .js file or a folder of .js files to check '
                             '(default: web/art.js and every .js file under web/js/art/)')
    parser.add_argument('--manifest', metavar='PATH', default=None,
                        help='manifest JSON file (default: art/manifest.json)')
    args = parser.parse_args(argv)

    problems = []

    if args.manifest is None:
        manifest_open = os.path.join(REPO_ROOT, DEFAULT_MANIFEST)
        manifest_display = DEFAULT_MANIFEST
    else:
        manifest_open = args.manifest
        manifest_display = args.manifest
    ids = load_manifest(manifest_open, manifest_display, problems)

    sources = collect_sources(args.art, problems)
    for open_path, display in sources:
        check_source(open_path, display, ids, problems)

    if problems:
        for display, message in problems:
            print(f'{display}: {message}')
        return 1
    print('OK sprite ids')
    return 0


if __name__ == '__main__':
    sys.exit(main())
