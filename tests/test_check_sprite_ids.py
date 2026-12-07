import json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "check_sprite_ids.py")


def run(*args):
    p = subprocess.run([sys.executable, "-I", TOOL] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout


class SpriteIdTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="sprite-ids-")
        self.manifest = os.path.join(self.t, "manifest.json")
        json.dump({"assets": [{"id": "cook_stir"}, {"id": "field_bare"}, {"id": "fog"}]}, open(self.manifest, "w"))
        self.js = os.path.join(self.t, "art.js")

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def check(self, source, *extra):
        open(self.js, "w").write(source)
        return run("--art", self.js, "--manifest", self.manifest, *extra)

    def test_this_repository_passes(self):
        self.assertEqual(run(), (0, "OK sprite ids\n"))

    def test_known_ids_pass_and_other_strings_are_ignored(self):
        rc, out = self.check("draw('cook_stir', 1); draw('fog'); var s = 'Some Text'; var k = 'btn-pause'; var u = 'UPPER_CASE';")
        self.assertEqual((rc, out), (0, "OK sprite ids\n"))

    def test_unknown_id_is_reported_with_file_line_and_name(self):
        rc, out = self.check("var a = 1;\n\ndraw('no_such_sprite', 2);\n")
        self.assertEqual(rc, 1)
        self.assertIn("art.js:3: 'no_such_sprite' is not a sprite id in the manifest", out)

    def test_apostrophes_in_comments_do_not_hide_or_invent_literals(self):
        rc, out = self.check("// it's a comment with an apostrophe\n/* don't 'fake_id' here */\ndraw(\"bad_one\");\n")
        self.assertEqual(rc, 1)
        self.assertIn("art.js:3: 'bad_one'", out)
        self.assertNotIn("fake_id", out)

    def test_an_unterminated_quote_never_swallows_the_rest_of_the_file(self):
        rc, out = self.check("var x = 'oops;\ndraw('late_one');\n")
        self.assertEqual(rc, 1)
        self.assertIn("'late_one'", out)

    def test_escaped_quotes_and_template_literals(self):
        rc, out = self.check("var a = 'it\\'s'; var b = `tmpl_id`; var c = \"cook_stir\";")
        self.assertEqual(rc, 1)
        self.assertIn("'tmpl_id'", out)

    def test_a_folder_of_files_is_scanned(self):
        sub = os.path.join(self.t, "art")
        os.makedirs(sub)
        open(os.path.join(sub, "a.js"), "w").write("draw('cook_stir');")
        open(os.path.join(sub, "b.js"), "w").write("draw('missing_id');")
        rc, out = run("--art", sub, "--manifest", self.manifest)
        self.assertEqual(rc, 1)
        self.assertIn("b.js:1: 'missing_id'", out)

    def test_unreadable_inputs_are_problems_not_crashes(self):
        self.assertEqual(run("--art", os.path.join(self.t, "nope.js"), "--manifest", self.manifest)[0], 1)
        open(self.manifest, "w").write("{not json")
        rc, out = self.check("draw('cook_stir');")
        self.assertEqual(rc, 1)
        self.assertIn("unreadable manifest", out)
        open(self.js, "wb").write(b"\xff\xfe bad bytes")
        json.dump({"assets": []}, open(self.manifest, "w"))
        rc, out = run("--art", self.js, "--manifest", self.manifest)
        self.assertEqual(rc, 1)
        self.assertIn("unreadable", out)


if __name__ == "__main__":
    unittest.main()
