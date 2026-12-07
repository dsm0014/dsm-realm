import json, os, threading, time, unittest, urllib.error, urllib.request
from realm import executor, server
from tests.helpers import Env


class SubmitTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.r = server.Realm(self.e.scfg, token="s3cret")

    def tearDown(self):
        self.e.close()

    def test_verbs_match_executor(self):
        self.assertEqual({k: tuple(map(bool, v)) for k, v in server.VERBS.items()}, executor.VERBS)

    def test_disabled_without_token(self):
        self.assertEqual(server.Realm(self.e.scfg, token="").submit({"verb": "stop"}, "")[0], 403)

    def test_bad_token(self):
        self.assertEqual(self.r.submit({"verb": "stop"}, "nope")[0], 403)
        self.assertEqual(os.listdir(self.e.spool + "/commands") if os.path.isdir(self.e.spool + "/commands") else [], [])

    def test_writes_spool_file_only(self):
        st, body = self.r.submit({"verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example"}, "s3cret")
        self.assertEqual(st, 202)
        c = json.load(open("%s/commands/%s.json" % (self.e.spool, body["id"])))
        self.assertEqual((c["verb"], c["task"]), ("plan", "swarm-example"))
        self.assertTrue(abs(c["ts"] - time.time()) < 5)

    def test_shape_errors(self):
        for body in ({"verb": "x"}, {"verb": "plan"}, {"verb": "run", "repo": "a/b", "task": "t"},
                     {"verb": "plan", "repo": "a/b", "task": "t;rm -rf /"}, [], "s"):
            self.assertEqual(self.r.submit(body, "s3cret")[0], 400, body)

    def test_rate_limit(self):
        codes = [self.r.submit({"verb": "stop"}, "s3cret", now=1000.0)[0] for _ in range(server.RATE_PER_MIN + 3)]
        self.assertEqual(codes.count(202), server.RATE_PER_MIN)
        self.assertEqual(codes[-1], 429)


class HardeningTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.r = server.Realm(self.e.scfg, token="s3cret")
        self.lines = []
        self.r.log = self.lines.append

    def tearDown(self):
        self.e.close()

    def test_five_wrong_tokens_lock_commands_even_for_the_right_token(self):
        for i in range(server.BAD_TOKENS_PER_MIN):
            self.assertEqual(self.r.submit({"verb": "stop"}, "wrong%d" % i, now=1000.0 + i)[0], 403)
        st, body = self.r.submit({"verb": "stop"}, "s3cret", now=1010.0)
        self.assertEqual(st, 429)
        self.assertIn("locked", body["error"])
        self.assertEqual(self.r.submit({"verb": "stop"}, "s3cret", now=1000.0 + 4 + 59)[0], 429)   # still locked at 59 s
        self.assertEqual(self.r.submit({"verb": "stop"}, "s3cret", now=1000.0 + 4 + 61)[0], 202)   # lock over after a minute

    def test_wrong_tokens_spread_over_more_than_a_minute_do_not_lock(self):
        for i in range(server.BAD_TOKENS_PER_MIN + 3):
            self.assertEqual(self.r.submit({"verb": "stop"}, "wrong", now=1000.0 + i * 20)[0], 403)
        self.assertEqual(self.r.submit({"verb": "stop"}, "s3cret", now=1000.0 + 8 * 20)[0], 202)

    def test_command_log_line_has_verb_repo_task_outcome_and_never_the_token_or_body(self):
        self.r.submit({"verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example"}, "s3cret", now=1000.0)
        self.r.submit({"verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example"}, "guess-token-xyz", now=1001.0)
        self.r.submit({"verb": "plan; rm -rf /", "repo": "x" * 500, "task": "t", "extra": "BODY-SECRET"}, "s3cret", now=1002.0)
        self.assertEqual(len(self.lines), 3)
        self.assertIn("verb=plan repo=dsm0014/dsm-shai task=swarm-example status=202 outcome=accepted", self.lines[0])
        self.assertIn("status=403 outcome=refused: bad token", self.lines[1])
        self.assertIn("verb=? repo=? task=t status=400", self.lines[2])           # unsafe text is shown as '?'
        text = "\n".join(self.lines)
        for secret in ("s3cret", "guess-token-xyz", "BODY-SECRET", "rm -rf"):
            self.assertNotIn(secret, text)


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Env()
        web = cls.e.root + "/web"
        os.makedirs(web)
        open(web + "/index.html", "w").write("<html>hi</html>")
        open(cls.e.root + "/secret.txt", "w").write("nope")
        cls.realm = server.Realm(cls.e.scfg, token="tok", web=web)
        cls.realm.interval = 0.05
        cls.httpd = server.serve("127.0.0.1", 0, cls.realm)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.e.close()

    def req(self, path, data=None, headers=None):
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=data, headers=headers or {})
        try:
            with urllib.request.urlopen(r, timeout=5) as resp:
                return resp.status, resp.read(), resp.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_static_and_traversal(self):
        self.assertEqual(self.req("/")[0], 200)
        self.assertEqual(self.req("/../secret.txt")[0], 404)
        self.assertEqual(self.req("/%2e%2e/secret.txt")[0], 404)

    def test_static_responses_carry_the_security_headers_and_api_responses_are_not_cached(self):
        st, _, h = self.req("/")
        self.assertEqual(st, 200)
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertEqual(h["Referrer-Policy"], "no-referrer")
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])
        self.assertIn("default-src 'self'", h["Content-Security-Policy"])
        self.assertIn("camera=()", h["Permissions-Policy"])
        for path in ("/api/world", "/api/session", "/api/health"):
            self.assertEqual(self.req(path)[2]["Cache-Control"], "no-store", path)
        self.assertEqual(self.req("/nope.txt")[2]["Cache-Control"], "no-store")

    def test_event_streams_beyond_the_cap_get_503(self):
        old, server.SSE_MAX = server.SSE_MAX, 2
        held = []
        try:
            for _ in range(2):
                r = urllib.request.urlopen("http://127.0.0.1:%d/api/events" % self.port, timeout=5)
                r.readline()
                held.append(r)
            st, body, _ = self.req("/api/events")
            self.assertEqual(st, 503)
            self.assertIn("polls", json.loads(body)["error"])
            held.pop().close()                                   # a freed slot is usable again
            deadline = time.time() + 5
            while time.time() < deadline and self.realm.sse >= 2:
                time.sleep(0.05)
            r = urllib.request.urlopen("http://127.0.0.1:%d/api/events" % self.port, timeout=5)
            r.readline()
            held.append(r)
        finally:
            server.SSE_MAX = old
            for r in held:
                r.close()

    def test_world_and_session(self):
        st, body, _ = self.req("/api/world")
        self.assertEqual(st, 200)
        self.assertIn("repos", json.loads(body))
        self.assertEqual(json.loads(self.req("/api/session")[1]), {"commands_enabled": True})

    def test_post_requires_token_and_same_origin(self):
        body = json.dumps({"verb": "stop"}).encode()
        self.assertEqual(self.req("/api/command", body)[0], 403)
        self.assertEqual(self.req("/api/command", body, {"X-Realm-Token": "tok"})[0], 202)
        self.assertEqual(self.req("/api/command", body, {"X-Realm-Token": "tok", "Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.req("/api/command", b"x" * 5000, {"X-Realm-Token": "tok"})[0], 413)

    def test_sse_first_event_is_world(self):
        r = urllib.request.urlopen("http://127.0.0.1:%d/api/events" % self.port, timeout=5)
        lines = [r.readline().decode() for _ in range(2)]
        r.close()
        self.assertEqual(lines[0].strip(), "event: world")
        self.assertIn("repos", json.loads(lines[1][len("data: "):]))


if __name__ == "__main__":
    unittest.main()
