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
