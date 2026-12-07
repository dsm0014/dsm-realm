"""Check PNG frames under art/sprites against art/manifest.json (standard library only)."""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def check_png(path):
    """Return a problem message for a PNG file, or None if its header is valid."""
    try:
        with path.open("rb") as f:
            head = f.read(24)
    except OSError as exc:
        return f"unreadable: {exc.strerror or exc}"
    if len(head) < 24:
        return "shorter than 24 bytes"
    if head[:8] != PNG_SIG:
        return "missing PNG signature"
    if head[12:16] != b"IHDR":
        return "missing IHDR chunk"
    width, height = struct.unpack(">II", head[16:24])
    if not (0 < width <= 512 and 0 < height <= 512):
        return f"invalid size {width}x{height} (must be 1..512)"
    return None


def main():
    manifest = ROOT / "art" / "manifest.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"art/manifest.json: {exc}", file=sys.stderr)
        return 1
    assets = data.get("assets") if isinstance(data, dict) else data
    if not isinstance(assets, list):
        print("art/manifest.json: expected a list of assets or an object with an 'assets' list",
              file=sys.stderr)
        return 1

    problems = total = present = 0
    for index, asset in enumerate(assets):
        asset_id = asset.get("id") if isinstance(asset, dict) else None
        frames = asset.get("frames") if isinstance(asset, dict) else None
        if (not isinstance(asset_id, str) or not isinstance(frames, int)
                or isinstance(frames, bool) or frames < 0):
            print(f"art/manifest.json: asset {index}: needs string 'id' and integer 'frames' >= 0",
                  file=sys.stderr)
            problems += 1
            continue
        for frame in range(1, frames + 1):
            total += 1
            rel = f"art/sprites/{asset_id}_{frame}.png"
            path = ROOT / rel
            if not path.is_file():
                print(f"{rel}: todo, missing")
                continue
            present += 1
            message = check_png(path)
            if message:
                print(f"{rel}: {message}", file=sys.stderr)
                problems += 1

    print(f"art: {present} of {total} frames present")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
