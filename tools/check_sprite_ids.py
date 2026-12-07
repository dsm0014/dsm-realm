#!/usr/bin/env python3
"""Check that every sprite-id-like string literal in the art sources is a manifest id.

A candidate is a quoted string literal that contains an underscore and only
lowercase ASCII letters, digits and underscores. Each candidate must be listed
in the "assets" array of art/manifest.json (the "id" of each item).

Usage: python3 tools/check_sprite_ids.py [--art PATH] [--manifest PATH]

Prints 'path: message' for each problem and exits 1. Prints 'OK sprite ids'
and exits 0 when there are no problems.
"""

import argparse
import json
import os
import re
import sys

DEFAULT_MANIFEST = os.path.join("art", "manifest.json")
DEFAULT_ART_FILE = os.path.join("web", "art.js")
DEFAULT_ART_DIR = os.path.join("web", "js", "art")

# Single-quoted or double-quoted literal on one line; backslash escapes are skipped.
STRING_RE = re.compile(r"'((?:\\.|[^'\\])*)'|\"((?:\\.|[^\"\\])*)\"")
ID_CHARS_RE = re.compile(r"[a-z0-9_]+")


def is_candidate(literal):
    return "_" in literal and ID_CHARS_RE.fullmatch(literal) is not None


def js_files_under(directory, problems):
    found = []

    def on_error(exc):
        problems.append(f"{directory}: cannot read directory: {exc}")

    for root, dirs, files in os.walk(directory, onerror=on_error):
        dirs.sort()
        for name in sorted(files):
            if name.endswith(".js"):
                found.append(os.path.join(root, name))
    return found


def load_manifest_ids(path, problems):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        problems.append(f"{path}: cannot read manifest: {exc}")
        return None
    except (ValueError, UnicodeDecodeError, RecursionError) as exc:
        problems.append(f"{path}: cannot parse manifest: {exc}")
        return None

    assets = data.get("assets") if isinstance(data, dict) else None
    if not isinstance(assets, list):
        problems.append(f"{path}: manifest has no 'assets' array")
        return None

    ids = set()
    for index, item in enumerate(assets):
        asset_id = item.get("id") if isinstance(item, dict) else None
        if not isinstance(asset_id, str):
            problems.append(f"{path}: assets[{index}] has no string 'id'")
            continue
        ids.add(asset_id)
    return ids


def scan_art_file(path, ids, problems):
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        problems.append(f"{path}: cannot read art file: {exc}")
        return

    if ids is None:
        # Manifest unavailable: its problem is already reported, so skip id checks.
        return

    reported = set()
    for line in lines:
        for match in STRING_RE.finditer(line):
            literal = match.group(1) if match.group(1) is not None else match.group(2)
            if not is_candidate(literal):
                continue
            if literal in ids or literal in reported:
                continue
            reported.add(literal)
            problems.append(f"{path}: unknown sprite id {literal}")


def main():
    parser = argparse.ArgumentParser(
        description="Check that sprite-id literals in the art sources exist in the manifest."
    )
    parser.add_argument(
        "--art",
        metavar="PATH",
        help="a .js file or a folder of .js files (scanned recursively); replaces the default art sources",
    )
    parser.add_argument(
        "--manifest",
        metavar="PATH",
        help="manifest JSON file; replaces art/manifest.json",
    )
    args = parser.parse_args()

    problems = []

    manifest_path = args.manifest if args.manifest is not None else DEFAULT_MANIFEST
    ids = load_manifest_ids(manifest_path, problems)

    if args.art is not None:
        art_targets = [args.art]
    else:
        art_targets = [DEFAULT_ART_FILE]
        if os.path.isdir(DEFAULT_ART_DIR):
            art_targets.append(DEFAULT_ART_DIR)

    art_files = []
    for target in art_targets:
        if os.path.isdir(target):
            art_files.extend(js_files_under(target, problems))
        else:
            art_files.append(target)

    for path in art_files:
        scan_art_file(path, ids, problems)

    if problems:
        for problem in problems:
            print(problem)
        return 1

    print("OK sprite ids")
    return 0


if __name__ == "__main__":
    sys.exit(main())
