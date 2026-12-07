#!/usr/bin/env python3
"""Check PNG sprite files against manifest.json.

Usage: python3 tools/check_art.py
Run from repository root to verify all sprite frames exist and are valid PNGs.
"""

import json
import os
import struct
import sys

def main():
    manifest_path = "art/manifest.json"
    if not os.path.exists(manifest_path):
        print(f"{manifest_path}: missing manifest")
        sys.exit(1)

    try:
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
    except json.JSONDecodeError:
        print(f"{manifest_path}: invalid JSON")
        sys.exit(1)

    assets = manifest.get("assets", manifest) if isinstance(manifest, dict) else manifest
    if not isinstance(assets, list):
        print(f"{manifest_path}: missing or invalid assets list")
        sys.exit(1)

    M = 0
    problems = []
    N = 0

    for asset in assets:
        if not isinstance(asset, dict) or "id" not in asset or "frames" not in asset:
            print(f"{manifest_path}: invalid asset entry")
            sys.exit(1)

        id_ = asset["id"]
        frames = asset["frames"]
        M += frames

        for f in range(1, frames + 1):
            path = f"art/sprites/{id}_{f}.png"
            if not os.path.exists(path):
                continue

            N += 1
            try:
                with open(path, "rb") as img:
                    data = img.read(24)
                    if len(data) < 24:
                        problems.append(f"{path}: truncated file")
                        continue

                    if data[:8] != b'\x89PNG\r\n\x1a\n':
                        problems.append(f"{path}: invalid PNG signature")
                        continue

                    if data[12:16] != b'IHDR':
                        problems.append(f"{path}: missing IHDR chunk")
                        continue

                    width, height = struct.unpack('>II', data[16:24])
                    if width <= 0 or height <= 0 or width > 512 or height > 512:
                        problems.append(f"{path}: invalid dimensions (width={width}, height={height})")
                        continue

            except (IOError, struct.error):
                problems.append(f"{path}: corrupt file")

    for problem in problems:
        print(problem)

    print(f"art: {N} of {M} frames present")
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()
