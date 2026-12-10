"""Spec 19: the page loads one module entry point (web/js/main.js) and has no inline script; the code is real ES modules (import and
export, no globalThis registration), every module the spec lists exists, and every relative import resolves to a file."""
import os, re, unittest

from tests.helpers import read

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
JS = os.path.join(WEB, "js")
LISTED = ["main", "net", "world", "layout", "board-layout", "replay", "tooltips", "panel", "listview", "input", "effects", "atlas", "demo",
          "art/core", "art/villagers", "art/stations", "art/terrain", "art/icons"]


def modules():
    return [os.path.join(dp, f) for dp, _, fs in os.walk(JS) for f in fs if f.endswith(".js")]


class ModuleScriptTests(unittest.TestCase):
    def test_one_module_entry_point_and_no_inline_script(self):
        html = read(os.path.join(WEB, "index.html"), encoding="utf-8")
        tags = re.findall(r"<script\b[^>]*>", html)
        self.assertEqual(len(tags), 1, tags)
        self.assertIn('type="module"', tags[0])
        self.assertIn('src="js/main.js"', tags[0])
        self.assertNotRegex(html, r"<script\b[^>]*>\s*[^<\s]")        # a script tag with a body is inline

    def test_the_listed_modules_exist_and_nothing_else_is_left_in_web(self):
        for m in LISTED:
            self.assertTrue(os.path.isfile(os.path.join(JS, m + ".js")), m)
        self.assertEqual(sorted(f for f in os.listdir(WEB) if f.endswith(".js")), [])

    def test_every_module_is_an_es_module_without_global_registration(self):
        for path in modules():
            src = read(path, encoding="utf-8")
            self.assertNotIn("globalThis.", src, path)
            self.assertRegex(src, r"(?m)^(export|import) ", path)

    def test_every_relative_import_resolves(self):
        for path in modules():
            for spec in re.findall(r"(?m)^(?:import|export)\b[^;\n]*?from '(\.[^']+)'|^import '(\.[^']+)'", read(path, encoding="utf-8")):
                target = spec[0] or spec[1]
                self.assertTrue(os.path.isfile(os.path.normpath(os.path.join(os.path.dirname(path), target))), "%s imports %s" % (path, target))


if __name__ == "__main__":
    unittest.main()
