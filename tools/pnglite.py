"""Standalone, stdlib-only PNG reader, cropper and writer.

This module is standalone and is not yet used by the packer. It lets the
packer run where Pillow is missing.

Supported input: non-interlaced, 8-bit RGB (colour type 2) and RGBA
(colour type 6) PNG images with compression method 0 and filter method 0.
All five PNG scanline filters are decoded. Anything else raises PngError,
naming the unsupported property.
"""

from __future__ import annotations

import struct
import zlib
from typing import Union

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# Colour type -> bytes per pixel (bit depth is always 8 here).
_CHANNELS_FOR_COLOUR_TYPE = {2: 3, 6: 4}

# Colour type -> colour type name, used only in error messages.
_COLOUR_TYPE_NAMES = {
    0: "greyscale",
    2: "RGB",
    3: "palette",
    4: "greyscale-alpha",
    6: "RGBA",
}

# Channel count -> PNG colour type, used when writing.
_COLOUR_TYPE_FOR_CHANNELS = {3: 2, 4: 6}


class PngError(ValueError):
    """Raised for invalid, truncated or unsupported PNG data."""


class Image:
    """An in-memory 8-bit RGB or RGBA image.

    pixels is a bytes object of length width * height * channels, holding
    rows top to bottom with no filter bytes.
    """

    def __init__(self, width: int, height: int, channels: int, pixels: bytes):
        if channels not in (3, 4):
            raise PngError(f"unsupported channel count {channels} (only 3 or 4)")
        if width <= 0 or height <= 0:
            raise PngError(f"invalid image size {width}x{height}")
        expected = width * height * channels
        if len(pixels) != expected:
            raise PngError(
                f"pixel buffer has {len(pixels)} bytes, expected {expected}"
            )
        self.width = width
        self.height = height
        self.channels = channels
        self.pixels = bytes(pixels)

    def __repr__(self) -> str:
        mode = "RGB" if self.channels == 3 else "RGBA"
        return f"Image({self.width}x{self.height} {mode})"


def _paeth(a: int, b: int, c: int) -> int:
    """Paeth predictor from the PNG specification."""
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _load_bytes(source: Union[bytes, bytearray, memoryview, str]) -> bytes:
    """Return PNG bytes from a bytes-like object or a file path."""
    if isinstance(source, (bytes, bytearray, memoryview)):
        return bytes(source)
    with open(source, "rb") as handle:
        return handle.read()


def _parse_chunks(data: bytes) -> list:
    """Split PNG data into (type, body) pairs, checking every chunk CRC."""
    if data[:8] != PNG_SIGNATURE:
        raise PngError("not a PNG file (bad signature)")

    chunks = []
    pos = 8
    while True:
        if pos + 8 > len(data):
            raise PngError("truncated PNG: missing chunk header")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        pos += 8
        body_end = pos + length
        chunk_end = body_end + 4
        if chunk_end > len(data):
            raise PngError(
                f"truncated PNG: {ctype.decode('ascii', 'replace')} chunk "
                "is incomplete"
            )
        body = data[pos:body_end]
        (stored_crc,) = struct.unpack(">I", data[body_end:chunk_end])
        if zlib.crc32(ctype + body) & 0xFFFFFFFF != stored_crc:
            raise PngError(
                f"CRC mismatch in {ctype.decode('ascii', 'replace')} chunk"
            )
        chunks.append((ctype, body))
        pos = chunk_end
        if ctype == b"IEND":
            break
    return chunks


