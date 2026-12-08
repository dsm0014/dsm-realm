import json
import struct
import sys

MANIFEST = "art/manifest.json"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_SIZE = 512


def load_assets():
    try:
        with open(MANIFEST, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        print(f"{MANIFEST}: {e}")
        return None
    assets = data.get("assets") if isinstance(data, dict) else data
    if not isinstance(assets, list):
        print(f"{MANIFEST}: expected a list or an object with an 'assets' list")
        return None
    for asset in assets:
        if (not isinstance(asset, dict)
                or not isinstance(asset.get("id"), str)
                or not isinstance(asset.get("frames"), int)):
            print(f"{MANIFEST}: each asset needs a string 'id' and an integer 'frames'")
            return None
    return assets


def check_png(path):
    try:
        with open(path, "rb") as f:
            data = f.read(24)
    except OSError as e:
        return f"cannot read file: {e}"
    if len(data) < 24:
        return "file too short for a PNG header"
    if data[:8] != PNG_SIGNATURE:
        return "bad PNG signature"
    if data[12:16] != b"IHDR":
        return "missing IHDR chunk"
    width, height = struct.unpack(">II", data[16:24])
    if not (0 < width <= MAX_SIZE and 0 < height <= MAX_SIZE):
        return f"size {width}x{height} out of range (1..{MAX_SIZE})"
    return None


def main():
    assets = load_assets()
    if assets is None:
        return 1

    total = 0
    present = 0
    problems = 0
    for asset in assets:
        for n in range(1, asset["frames"] + 1):
            total += 1
            path = f"art/sprites/{asset['id']}_{n}.png"
            try:
                with open(path, "rb"):
                    pass
            except FileNotFoundError:
                print(f"todo: {path}")
                continue
            except OSError as e:
                print(f"{path}: cannot read file: {e}")
                problems += 1
                continue
            present += 1
            message = check_png(path)
            if message is not None:
                print(f"{path}: {message}")
                problems += 1

    print(f"art: {present} of {total} frames present")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
