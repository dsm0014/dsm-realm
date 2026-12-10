import json, os, threading, time, unittest, urllib.error, urllib.request
from realm import executor, server
from tests.helpers import Env, write, read


class SubmitTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.r = server.Realm(self.e.scfg, token="s3cret")

    def tearDown(self):
        self.e.close()

    def test_ten_clients_cause_one_snapshot_build_a_second(self):
        builds = []
        real = server.state.build_world
        server.state.build_world = lambda cfg, now: (builds.append(now), real(cfg, now))[1]
        try:
            ts = [threading.Thread(target=self.r.world) for _ in range(10)]
            [t.start() for t in ts]
            [t.join() for t in ts]
            self.assertEqual(len(builds), 1)
            self.r.world()
            self.assertEqual(len(builds), 1)                               # still inside the one-second window
            self.r.cache = (self.r.cache[0] - 2, self.r.cache[1])           # the window has passed
            self.r.world()
            self.assertEqual(len(builds), 2)
        finally:
            server.state.build_world = real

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
        c = json.loads(read("%s/commands/%s.json" % (self.e.spool, body["id"])))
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

    def test_command_log_record_has_verb_repo_task_outcome_and_never_the_token_or_body(self):
        self.r.submit({"verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example"}, "s3cret", now=1000.0)
        self.r.submit({"verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example"}, "guess-token-xyz", now=1001.0)
        self.r.submit({"verb": "plan; rm -rf /", "repo": "x" * 500, "task": "t", "extra": "BODY-SECRET"}, "s3cret", now=1002.0)
        self.assertEqual(len(self.lines), 3)
        first = self.lines[0]
        self.assertEqual({k: first[k] for k in ("event", "verb", "repo", "task", "status", "outcome")},
                         {"event": "command", "verb": "plan", "repo": "dsm0014/dsm-shai", "task": "swarm-example", "status": 202, "outcome": "accepted"})
        self.assertIn("duration_ms", first)
        self.assertEqual(first["ts"], "1970-01-01T00:16:40Z")
        self.assertEqual((self.lines[1]["status"], self.lines[1]["outcome"]), (403, "refused: bad token"))
        self.assertEqual((self.lines[2]["verb"], self.lines[2]["repo"], self.lines[2]["task"], self.lines[2]["status"]), ("?", "?", "t", 400))
        text = json.dumps(self.lines)
        for secret in ("s3cret", "guess-token-xyz", "BODY-SECRET", "rm -rf"):
            self.assertNotIn(secret, text)

    def test_metrics_text_has_the_series_and_no_repository_names_or_token(self):
        self.r.submit({"verb": "stop"}, "s3cret", now=1000.0)
        self.r.submit({"verb": "stop"}, "nope", now=1001.0)
        self.r.submit({"verb": "evil-verb", "repo": "dsm0014/dsm-shai"}, "s3cret", now=1002.0)
        text = self.r.metrics()
        for series in ("realm_up 1", "realm_world_build_seconds ", "realm_sse_clients 0", "realm_executor_alive 0", "realm_source_errors "):
            self.assertIn(series, text)
        self.assertIn('realm_commands_total{verb="stop",outcome="accepted"} 1', text)
        self.assertIn('realm_commands_total{verb="stop",outcome="refused"} 1', text)
        self.assertIn('realm_commands_total{verb="other",outcome="refused"} 1', text)     # unknown verbs never become a label
        for forbidden in ("dsm0014", "s3cret", "evil-verb"):
            self.assertNotIn(forbidden, text)

    def test_deep_health_reports_each_check_and_catalog_freshness(self):
        d = self.r.deep_health(now=time.time())
        self.assertTrue(d["ok"])
        self.assertEqual((d["checks"]["spool"], d["checks"]["state"]), ("ok", "ok"))
        self.assertEqual(d["checks"]["catalog"], "missing")
        self.e.publish_catalog()
        self.assertEqual(self.r.deep_health(now=time.time())["checks"]["catalog"], "ok")
        self.assertTrue(self.r.deep_health(now=time.time() + 120)["checks"]["catalog"].startswith("stale"))
        self.assertEqual(os.listdir(self.e.spool).count(".probe-%d" % os.getpid()), 0)          # the probe file is removed


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Env()
        web = cls.e.root + "/web"
        os.makedirs(web)
        write(web + "/index.html", "<html>hi</html>")
        write(cls.e.root + "/secret.txt", "nope")
        cls.realm = server.Realm(cls.e.scfg, token="tok", web=web)
        cls.realm.interval = 0.05
        cls.httpd = server.serve("127.0.0.1", 0, cls.realm)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.e.close()

    def req(self, path, data=None, headers=None):
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=data, headers=headers or {})
        try:
            with urllib.request.urlopen(r, timeout=5) as resp:
                return resp.status, resp.read(), resp.headers
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.read(), e.headers
            finally:
                e.close()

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

    def test_metrics_and_deep_health_routes(self):
        st, body, h = self.req("/api/metrics")
        self.assertEqual(st, 200)
        self.assertTrue(h["Content-Type"].startswith("text/plain"))
        self.assertIn("realm_up 1", body.decode())
        st, body, _ = self.req("/api/health?deep=1")
        self.assertEqual(st, 200)
        self.assertIn("checks", json.loads(body))
        self.assertEqual(json.loads(self.req("/api/health")[1]), {"ok": True})              # the plain route is unchanged

    def test_rejected_posts_are_logged_as_error_records_without_the_body(self):
        seen = []
        old, self.realm.log = self.realm.log, seen.append
        try:
            self.req("/api/command", b"x" * 5000, {"X-Realm-Token": "tok"})
            self.req("/api/command", b"{not json BODY-SECRET", {"X-Realm-Token": "tok"})
            self.req("/api/command", b"{}", {"X-Realm-Token": "tok", "Origin": "http://evil.example"})
        finally:
            self.realm.log = old
        self.assertEqual([(r["event"], r["status"]) for r in seen], [("error", 413), ("error", 400), ("error", 403)])
        self.assertNotIn("BODY-SECRET", json.dumps(seen))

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


