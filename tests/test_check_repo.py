import os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "check_repo.py")


def run(*args):
    p = subprocess.run([sys.executable, "-I", TOOL] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout


class CheckRepoTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="check-repo-")
        for d in ("realm", "tests", "web"):
            os.makedirs(os.path.join(self.t, d))

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def put(self, rel, text):
        with open(os.path.join(self.t, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def test_page_weight_and_asset_budgets(self):
        self.put("web/big.js", "//" + "x" * 151000)
        os.makedirs(os.path.join(self.t, "web", "assets"))
        self.put("web/assets/blob.bin", "y" * 1001000)
        code, out = run("--root", self.t)
        self.assertEqual(code, 1)
        self.assertIn("page weight", out)
        self.assertIn("web/assets/", out)

    def test_this_repository_passes(self):
        rc, out = run()
        self.assertEqual((rc, out.strip()), (0, "OK repo checks"))

    def test_clean_tree_passes(self):
        self.put("realm/a.py", "import json, os\nfrom realm import b\n")
        self.assertEqual(run("--root", self.t)[0], 0)

    def test_a_module_from_our_own_tools_folder_is_not_third_party(self):
        os.makedirs(os.path.join(self.t, "tools"))
        self.put("tools/mytool.py", "X = 1\n")
        self.put("tests/test_a.py", "import mytool\n")
        self.assertEqual(run("--root", self.t)[0], 0)
        self.put("tests/test_b.py", "import nottool\n")
        self.assertEqual(run("--root", self.t)[0], 1)

    def test_third_party_import_is_reported(self):
        self.put("realm/a.py", "import requests\n")
        rc, out = run("--root", self.t)
        self.assertEqual(rc, 1)
        self.assertIn("realm/a.py: third-party import 'requests'", out)

    def test_oversize_file_is_reported(self):
        self.put("web/big.js", "x" * 24001)
        rc, out = run("--root", self.t)
        self.assertEqual(rc, 1)
        self.assertIn("web/big.js: 24001 characters", out)

    def test_app_js_is_held_to_the_same_limit(self):
        self.put("web/app.js", "x" * 24000)
        self.assertEqual(run("--root", self.t)[0], 0)
        self.put("web/app.js", "x" * 24001)
        self.assertEqual(run("--root", self.t)[0], 1)

    def test_unreadable_file_is_a_problem_not_a_crash(self):
        self.put("realm/bad.py", "def (:\n")
        rc, out = run("--root", self.t)
        self.assertEqual(rc, 1)
        self.assertIn("realm/bad.py: unreadable", out)

    def test_executor_copy_must_match(self):
        os.makedirs(os.path.join(self.t, "integration/dsm-shai/deploy/hermes/jobs/realm"))
        self.put("realm/executor.py", "A = 1\n")
        self.put("integration/dsm-shai/deploy/hermes/jobs/realm/executor.py", "A = 2\n")
        rc, out = run("--root", self.t)
        self.assertEqual(rc, 1)
        self.assertIn("differs from realm/executor.py", out)


if __name__ == "__main__":
    unittest.main()
