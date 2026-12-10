"""Spec 07: sprite sizes live in one table (web/js/metrics.js). No draw call carries a bare numeric size, every table entry is used, and
every size a draw function asks for is in the table."""
import glob, os, re, unittest

from tests.helpers import read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")


def sources():
    return {os.path.basename(f): read(f, encoding="utf-8") for f in glob.glob(os.path.join(WEB, "js", "**", "*.js"), recursive=True)}


class MetricsTests(unittest.TestCase):
    def table(self):
        src = sources()["metrics.js"]
        body = re.search(r"var H = \{(.*?)\n  \};", src, re.S).group(1)
        return set(re.findall(r"\b([a-zA-Z]\w*):", body))

    def test_no_drawH_call_ends_in_a_bare_number(self):
        for name, text in sources().items():
            for m in re.finditer(r"atlas\.drawH\(([^;\n]*)\)", text):
                last = m.group(1).split(",")[-1].strip().rstrip(")")
                self.assertFalse(re.fullmatch(r"-?\d+(\.\d+)?", last), "%s: a bare sprite height in atlas.drawH(%s)" % (name, m.group(1)))

    def test_every_height_in_the_table_is_used_and_every_name_used_is_in_the_table(self):
        src = sources()
        used = set()
        for name, text in src.items():
            if name != "metrics.js":
                used |= set(re.findall(r"\bM\.(\w+)", text)) | set(re.findall(r"Metrics\.H\.(\w+)", text))
        table = self.table()
        self.assertEqual(used - table, set(), "sizes asked for but not in web/js/metrics.js")
        self.assertEqual(table - used - {"board"}, set(), "sizes in the table that nothing uses")        # board is documented as 'the box's own height'

    def test_the_boxes_in_the_table_are_used_too(self):
        text = "".join(v for k, v in sources().items() if k != "metrics.js")
        for box in ("scroll", "seal", "houseSprite"):
            self.assertRegex(text, r"Metrics\.BOX\.%s\b" % box)


if __name__ == "__main__":
    unittest.main()