class RealWebTests(unittest.TestCase):
    """The real web/ directory served by realm (not from file:// and not by a stub)."""
    @classmethod
    def setUpClass(cls):
        cls.e = Env()
        cls.realm = server.Realm(cls.e.scfg, token="tok")
        cls.httpd = server.serve("127.0.0.1", 0, cls.realm)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.e.close()

    def req(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path), timeout=5) as resp:
            return resp.status, resp.read(), resp.headers

    def test_every_asset_the_page_loads_is_served_by_realm_with_the_right_type(self):
        import re
        _, body, h = self.req("/")
        page = body.decode("utf-8")
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)[^>]*>\s*\S", "no inline script (the CSP forbids it)")
        refs = re.findall(r'<script[^>]*\bsrc="([^"]+)"', page) + re.findall(r'<link[^>]*\bhref="([^"]+\.css)"', page)
        self.assertEqual([r for r in refs if r.endswith(".js")], ["js/main.js"])        # one module entry point; the rest is found through its imports
        seen, todo = set(), list(refs)
        while todo:                                                                   # follow every import from the entry point, as the browser does
            ref = todo.pop().lstrip("/")
            if ref in seen:
                continue
            seen.add(ref)
            if ref.endswith(".js"):
                src = self.req("/" + ref)[1].decode("utf-8")
                base = ref.rsplit("/", 1)[0]
                for spec in re.findall(r"(?m)^(?:import|export)\b[^;\n]*?from '(\.[^']+)'|^import '(\.[^']+)'", src):
                    todo.append(os.path.normpath(os.path.join(base, spec[0] or spec[1])))
        self.assertGreater(len(seen), 25)
        for ref in sorted(seen):
            st, data, hh = self.req("/" + ref.lstrip("/"))
            self.assertEqual(st, 200, ref)
            want = "text/css" if ref.endswith(".css") else "javascript"
            self.assertIn(want, hh["Content-Type"], ref)
            self.assertEqual(hh["X-Content-Type-Options"], "nosniff", ref)
            self.assertIn("default-src 'self'", hh["Content-Security-Policy"], ref)



class ListenPortTests(unittest.TestCase):
    def port(self, **env):
        logged = []
        return server.listen_port(env, log=lambda m, flush=False: logged.append(m)), logged

    def test_default(self):
        self.assertEqual(self.port(), (8080, []))

    def test_listen_port_wins_over_legacy_port(self):
        self.assertEqual(self.port(REALM_LISTEN_PORT="9000", REALM_PORT="9100")[0], 9000)

    def test_legacy_port_still_works_when_numeric(self):
        self.assertEqual(self.port(REALM_PORT="9100"), (9100, []))

    def test_kubernetes_service_link_value_is_ignored_and_logged(self):
        port, logged = self.port(REALM_PORT="tcp://10.43.1.2:8080")
        self.assertEqual(port, 8080)
        self.assertEqual(len(logged), 1)
        self.assertIn("REALM_PORT", logged[0])

    def test_service_link_does_not_shadow_a_good_listen_port(self):
        self.assertEqual(self.port(REALM_LISTEN_PORT="9000", REALM_PORT="tcp://10.43.1.2:8080"), (9000, []))

    def test_bad_values_fall_back(self):
        for bad in ("abc", "0", "70000", "-1", "80.5", "\u0668\u0660"):
            self.assertEqual(self.port(REALM_LISTEN_PORT=bad)[0], 8080, bad)


if __name__ == "__main__":
    unittest.main()
