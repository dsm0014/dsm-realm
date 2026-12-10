"""Spec 05: every sprite id named in the visual vocabulary table exists in art/manifest.json. A name with `*` (farmer_*) must match at least one id.
The test reads the table in the spec, so a rename in the manifest or a typo in the table fails here."""
import fnmatch, json, os, re, unittest

from tests.helpers import read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def table_ids():
    text = read(os.path.join(ROOT, "specs", "05-visual-vocabulary.md"), encoding="utf-8")
    ids = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and not set(cells[0]) <= set("-"):
            for m in re.findall(r"`([a-z0-9_*]+)`", cells[3]):
                ids.setdefault(m, cells[0])
    return ids


class VocabularyTests(unittest.TestCase):
    def test_the_table_is_found(self):
        ids = table_ids()
        self.assertGreater(len(ids), 40)
        self.assertIn("river_*", ids)

    def test_every_sprite_id_in_the_table_is_in_the_manifest(self):
        manifest = {a["id"] for a in json.loads(read(os.path.join(ROOT, "art", "manifest.json"), encoding="utf-8"))["assets"]}
        for sid, row in sorted(table_ids().items()):
            hits = fnmatch.filter(sorted(manifest), sid)
            self.assertTrue(hits, "row %r names sprite %r, which art/manifest.json does not have" % (row, sid))


if __name__ == "__main__":
    unittest.main()
