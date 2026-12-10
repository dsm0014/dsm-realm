import os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "check_contrast.py")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_contrast as C
from tests.helpers import write, read

CSS = ":root { --bg: #000000; --panel: #111111; --panel-2: #222222; --ink: #ffffff; --muted: #cccccc; --gold: #ffd700; --line: #333333;\n  --ok: #00ff00; --fail: #ff6666; --capped: #ffcc00; --skip: #bbbbbb; --focus: #ffff00; }\n"
ART = "var art = (function () {\n  var COL = {\n    bg: '#000000', ink: '#ffffff', muted: '#cccccc', gold: '#ffd700', ground: '#111111'\n  };\n})();\n"


def run_on(root):
    p = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import check_contrast as C; sys.exit(C.main(%r))" % (os.path.join(ROOT, "tools"), root)],
                       capture_output=True, text=True)
    return p.returncode, p.stdout


class ContrastTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="contrast-")
        os.makedirs(os.path.join(self.t, "web", "js", "art"))

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def put(self, css=CSS, art=ART):
        write(os.path.join(self.t, "web", "style.css"), css)
        write(os.path.join(self.t, "web", "js", "art", "core.js"), art)

    def test_known_ratios(self):
        self.assertAlmostEqual(C.ratio((0, 0, 0), (255, 255, 255)), 21.0, places=3)
        self.assertAlmostEqual(C.ratio((255, 255, 255), (255, 255, 255)), 1.0, places=3)
        self.assertAlmostEqual(C.ratio((119, 119, 119), (255, 255, 255)), 4.48, places=2)      # #777 on white just fails 4.5
        self.assertEqual(C.parse("#fff"), (255, 255, 255))
        self.assertIsNone(C.parse("rgba(0,0,0,0.5)"))

    def test_this_repository_passes(self):
        self.assertEqual(subprocess.run([sys.executable, "-I", TOOL], capture_output=True, text=True).stdout.strip(), "OK contrast")

    def test_a_good_palette_passes_and_a_low_contrast_text_colour_is_reported(self):
        self.put()
        self.assertEqual(run_on(self.t), (0, "OK contrast\n"))
        self.put(css=CSS.replace("--muted: #cccccc", "--muted: #222222"))
        rc, out = run_on(self.t)
        self.assertEqual(rc, 1)
        self.assertIn("css:muted on css:bg", out)
        self.assertIn("needs 4.5:1", out)

    def test_a_colour_that_is_not_plain_hex_is_reported_not_ignored(self):
        self.put(art=ART.replace("'#ffffff'", "'rgba(255,255,255,0.9)'"))
        rc, out = run_on(self.t)
        self.assertEqual(rc, 1)
        self.assertIn("art:ink: not a plain hex colour", out)

    def test_unreadable_input_fails(self):
        self.assertEqual(run_on(self.t)[0], 1)


if __name__ == "__main__":
    unittest.main()
