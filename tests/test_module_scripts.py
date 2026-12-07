"""Spec 19: the page loads its code as module scripts (no inline script), and every file that declares a top-level name registers it on the
global object, so the other modules and the plain-script Node tests still find it."""
import os, re, unittest

from tests.helpers import read

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")


class ModuleScriptTests(unittest.TestCase):
    def test_every_script_is_a_module_and_none_is_inline(self):
        html = read(os.path.join(WEB, "index.html"), encoding="utf-8")
        tags = re.findall(r"<script\b[^>]*>", html)
        self.assertGreater(len(tags), 10)
        for t in tags:
            self.assertIn('type="module"', t, t)
            self.assertIn("src=", t, t)

    def test_top_level_names_are_registered_on_the_global_object(self):
        html = read(os.path.join(WEB, "index.html"), encoding="utf-8")
        for f in re.findall(r'<script[^>]*\bsrc="([^"]+)"', html):
            src = read(os.path.join(WEB, f), encoding="utf-8")
            for name in re.findall(r"^var\s+(\w+)\s*=", src, re.M):
                self.assertIn("globalThis.%s = %s;" % (name, name), src, "%s does not register %s" % (f, name))


if __name__ == "__main__":
    unittest.main()
