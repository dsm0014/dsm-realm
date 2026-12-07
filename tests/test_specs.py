"""The specs are checked by tools/check_specs.py on every `make test`, so a pull request cannot leave the index, a Status line or a
cross-reference inconsistent. The negative cases run the script on small broken copies."""
import os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "tools", "check_specs.py")

SPEC = "# Spec 01 — Thing\n\n**Status:** %s\n\n## Purpose\n\nx\n\n## Behavior\n\nx\n\n## Acceptance Criteria\n\n%s\n"
INDEX = "# Specs Index\n\n| # | Spec | Status |\n|---|------|--------|\n| 01 | [Thing](./01-thing.md) | %s |\n"


def run(env_dir):
    p = subprocess.run([sys.executable, "-I", SCRIPT], capture_output=True, text=True, env={"REALM_SPECS_DIR": env_dir, "PATH": os.environ.get("PATH", "")})
    return p.returncode, p.stdout


class CheckSpecs(unittest.TestCase):
    def world(self, status="IN PROGRESS", index_status=None, criteria="- [x] one\n- [ ] two", extra=""):
        d = tempfile.mkdtemp(prefix="specs-")
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "01-thing.md"), "w") as f:
            f.write(SPEC % (status, criteria) + extra)
        with open(os.path.join(d, "00-index.md"), "w") as f:
            f.write(INDEX % (index_status or status))
        return d

    def test_the_real_specs_are_consistent(self):
        rc, out = run(os.path.join(ROOT, "specs"))
        self.assertEqual((rc, out.strip()), (0, "OK specs"), out)

    def test_a_clean_fixture_passes(self):
        self.assertEqual(run(self.world())[0], 0)

    def test_status_and_index_must_agree(self):
        rc, out = run(self.world(status="TODO", index_status="DONE"))
        self.assertEqual(rc, 1)
        self.assertIn("index says DONE", out)

    def test_done_with_an_unchecked_box_fails(self):
        rc, out = run(self.world(status="DONE"))
        self.assertEqual(rc, 1)
        self.assertIn("DONE but 1 criteria are unchecked", out)

    def test_reference_to_a_missing_spec_fails_but_dsm_shai_references_are_ignored(self):
        rc, out = run(self.world(extra="\nSee spec 07.\n"))
        self.assertEqual(rc, 1)
        self.assertIn("refers to spec 07", out)
        self.assertEqual(run(self.world(extra="\nSee dsm-shai spec 17.\n"))[0], 0)

    def test_missing_index_row_and_missing_section_fail(self):
        d = self.world()
        with open(os.path.join(d, "00-index.md"), "w") as f:
            f.write("# Specs Index\n\n| # | Spec | Status |\n|---|------|--------|\n")
        self.assertIn("no row in specs/00-index.md", run(d)[1])
        d = self.world()
        p = os.path.join(d, "01-thing.md")
        with open(p) as f:
            t = f.read().replace("## Behavior", "## Notes")
        with open(p, "w") as f:
            f.write(t)
        self.assertIn("missing section '## Behavior'", run(d)[1])


if __name__ == "__main__":
    unittest.main()
