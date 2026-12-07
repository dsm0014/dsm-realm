import os, struct, subprocess, sys, tempfile, unittest, zlib
from tests.helpers import write, read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "pngdiff.py")


def png(path, w, h, pixel, ctype=6, filt=0):
    """Write a w x h PNG; pixel(x, y) -> tuple of channels. filt 0 (none) or 1 (sub)."""
    bpp = 4 if ctype == 6 else 3
    raw = b""
    for y in range(h):
        line = bytearray()
        for x in range(w):
            line += bytes(pixel(x, y)[:bpp])
        if filt == 1:
            line = bytearray((line[i] - (line[i - bpp] if i >= bpp else 0)) & 255 for i in range(len(line)))
        raw += bytes([filt]) + bytes(line)
    def chunk(k, b):
        return struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
    write(path, mode="wb", data=b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0)) +
                           chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def run(*args):
    p = subprocess.run([sys.executable, "-I", TOOL] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


class PngDiffTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="pngdiff-")
        self.a, self.b = os.path.join(self.t, "a.png"), os.path.join(self.t, "b.png")

    def test_identical_even_with_different_filters_and_color_types(self):
        png(self.a, 20, 10, lambda x, y: (x * 10, y * 20, 7, 255), 6, 0)
        png(self.b, 20, 10, lambda x, y: (x * 10, y * 20, 7), 2, 1)
        self.assertEqual(run(self.a, self.b), (0, "identical"))

    def test_difference_reports_count_and_bounding_box(self):
        png(self.a, 20, 10, lambda x, y: (0, 0, 0, 255))
        png(self.b, 20, 10, lambda x, y: (255, 0, 0, 255) if 3 <= x <= 5 and 2 <= y <= 4 else (0, 0, 0, 255))
        rc, out = run(self.a, self.b)
        self.assertEqual(rc, 1)
        self.assertIn("9 of 200 pixels differ", out)
        self.assertIn("x 3..5, y 2..4", out)

    def test_tolerance_and_allowed_fraction(self):
        png(self.a, 10, 10, lambda x, y: (100, 100, 100, 255))
        png(self.b, 10, 10, lambda x, y: (104, 100, 100, 255))
        self.assertEqual(run(self.a, self.b)[1], "identical")                       # within the default tolerance of 8
        self.assertEqual(run(self.a, self.b, "--tolerance", "2")[0], 1)
        self.assertEqual(run(self.a, self.b, "--tolerance", "2", "--max-different", "1")[0], 0)

    def test_side_by_side_is_three_times_as_wide_and_marks_changed_pixels_red(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pngdiff
        png(self.a, 6, 4, lambda x, y: (10, 10, 10, 255))
        png(self.b, 6, 4, lambda x, y: (200, 10, 10, 255) if (x, y) == (2, 1) else (10, 10, 10, 255))
        out = os.path.join(self.t, "diff.png")
        pngdiff.side_by_side(self.a, self.b, out)
        w, h, bpp, rows = pngdiff.read_png(out)
        self.assertEqual((w, h), (18, 4))
        self.assertEqual(tuple(rows[1][(12 + 2) * bpp:(12 + 2) * bpp + 3]), (255, 0, 0))          # the changed pixel, in the third panel
        self.assertEqual(tuple(rows[0][(12 + 0) * bpp:(12 + 0) * bpp + 3]), (3, 3, 3))            # unchanged pixels are dimmed
        self.assertEqual(tuple(rows[1][2 * bpp:2 * bpp + 3]), (10, 10, 10))                       # panel 1 is the baseline as it was
        self.assertEqual(tuple(rows[1][(6 + 2) * bpp:(6 + 2) * bpp + 3]), (200, 10, 10))          # panel 2 is the new image

    def test_palette_pngs_with_transparency_are_read_as_rgba(self):
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pngdiff
        def chunk(k, b):
            return struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
        raw = b"".join(b"\x00" + bytes([0, 1, 2, 1]) for _ in range(2))
        data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 2, 8, 3, 0, 0, 0)) + chunk(b"PLTE", bytes([255, 0, 0, 0, 255, 0, 0, 0, 255]))
                + chunk(b"tRNS", bytes([0, 128])) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
        path = os.path.join(self.t, "pal.png")
        write(path, data, "wb")
        w, h, bpp, rows = pngdiff.read_png(path)
        self.assertEqual((w, h, bpp), (4, 2, 4))
        self.assertEqual(list(rows[0]), [255, 0, 0, 0,  0, 255, 0, 128,  0, 0, 255, 255,  0, 255, 0, 128])   # index 0 is transparent, 1 half, 2 opaque

    def test_size_mismatch_and_bad_files_exit_2(self):
        png(self.a, 4, 4, lambda x, y: (0, 0, 0, 255))
        png(self.b, 5, 4, lambda x, y: (0, 0, 0, 255))
        self.assertEqual(run(self.a, self.b)[0], 2)
        write(self.b, mode="wb", data=b"not a png")
        self.assertEqual(run(self.a, self.b)[0], 2)
        self.assertEqual(run(self.a, os.path.join(self.t, "missing.png"))[0], 2)


if __name__ == "__main__":
    unittest.main()
