"""tools/screenshots.py with a fake Chrome (no browser, no network): it renders each scenario with the right URL, a fresh
profile that is removed afterwards, and reports failures."""
import os, stat, subprocess, sys, tempfile, unittest
from tests.helpers import write, read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "screenshots.py")

FAKE = """#!/bin/sh
for a in "$@"; do
  case "$a" in
    --screenshot=*) out="${a#--screenshot=}";;
    --user-data-dir=*) prof="${a#--user-data-dir=}";;
    http*) url="$a";;
  esac
done
[ -d "$prof" ] || exit 3
echo "$url" >> "$FAKE_LOG"
echo "$prof" >> "$FAKE_LOG"
[ -n "$FAKE_FAIL" ] && exit 0
printf 'PNG' > "$out"
"""


class ScreenshotTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="shots-test-")
        self.chrome = os.path.join(self.t, "chrome")
        write(self.chrome, FAKE)
        os.chmod(self.chrome, os.stat(self.chrome).st_mode | stat.S_IEXEC)
        self.log = os.path.join(self.t, "log")

    def run_tool(self, *args, fail=False):
        env = dict(os.environ, FAKE_LOG=self.log, SCREENSHOT_RETRY_PAUSE="0")
        if fail:
            env["FAKE_FAIL"] = "1"
        return subprocess.run([sys.executable, "-I", TOOL, "--chrome", self.chrome, "--out", os.path.join(self.t, "out")] + list(args),
                              capture_output=True, text=True, env=env, timeout=60)

    def test_renders_each_scenario_with_a_fresh_profile_that_is_deleted(self):
        p = self.run_tool("--scenarios", "idle,many")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        for n in ("idle", "many"):
            self.assertTrue(os.path.exists(os.path.join(self.t, "out", "scenario-%s.png" % n)))
        lines = read(self.log).split()
        urls, profiles = lines[0::2], lines[1::2]
        self.assertTrue(urls[0].endswith("/?demo=1&scenario=idle") and urls[1].endswith("/?demo=1&scenario=many"))
        self.assertEqual(len(set(profiles)), 2)
        for pr in profiles:
            self.assertFalse(os.path.exists(pr), "profile left behind: " + pr)

    def test_missing_output_is_a_failure(self):
        p = self.run_tool("--scenarios", "idle", fail=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("no screenshot written", p.stdout)

    def test_bad_size_is_reported(self):
        self.assertEqual(self.run_tool("--size", "big").returncode, 1)

    @unittest.skipIf(os.path.exists("/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"), "a Windows Chrome exists here, so the tool would find it")
    def test_no_chrome_is_reported(self):
        env = dict(os.environ, PATH="/nonexistent", CHROME="")
        p = subprocess.run([sys.executable, "-I", TOOL, "--out", os.path.join(self.t, "o2")], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 1)
        self.assertIn("no Chrome found", p.stdout)


if __name__ == "__main__":
    unittest.main()
