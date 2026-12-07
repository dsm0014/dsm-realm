"""tools/image_smoke.py with a fake docker (spec 17): the container is always stopped, a failing build or start is reported, and
the checks pass against a real realm server and fail against a broken one. No Docker needed."""
import os, stat, subprocess, sys, tempfile, threading, unittest, http.server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "image_smoke.py")
sys.path.insert(0, ROOT)
from realm import server
from tests.helpers import Env, write, read

FAKE = """#!/bin/sh
echo "$@" >> "$FAKE_LOG"
case "$1" in
  build) [ -n "$FAKE_BUILD_FAIL" ] && { echo "build exploded" >&2; exit 1; } ;;
  run) [ -n "$FAKE_RUN_FAIL" ] && { echo "port in use" >&2; exit 1; }; echo abc123 ;;
esac
exit 0
"""


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="smoke-")
        self.docker = os.path.join(self.t, "docker")
        write(self.docker, FAKE)
        os.chmod(self.docker, os.stat(self.docker).st_mode | stat.S_IEXEC)
        self.log = os.path.join(self.t, "log")
        self.servers = []

    def tearDown(self):
        for s in self.servers:
            s.shutdown()
            s.server_close()

    def realm(self):
        e = Env()
        self.addCleanup(e.close)
        httpd = server.serve("127.0.0.1", 0, server.Realm(e.scfg, token="t", web=os.path.join(ROOT, "web")))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.servers.append(httpd)
        return httpd.server_address[1]

    def run_tool(self, port, *extra, **env):
        e = dict(os.environ, DOCKER=self.docker, FAKE_LOG=self.log, **env)
        p = subprocess.run([sys.executable, "-I", TOOL, "--port", str(port), "--wait", "1"] + list(extra), capture_output=True, text=True, env=e, timeout=60)
        return p.returncode, p.stdout, read(self.log) if os.path.exists(self.log) else ""

    def test_passes_against_a_real_server_builds_publishes_locally_and_always_stops(self):
        rc, out, log = self.run_tool(self.realm())
        self.assertEqual(rc, 0, out)
        self.assertIn("image smoke: OK", out)
        for line in ("GET /api/health: ok", "GET /: ok", "security headers: ok", "GET /api/session: ok"):
            self.assertIn(line, out)
        self.assertIn("build -t realm:dev", log)
        self.assertIn("-p 127.0.0.1:", log)                         # published on the loopback only
        self.assertTrue(log.strip().splitlines()[-1].startswith("stop realm-smoke-"))

    def test_hardened_starts_the_container_like_the_cluster_manifest(self):
        rc, out, log = self.run_tool(self.realm(), "--no-build", "--hardened")
        self.assertEqual(rc, 0, out)
        run_line = [l for l in log.splitlines() if l.startswith("run ")][0]
        for flag in ("--user 10000:10000", "--read-only", "--tmpfs /tmp:size=16m", "--cap-drop ALL", "--security-opt no-new-privileges"):
            self.assertIn(flag, run_line)
        rc, out, log = self.run_tool(self.realm(), "--no-build")
        self.assertNotIn("--read-only", [l for l in log.splitlines() if l.startswith("run ")][-1])       # the second run is not hardened

    def test_no_build_skips_the_build(self):
        rc, out, log = self.run_tool(self.realm(), "--no-build")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("build", log.split("\n")[0])

    def test_a_failing_build_or_start_is_reported(self):
        rc, out, log = self.run_tool(1, FAKE_BUILD_FAIL="1")
        self.assertEqual(rc, 1)
        self.assertIn("build realm:dev: FAILED", out)
        self.assertIn("build exploded", out)
        self.assertNotIn("stop", log)                               # nothing was started, so nothing is stopped
        rc, out, log = self.run_tool(1, "--no-build", FAKE_RUN_FAIL="1")
        self.assertEqual(rc, 1)
        self.assertIn("start: FAILED", out)
        self.assertNotIn("stop", log)                               # nothing was started, so nothing is stopped

    def test_a_server_that_does_not_answer_fails_and_the_container_is_still_stopped(self):
        rc, out, log = self.run_tool(1, "--no-build")                  # nothing listens on port 1
        self.assertEqual(rc, 1)
        self.assertIn("FAILED: GET /api/health did not answer", out)
        self.assertIn("image smoke: FAILED", out)
        self.assertTrue(log.strip().splitlines()[-1].startswith("stop "))

    def test_a_server_without_the_security_headers_fails_that_check(self):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                body = b'{"ok": true}' if self.path.startswith("/api/health") else (b'{"commands_enabled": false}' if self.path.startswith("/api/session") else b"<html>dsm-realm</html>")
                self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.servers.append(httpd)
        rc, out, _ = self.run_tool(httpd.server_address[1], "--no-build")
        self.assertEqual(rc, 1)
        self.assertIn("FAILED: GET / is missing X-Frame-Options", out)
        self.assertIn("GET /: ok", out)


if __name__ == "__main__":
    unittest.main()
