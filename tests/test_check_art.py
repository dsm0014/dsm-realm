import json, os, shutil, struct, subprocess, sys, tempfile, unittest, zlib
from tests.helpers import write

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "check_art.py")


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def png(w=2, h=2):
    raw = b"".join(b"\x00" + b"\x10\x20\x30\xff" * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def run(*args):
    p = subprocess.run([sys.executable, "-I", TOOL] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout


class CheckArtTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="check-art-")
        os.makedirs(self.t + "/art/sprites")
        write(self.t + "/art/manifest.json", json.dumps({"assets": [{"id": "a", "frames": 2}, {"id": "b", "frames": 1}]}))

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def put(self, name, data):
        with open(self.t + "/art/sprites/" + name, "wb") as fh:
            fh.write(data)

    def test_this_repository_passes(self):
        code, out = run()
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"art: (\d+) of \1 frames present")

    def test_missing_frames_are_todo_and_do_not_fail(self):
        self.put("a_1.png", png())
        code, out = run("--root", self.t)
        self.assertEqual(code, 0)
        self.assertIn("todo: art/sprites/a_2.png", out)
        self.assertIn("todo: art/sprites/b_1.png", out)
        self.assertIn("1 of 3 frames present", out)

    def test_corrupt_png_is_an_error(self):
        good = png()
        self.put("a_1.png", good)
        self.put("a_2.png", good[:-20])                                   # truncated
        self.put("b_1.png", good[:40] + bytes([good[40] ^ 0xFF]) + good[41:])  # flipped byte: checksum fails
        code, out = run("--root", self.t)
        self.assertEqual(code, 1)
        self.assertIn("error: art/sprites/a_2.png", out)
        self.assertIn("error: art/sprites/b_1.png", out)
        self.assertNotIn("a_1.png", out)

    def test_not_a_png_and_oversize_are_errors(self):
        self.put("a_1.png", b"hello world, not an image at all, no png here.....")
        self.put("a_2.png", png(600, 2))
        self.put("b_1.png", png())
        code, out = run("--root", self.t)
        self.assertEqual(code, 1)
        self.assertIn("bad PNG signature", out)
        self.assertIn("out of range", out)

    def test_bad_manifest_fails(self):
        write(self.t + "/art/manifest.json", "{nope")
        self.assertEqual(run("--root", self.t)[0], 1)


if __name__ == "__main__":
    unittest.main()
