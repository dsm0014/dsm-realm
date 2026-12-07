#!/usr/bin/env python3
"""
Check all sprite frames in art/manifest.json exist and are valid PNGs.
Missing files are reported as 'todo' and not counted as errors.
Valid files must have PNG signature and IHDR dimensions between 1 and 512.
"""

import json
import os
import struct
import sys

def check_png_file(path):
    """Check PNG signature and IHDR dimensions for a single file."""
    try:
        with open(path, 'rb') as f:
            # Check PNG signature (first 8 bytes)
            signature = f.read(8)
            if signature != b'\x89PNG\r\n\x1a\n':
                return f'bad PNG signature'

            # Read IHDR chunk (bytes 12-20: length, 20-28: type, 28-36: width/height)
            f.seek(12)
            length_bytes = f.read(4)
            chunk_type = f.read(4)
            if chunk_type != b'IHDR':
                return 'missing IHDR chunk'

            # Read width and height (big-endian unsigned 32-bit integers)
            width_height = f.read(8)
            width, height = struct.unpack('>II', width_height)

            if width <= 0 or height <= 0:
                return 'zero or negative dimensions'
            if width > 512 or height > 512:
                return 'dimensions exceed 512'

    except (IOError, struct.error) as e:
        return f'read error: {str(e)}'

    return None

def main():
    manifest_path = 'art/manifest.json'
    if not os.path.exists(manifest_path):
        print(f'path: {manifest_path} does not exist', file=sys.stderr)
        sys.exit(1)

    try:
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
    except (IOError, json.JSONDecodeError) as e:
        print(f'path: {manifest_path} is not valid JSON: {str(e)}', file=sys.stderr)
        sys.exit(1)

    assets = manifest.get('assets', [])
    if not isinstance(assets, list):
        print(f'path: {manifest_path} has no "assets" list', file=sys.stderr)
        sys.exit(1)

    problems = []
    M = 0  # Total expected frames
    N = 0  # Present and valid frames

    for asset in assets:
        if not isinstance(asset, dict):
            continue
        asset_id = asset.get('id')
        frames = asset.get('frames')
        if not isinstance(frames, int) or frames < 1:
            continue

        M += frames
        for frame in range(1, frames + 1):
            path = f'art/sprites/{asset_id}_{frame}.png'
            if not os.path.exists(path):
                print(f'path: {path}: todo')
                continue

            N += 1
            error = check_png_file(path)
            if error:
                problems.append(f'path: {path}: {error}')

    for problem in problems:
        print(problem, file=sys.stderr)

    print(f'art: {N} of {M} frames present', file=sys.stdout)
    sys.exit(1 if problems else 0)

if __name__ == '__main__':
    main()