def _unfilter(raw: bytes, width: int, height: int, bpp: int) -> bytes:
    """Reverse the per-row PNG scanline filters and return raw pixel rows."""
    stride = width * bpp
    row_len = stride + 1
    out = bytearray(height * stride)
    prev = bytearray(stride)  # the row above; zeros for the first row

    for y in range(height):
        ftype = raw[y * row_len]
        line = raw[y * row_len + 1:(y + 1) * row_len]
        cur = bytearray(stride)

        if ftype == 0:  # None
            cur[:] = line
        elif ftype == 1:  # Sub
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (line[i] + left) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                cur[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (line[i] + (left + prev[i]) // 2) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                cur[i] = (line[i] + _paeth(a, b, c)) & 0xFF
        else:
            raise PngError(f"unknown filter type {ftype} on row {y}")

        out[y * stride:(y + 1) * stride] = cur
        prev = cur

    return bytes(out)


def read_png(source: Union[bytes, bytearray, memoryview, str]) -> Image:
    """Decode a PNG from bytes or a file path into an Image.

    Raises PngError for invalid data or for any format outside the
    supported subset (8-bit, colour type 2 or 6, non-interlaced).
    """
    data = _load_bytes(source)
    chunks = _parse_chunks(data)

    if not chunks or chunks[0][0] != b"IHDR":
        raise PngError("missing IHDR chunk")
    ihdr = chunks[0][1]
    if len(ihdr) != 13:
        raise PngError("malformed IHDR chunk")

    (width, height, bit_depth, colour_type,
     compression, filter_method, interlace) = struct.unpack(">IIBBBBB", ihdr)

    if width == 0 or height == 0:
        raise PngError(f"invalid image size {width}x{height}")
    if bit_depth != 8:
        raise PngError(f"unsupported bit depth {bit_depth} (only 8 is supported)")
    if colour_type not in _CHANNELS_FOR_COLOUR_TYPE:
        name = _COLOUR_TYPE_NAMES.get(colour_type, "unknown")
        raise PngError(
            f"unsupported colour type {colour_type} ({name}); "
            "only 2 (RGB) and 6 (RGBA) are supported"
        )
    if compression != 0:
        raise PngError(f"unsupported compression method {compression}")
    if filter_method != 0:
        raise PngError(f"unsupported filter method {filter_method}")
    if interlace != 0:
        raise PngError("interlaced images are not supported")

    idat = b"".join(body for ctype, body in chunks if ctype == b"IDAT")
    if not idat:
        raise PngError("missing IDAT chunk")
    try:
        raw = zlib.decompress(idat)
    except zlib.error as exc:
        raise PngError(f"corrupt compressed image data: {exc}") from exc

    bpp = _CHANNELS_FOR_COLOUR_TYPE[colour_type]
    expected = height * (width * bpp + 1)
    if len(raw) != expected:
        raise PngError(
            f"decoded image data has {len(raw)} bytes, expected {expected}"
        )

    pixels = _unfilter(raw, width, height, bpp)
    return Image(width, height, bpp, pixels)


def crop(image: Image, x: int, y: int, width: int, height: int) -> Image:
    """Return a new Image containing the given rectangle of image.

    The rectangle must lie entirely within the image bounds, otherwise
    PngError is raised.
    """
    if width <= 0 or height <= 0:
        raise PngError(f"crop size must be positive, got {width}x{height}")
    if x < 0 or y < 0:
        raise PngError(f"crop origin must be non-negative, got ({x}, {y})")
    if x + width > image.width or y + height > image.height:
        raise PngError(
            f"crop rectangle ({x}, {y}, {width}, {height}) is outside the "
            f"{image.width}x{image.height} image"
        )

    channels = image.channels
    stride = image.width * channels
    row_bytes = width * channels
    col_offset = x * channels

    pixels = bytearray()
    for row in range(y, y + height):
        start = row * stride + col_offset
        pixels += image.pixels[start:start + row_bytes]
    return Image(width, height, channels, bytes(pixels))


def _chunk(ctype: bytes, body: bytes) -> bytes:
    """Build one PNG chunk: length, type, data and CRC over type plus data."""
    crc = zlib.crc32(ctype + body) & 0xFFFFFFFF
    return struct.pack(">I", len(body)) + ctype + body + struct.pack(">I", crc)


def encode_png(image: Image) -> bytes:
    """Encode an Image as PNG bytes (8-bit, no interlace, filter 0 per row)."""
    colour_type = _COLOUR_TYPE_FOR_CHANNELS[image.channels]
    stride = image.width * image.channels

    raw = bytearray()
    for y in range(image.height):
        raw.append(0)  # filter type None
        raw += image.pixels[y * stride:(y + 1) * stride]

    ihdr = struct.pack(
        ">IIBBBBB", image.width, image.height, 8, colour_type, 0, 0, 0
    )
    return (
        PNG_SIGNATURE
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw)))
        + _chunk(b"IEND", b"")
    )


def write_png(image: Image, path=None) -> bytes:
    """Encode image as PNG. Write it to path if given, and return the bytes."""
    data = encode_png(image)
    if path is not None:
        with open(path, "wb") as handle:
            handle.write(data)
    return data
