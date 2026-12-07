#!/usr/bin/env python3
"""Compare two PNG files (spec 18 visual tests). Standard library only (zlib); 8-bit, non-interlaced RGB, RGBA or palette (with tRNS) PNGs.

  python3 tools/pngdiff.py A.png B.png [--tolerance N] [--max-different FRACTION]

A pixel differs when any channel differs by more than N (default 8). Prints `identical`, or the number and fraction of
differing pixels with their bounding box. Exit 0 when the fraction of differing pixels is at most --max-different
(default 0.0005), else 1; exit 2 on an unreadable or unsupported file.
"""
import struct, sys, zlib


def read_png(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("%s: not a PNG" % path)
    pos, idat, hdr, plte, trns = 8, [], None, b"", b""
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if kind == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            plte = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if hdr is None:
        raise ValueError("%s: no IHDR" % path)
    w, h, depth, ctype, _, _, interlace = hdr
    if depth != 8 or ctype not in (2, 3, 6) or interlace or (ctype == 3 and not plte):
        raise ValueError("%s: only 8-bit RGB, RGBA or palette, non-interlaced PNG is supported" % path)
    bpp = {2: 3, 3: 1, 6: 4}[ctype]
    raw = zlib.decompress(b"".join(idat))
    stride, rows, prev = w * bpp, [], bytearray(w * bpp)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    if ctype == 3:                                    # palette: expand to RGBA rows
        table = [plte[i:i + 3] + bytes([trns[i // 3] if i // 3 < len(trns) else 255]) for i in range(0, len(plte), 3)]
        rows = [bytearray(b"".join(table[v] if v < len(table) else b"\0\0\0\xff" for v in row)) for row in rows]
        bpp = 4
    return w, h, bpp, rows


def write_png(path, w, h, rows):
    """Write 8-bit RGB rows (bytes of length w*3 each) as a PNG."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def side_by_side(a, b, out, tolerance=8):
    """Write baseline | new | difference (changed pixels in red over a dimmed copy of the new image) next to each other."""
    (w, h, bpp, ra), (_, _, bpp2, rb) = read_png(a), read_png(b)
    rows = []
    for y in range(h):
        la, lb, diff = ra[y], rb[y], bytearray()
        for x in range(w):
            pa, pb = la[x * bpp:x * bpp + 3], lb[x * bpp2:x * bpp2 + 3]
            changed = any(abs(pa[i] - pb[i]) > tolerance for i in range(3))
            diff += bytes((255, 0, 0)) if changed else bytes(v // 3 for v in pb)
        rows.append(b"".join(bytes(la[x * bpp:x * bpp + 3]) for x in range(w)) + b"".join(bytes(lb[x * bpp2:x * bpp2 + 3]) for x in range(w)) + bytes(diff))
    write_png(out, w * 3, h, rows)


def compare(a, b, tolerance=8):
    """(different pixel count, bounding box or None, total pixels); sizes must match."""
    (w, h, bpp, ra), (w2, h2, bpp2, rb) = read_png(a), read_png(b)
    if (w, h) != (w2, h2):
        raise ValueError("size differs: %dx%d against %dx%d" % (w, h, w2, h2))
    diff, box = 0, None
    for y in range(h):
        la, lb = ra[y], rb[y]
        if la == lb:
            continue
        for x in range(w):
            pa, pb = la[x * bpp:x * bpp + 3], lb[x * bpp2:x * bpp2 + 3]
            if any(abs(pa[i] - pb[i]) > tolerance for i in range(3)):
                diff += 1
                box = (x, y, x, y) if box is None else (min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y))
    return diff, box, w * h


def main(argv):
    args = [x for x in argv if not x.startswith("--")]
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    if len(args) - len(opts) != 2:
        print(__doc__)
        return 2
    paths = [x for x in args if x not in opts.values()]
    try:
        diff, box, total = compare(paths[0], paths[1], int(opts.get("--tolerance", 8)))
    except (OSError, ValueError, zlib.error) as e:
        print("pngdiff: %s" % e)
        return 2
    if not diff:
        print("identical")
        return 0
    frac = diff / total
    print("%d of %d pixels differ (%.4f%%), bounding box x %d..%d, y %d..%d" % (diff, total, frac * 100, box[0], box[2], box[1], box[3]))
    return 0 if frac <= float(opts.get("--max-different", 0.0005)) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
