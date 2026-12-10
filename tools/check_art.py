"""Check the committed sprites against art/manifest.json (standard library only).

    python3 tools/check_art.py [--root DIR]

A missing frame is reported as "todo" (the app falls back to its procedural drawing) and does not fail the run; an unreadable,
corrupt or oversize PNG is an error and exits 1. A PNG is corrupt when its signature, chunk lengths, chunk checksums, header,
image data or end marker are wrong.
"""
import argparse, json, os, struct, sys, zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_SIZE = 512

def load_assets(manifest):
    try:
        with open(manifest, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        print("%s: %s" % (manifest, e))
        return None
    assets = data.get("assets") if isinstance(data, dict) else data
    if not isinstance(assets, list):
        print("%s: expected a list or an object with an 'assets' list" % manifest)
        return None
    for asset in assets:
        if not isinstance(asset, dict) or not isinstance(asset.get("id"), str) or not isinstance(asset.get("frames"), int):
            print("%s: each asset needs a string 'id' and an integer 'frames'" % manifest)
            return None
    return assets

def check_png(path):
    """None when the file is a well-formed PNG within the size limit, else a message."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        return "cannot read file: %s" % e
    if len(data) < 33 or data[:8] != PNG_SIGNATURE:
        return "bad PNG signature" if data[:8] != PNG_SIGNATURE else "file too short for a PNG"
    pos, size, idat, ended = 8, None, [], False
    while pos < len(data):
        if pos + 12 > len(data):
            return "truncated chunk header"
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + length
        if end + 4 > len(data):
            return "truncated %s chunk" % kind.decode("latin-1")
        body = data[pos + 8:end]
        if struct.unpack(">I", data[end:end + 4])[0] != zlib.crc32(kind + body) & 0xFFFFFFFF:
            return "checksum mismatch in %s chunk" % kind.decode("latin-1")
        if pos == 8:
            if kind != b"IHDR" or length != 13:
                return "missing IHDR chunk"
            size = struct.unpack(">II", body[:8])
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            ended = True
            break
        pos = end + 4
    if not ended:
        return "missing IEND chunk"
    if not (0 < size[0] <= MAX_SIZE and 0 < size[1] <= MAX_SIZE):
        return "size %dx%d out of range (1..%d)" % (size[0], size[1], MAX_SIZE)
    try:
        zlib.decompress(b"".join(idat))
    except zlib.error as e:
        return "image data does not decompress: %s" % e
    return None

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), help="repository root")
    a = ap.parse_args(argv)
    assets = load_assets(os.path.join(a.root, "art", "manifest.json"))
    if assets is None:
        return 1
    total = present = problems = 0
    for asset in assets:
        for n in range(1, asset["frames"] + 1):
            total += 1
            rel = "art/sprites/%s_%d.png" % (asset["id"], n)
            path = os.path.join(a.root, rel)
            if not os.path.exists(path):
                print("todo: " + rel)
                continue
            message = check_png(path)
            if message is None:
                present += 1
            else:
                print("error: %s: %s" % (rel, message))
                problems += 1
    print("art: %d of %d frames present%s" % (present, total, ", %d with errors" % problems if problems else ""))
    return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main())
