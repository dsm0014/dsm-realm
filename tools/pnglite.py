"""Minimal standard-library PNG reader, cropper and writer.

Supports non-interlaced, 8-bit RGB (colour type 2) and RGBA (colour type 6)
PNG files. Only zlib and struct are used; Pillow is not required.
"""

import struct
import zlib

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class PngFormatError(ValueError):
    """Raised when a PNG file is malformed or uses an unsupported format."""


class Image:
    """A decoded image holding its dimensions and unfiltered pixel rows."""

    def __init__(self, width, height, channels, rows):
        """Store the image dimensions, channel count and pixel rows.

        rows is a list of bytearray objects, one per scanline, each holding
        width * channels bytes with no filter byte.
        """
        self.width = width
        self.height = height
        self.channels = channels
        self.rows = rows


def _paeth(a, b, c):
    """Return the Paeth predictor for left a, up b and upper-left c.

    Ties are resolved in the order left, up, upper-left, as the PNG spec
    requires.
    """
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter_rows(data, width, height, bpp):
    """Reverse the five PNG scanline filters and return the pixel rows.

    data is the decompressed IDAT stream. Each row begins with a filter
    type byte. Neighbours outside the image are treated as 0.
    """
    stride = width * bpp
    if len(data) < height * (stride + 1):
        raise PngFormatError("image data is truncated")
    rows = []
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        ftype = data[pos]
        line = bytearray(data[pos + 1:pos + 1 + stride])
        pos += stride + 1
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
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + _paeth(a, b, c)) & 0xFF
        else:
            raise PngFormatError("unknown filter type %d" % ftype)
        rows.append(line)
        prev = line
    return rows


def _chunk(ctype, data):
    """Build a PNG chunk with its length prefix and CRC suffix."""
    body = ctype + data
    return (struct.pack(">I", len(data)) + body
            + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))


def read_png(path):
    """Read a non-interlaced 8-bit RGB or RGBA PNG and return an Image.

    Raises PngFormatError for a bad signature, bad CRC, missing IHDR or
    IDAT, unsupported header properties, or corrupt pixel data.
    """
    with open(path, "rb") as fh:
        blob = fh.read()
    if blob[:8] != PNG_SIGNATURE:
        raise PngFormatError("bad PNG signature")
    pos = 8
    ihdr = None
    idat = []
    while pos + 8 <= len(blob):
        length, ctype = struct.unpack(">I4s", blob[pos:pos + 8])
        start = pos + 8
        end = start + length
        if end + 4 > len(blob):
            raise PngFormatError("truncated %r chunk" % ctype)
        data = blob[start:end]
        crc = struct.unpack(">I", blob[end:end + 4])[0]
        if zlib.crc32(ctype + data) & 0xFFFFFFFF != crc:
            raise PngFormatError("CRC mismatch in %r chunk" % ctype)
        pos = end + 4
        if ctype == b"IHDR":
            ihdr = data
        elif ctype == b"IDAT":
            idat.append(data)
        elif ctype == b"IEND":
            break
    if ihdr is None:
        raise PngFormatError("missing IHDR chunk")
    if len(ihdr) != 13:
        raise PngFormatError("malformed IHDR chunk")
    if not idat:
        raise PngFormatError("missing IDAT chunk")

    width, height, bit_depth, colour, comp, filt, interlace = struct.unpack(
        ">IIBBBBB", ihdr)
    if width == 0 or height == 0:
        raise PngFormatError("invalid image size %dx%d" % (width, height))
    if bit_depth != 8:
        raise PngFormatError(
            "unsupported bit depth %d (only 8 is supported)" % bit_depth)
    if colour == 2:
        channels = 3
    elif colour == 6:
        channels = 4
    else:
        raise PngFormatError(
            "unsupported colour type %d (only 2 RGB and 6 RGBA are supported)"
            % colour)
    if comp != 0:
        raise PngFormatError("unsupported compression method %d" % comp)
    if filt != 0:
        raise PngFormatError("unsupported filter method %d" % filt)
    if interlace != 0:
        raise PngFormatError(
            "unsupported interlace method %d (interlaced PNG is not supported)"
            % interlace)

    try:
        raw = zlib.decompress(b"".join(idat))
    except zlib.error as exc:
        raise PngFormatError("corrupt IDAT data: %s" % exc) from exc
    rows = _unfilter_rows(raw, width, height, channels)
    return Image(width, height, channels, rows)


def crop(image, x, y, w, h):
    """Return a new Image containing the rectangle (x, y, w, h).

    Raises ValueError if w or h is not positive or the rectangle is not
    fully inside the image.
    """
    if w <= 0 or h <= 0:
        raise ValueError("crop width and height must be positive")
    if x < 0 or y < 0 or x + w > image.width or y + h > image.height:
        raise ValueError("crop rectangle lies outside the image")
    bpp = image.channels
    start = x * bpp
    end = (x + w) * bpp
    rows = [bytearray(row[start:end]) for row in image.rows[y:y + h]]
    return Image(w, h, image.channels, rows)


def write_png(image, path):
    """Write an Image to path as an 8-bit PNG with filter type 0 on each row.

    The colour type is chosen from the channel count: 3 gives RGB and 4
    gives RGBA.
    """
    if image.channels == 3:
        colour = 2
    elif image.channels == 4:
        colour = 6
    else:
        raise ValueError("channels must be 3 (RGB) or 4 (RGBA)")
    stride = image.width * image.channels
    raw = bytearray()
    for row in image.rows:
        if len(row) != stride:
            raise ValueError("row length does not match image width")
        raw.append(0)
        raw.extend(row)
    ihdr = struct.pack(">IIBBBBB", image.width, image.height, 8, colour, 0, 0, 0)
    out = bytearray(PNG_SIGNATURE)
    out += _chunk(b"IHDR", ihdr)
    out += _chunk(b"IDAT", zlib.compress(bytes(raw)))
    out += _chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(out)
