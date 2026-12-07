#!/usr/bin/env python3
"""Check that all sprite IDs referenced in JavaScript files are defined in the manifest.

This script verifies that every quoted string literal containing an underscore in
JavaScript files (art.js and recursively under js/art/) matches an ID in the manifest.
It handles errors gracefully and reports problems without crashing.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description='Check sprite IDs in JavaScript files against manifest.')
    parser.add_argument('--art', help='Path to JS file or folder containing JS files to check (default: web/art.js and web/js/art/)')
    parser.add_argument('--manifest', help='Path to manifest JSON file (default: art/manifest.json)')
    args = parser.parse_args()

    # Resolve repository root as parent of script's directory
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent

    # Default paths
    manifest_path = repo_root / 'art' / 'manifest.json'
    art_paths = [repo_root / 'web' / 'art.js']

    # Add art/ subfolder if it exists
    art_js_dir = repo_root / 'web' / 'js' / 'art'
    if art_js_dir.exists():
        for js_file in art_js_dir.rglob('*.js'):
            art_paths.append(js_file)

    # Override defaults if arguments provided
    if args.manifest:
        manifest_path = Path(args.manifest)
    if args.art:
        art_path = Path(args.art)
        if art_path.is_file():
            art_paths = [art_path]
        elif art_path.is_dir():
            art_paths = [f for f in art_path.rglob('*.js')]

    # Load manifest
    try:
        with manifest_path.open('r', encoding='utf-8', errors='replace') as f:
            manifest = json.load(f)
        manifest_ids = {asset['id'] for asset in manifest.get('assets', [])}
    except Exception as e:
        print(f"{manifest_path}: failed to read manifest: {str(e)}")
        sys.exit(1)

    # Regex to match quoted strings with underscore and alphanumeric+underscore chars
    id_pattern = re.compile(r'([\'"])(.*?[a-z0-9_]*_[a-z0-9_]*?)\1')

    problems = []

    for js_path in art_paths:
        try:
            with js_path.open('r', encoding='utf-8', errors='replace') as f:
                for line_num, line in enumerate(f, 1):
                    for match in id_pattern.finditer(line):
                        sprite_id = match.group(2)
                        if '_' in sprite_id and sprite_id not in manifest_ids:
                            problems.append(f"{js_path}: unknown sprite id '{sprite_id}' at line {line_num}")
        except Exception as e:
            problems.append(f"{js_path}: failed to read file: {str(e)}")

    if problems:
        for problem in problems:
            print(problem)
        sys.exit(1)
    else:
        print("OK sprite ids")
        sys.exit(0)

if __name__ == '__main__':
    main()
