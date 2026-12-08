"""Pillow-free PNG reader and writer for the packer.

Purpose: a stdlib-only (zlib and struct) PNG reader so the packer can run
where Pillow is missing. It decodes non-interlaced 8-bit RGB (color type 2)
and RGBA (color type 6) PNGs, supports rectangle cropping, and writes
images back out as PNG. This module is not yet wired into the packer.
"""

import struct
import zlib
from collections import namedtuple

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

PngImage = namedtuple("PngImage", ["width", "height", "channels", "rows"])
PngImage.__doc__ = (
    "Decoded image: width and height in pixels, channels (3 for RGB, 4 for RGBA), "
    "and rows, a list of bytes objects with width * channels bytes per row."
)


def _chunk_name(ctype):
    return ctype.decode("ascii", "replace")


def _read_chunks(data):
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG file: bad signature")

    chunks = []
    n = len(data)
    pos = 8
    while True:
        if pos + 8 > n:
            raise ValueError("truncated PNG: incomplete chunk header")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        pos += 8
        end = pos + length
        if end + 4 > n:
            raise ValueError(
                "truncated PNG: %s chunk data or CRC is incomplete"
                % _chunk_name(ctype)
            )
        cdata = data[pos:end]
        (crc,) = struct.unpack(">I", data[end:end + 4])
        if (zlib.crc32(ctype + cdata) & 0xFFFFFFFF) != crc:
            raise ValueError("CRC mismatch in %s chunk" % _chunk_name(ctype))
        chunks.append((ctype, cdata))
        pos = end + 4
        if ctype == b"IEND":
            break
    return chunks


def _check_supported(bit_depth, color_type, compression, filter_method, interlace):
    if color_type == 3:
        raise ValueError(
            "unsupported PNG feature: palette (color type 3); "
            "only RGB (color type 2) and RGBA (color type 6) are supported"
        )
    if color_type == 0:
        raise ValueError(
            "unsupported PNG feature: grayscale (color type 0); "
            "only RGB (color type 2) and RGBA (color type 6) are supported"
        )
    if color_type == 4:
        raise ValueError(
            "unsupported PNG feature: grayscale with alpha (color type 4); "
            "only RGB (color type 2) and RGBA (color type 6) are supported"
        )
    if color_type not in (2, 6):
        raise ValueError(
            "unsupported PNG feature: unknown color type %d" % color_type
        )
    if bit_depth != 8:
        raise ValueError(
            "unsupported PNG feature: bit depth %d; only 8-bit is supported"
            % bit_depth
        )
    if interlace == 1:
        raise ValueError(
            "unsupported PNG feature: Adam7 interlacing (interlace method 1); "
            "only non-interlaced images are supported"
        )
    if interlace != 0:
        raise ValueError(
            "unsupported PNG feature: interlace method %d" % interlace
        )
    if compression != 0:
        raise ValueError(
            "invalid PNG: unknown compression method %d" % compression
        )
    if filter_method != 0:
        raise ValueError(
            "invalid PNG: unknown filter method %d" % filter_method
        )


def _paeth(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter(raw, width, height, bpp):
    stride = width * bpp
    rows = []
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        ftype = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride

        if ftype == 0:
            pass
        elif ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                if i >= bpp:
                    a = line[i - bpp]
                    c = prev[i - bpp]
                else:
                    a = 0
                    c = 0
                line[i] = (line[i] + _paeth(a, prev[i], c)) & 0xFF
        else:
            raise ValueError("invalid PNG: unknown filter type %d" % ftype)

        rows.append(bytes(line))
        prev = line
    return rows


def decode_png(data):
    """Decode PNG bytes into a PngImage."""
    chunks = _read_chunks(data)
    if not chunks or chunks[0][0] != b"IHDR":
        raise ValueError("invalid PNG: IHDR must be the first chunk")

    ihdr = chunks[0][1]
    if len(ihdr) != 13:
        raise ValueError("invalid PNG: IHDR has wrong length")
    (width, height, bit_depth, color_type,
     compression, filter_method, interlace) = struct.unpack(">IIBBBBB", ihdr)

    _check_supported(bit_depth, color_type, compression, filter_method, interlace)

    if width <= 0 or height <= 0:
        raise ValueError("invalid PNG: width and height must be positive")

    channels = 3 if color_type == 2 else 4

    idat = b"".join(cdata for ctype, cdata in chunks if ctype == b"IDAT")
    if not idat:
        raise ValueError("invalid PNG: no IDAT chunk")
    try:
        raw = zlib.decompress(idat)
    except zlib.error as exc:
        raise ValueError("invalid PNG: bad zlib stream: %s" % exc)

    expected = height * (1 + width * channels)
    if len(raw) < expected:
        raise ValueError("truncated PNG: image data is shorter than expected")

    rows = _unfilter(raw, width, height, channels)
    return PngImage(width, height, channels, rows)


def read_png(path):
    """Read a non-interlaced 8-bit RGB or RGBA PNG file into a PngImage."""
    with open(path, "rb") as f:
        data = f.read()
    return decode_png(data)


def crop(image, x, y, w, h):
    """Return a PngImage containing the rectangle (x, y, w, h) of image."""
    if w <= 0 or h <= 0:
        raise ValueError("crop rectangle is empty")
    if x < 0 or y < 0 or x + w > image.width or y + h > image.height:
        raise ValueError("crop rectangle is outside the image bounds")

    bpp = image.channels
    x0 = x * bpp
    x1 = (x + w) * bpp
    rows = [bytes(image.rows[yy][x0:x1]) for yy in range(y, y + h)]
    return PngImage(w, h, image.channels, rows)


def _chunk(ctype, data):
    return (
        struct.pack(">I", len(data))
        + ctype
        + data
        + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
    )


def write_png(path, image):
    """Encode a PngImage as an 8-bit RGB or RGBA PNG file (filter type 0)."""
    if image.channels not in (3, 4):
        raise ValueError("write_png supports only 3 (RGB) or 4 (RGBA) channels")
    if image.width <= 0 or image.height <= 0:
        raise ValueError("write_png: width and height must be positive")
    if len(image.rows) != image.height:
        raise ValueError("write_png: row count does not match image height")

    stride = image.width * image.channels
    raw = bytearray()
    for row in image.rows:
        if len(row) != stride:
            raise ValueError("write_png: row length does not match width")
        raw.append(0)
        raw += row

    color_type = 2 if image.channels == 3 else 6
    ihdr = struct.pack(">IIBBBBB", image.width, image.height, 8, color_type, 0, 0, 0)

    out = (
        PNG_SIGNATURE
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw)))
        + _chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(out)
