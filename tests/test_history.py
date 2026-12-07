"""Spec 11, server side: GET /api/runs and GET /api/runs/<id> are read-only, bounded, and never read outside the run directory."""
import json, os, tempfile, threading, time, unittest, urllib.error, urllib.request

from realm import history, server
from tests.helpers import Env, write

REPO = "dsm0014/dsm-shai"
STEPS = [{"id": "s1", "title": "first", "tag": "normal", "deps": []}, {"id": "s2", "title": "second", "tag": "hard", "deps": ["s1"]},
         {"id": "s3", "title": "third", "tag": "normal", "deps": ["s1", "s2"]}]


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.e.publish_catalog()
        self.audit = os.path.join(self.e.state_dir, "audit.jsonl")
        write(self.audit, "")

    def tearDown(self):
        self.e.close()

    def entry(self, run_id, ts, status="ok", task="swarm-example", **kw):
        e = {"ts": ts, "task": task, "run_id": run_id, "status": status, "reason": "", "chat_calls": 1, "haiku_calls": 0, "seconds": 5}
        e.update(kw)
        with open(self.audit, "a") as f:
            f.write(json.dumps(e) + "\n")

    def run_dir(self, run_id, finished=None, mtime=1000):
        d = self.e.make_run(run_id, STEPS, done=[])
        for sid, t in (finished or {}).items():
            p = "%s/steps/%s.out" % (d, sid)
            write(p, "SECRET OUTPUT")
            os.utime(p, (t, t))
        os.utime(d + "/plan.json", (mtime, mtime))
        return d

    def test_lists_a_repos_runs_newest_first_with_has_detail(self):
        self.entry("r-old", 100)
        self.entry("r-new", 300, status="failed", reason="tests red", pr_url="https://example.com/pull/1")
        self.entry("r-mid", 200)
        self.entry("other-repo-run", 250, task="fishdex-digest")
        self.run_dir("r-new")
        st, body = history.list_runs(self.e.scfg, REPO)
        self.assertEqual(st, 200)
        self.assertEqual([r["run_id"] for r in body["runs"]], ["r-new", "r-mid", "r-old"])
        self.assertEqual([r["has_detail"] for r in body["runs"]], [True, False, False])
        self.assertEqual((body["runs"][0]["status"], body["runs"][0]["reason"]), ("failed", "tests red"))
        self.assertNotIn("other-repo-run", json.dumps(body))

    def test_at_most_fifty_runs_and_maintainer_events_are_not_runs(self):
        for i in range(70):
            self.entry("run-%03d" % i, 1000 + i)
        with open(self.audit, "a") as f:
            f.write(json.dumps({"ts": 5000, "event": "merge", "repo": REPO, "pr": 1}) + "\n")
        st, body = history.list_runs(self.e.scfg, REPO)
        self.assertEqual(len(body["runs"]), 50)
        self.assertEqual(body["runs"][0]["run_id"], "run-069")
        self.assertTrue(all(r["task"] != "maintainer" for r in body["runs"]))

    def test_a_bad_repo_name_is_a_400(self):
        for bad in ("", "nope", "a/b/c", "../x", "a b/c", None, "x" * 300 + "/y"):
            self.assertEqual(history.list_runs(self.e.scfg, bad)[0], 400, bad)

    def test_detail_returns_the_plan_and_step_finish_times_but_never_the_output(self):
        self.entry("r1", 2000)
        self.run_dir("r1", finished={"s1": 1100, "s2": 1300}, mtime=1000)
        st, body = history.run_detail(self.e.scfg, "r1")
        self.assertEqual(st, 200)
        self.assertTrue(body["has_detail"])
        self.assertEqual((body["start"], body["end"]), (1000, 2000))
        self.assertEqual([(s["id"], s["finished_ts"], s["worker"]) for s in body["steps"]], [("s1", 1100, "chat"), ("s2", 1300, "haiku"), ("s3", None, "chat")])
        self.assertEqual(body["steps"][2]["deps"], ["s1", "s2"])
        self.assertNotIn("SECRET OUTPUT", json.dumps(body))

    def test_a_pruned_run_returns_the_audit_entry_alone(self):
        self.entry("gone", 500, status="capped", reason="daily cap")
        st, body = history.run_detail(self.e.scfg, "gone")
        self.assertEqual(st, 200)
        self.assertEqual((body["has_detail"], body["steps"], body["audit"]["status"]), (False, [], "capped"))
        self.assertEqual(history.run_detail(self.e.scfg, "never-existed")[0], 404)

    def test_end_falls_back_to_the_last_finished_step_without_an_audit_entry(self):
        self.run_dir("live", finished={"s1": 1200}, mtime=1000)
        body = history.run_detail(self.e.scfg, "live")[1]
        self.assertEqual((body["start"], body["end"], body["audit"]), (1000, 1200, None))

    def repo_work_entry(self, run_id, ts, repo_dashed, **kw):
        """An audit entry as the swarm's repo-work writes it (seen in the real pod): no repo field, task repo-work-<owner>-<repo>, steps [] ."""
        e = {"ts": ts, "kind": "repo_work", "task": "repo-work-" + repo_dashed, "run_id": run_id, "status": "ok", "reason": "", "seconds": 36,
             "chat_calls": 0, "haiku_calls": 3, "dry_run": False, "pr_url": "", "files": ["a.md"], "steps": []}
        e.update(kw)
        with open(self.audit, "a") as f:
            f.write(json.dumps(e) + "\n")

    def outputs_only_run(self, run_id, finished):
        """A repo-work run directory as it is on disk: steps/<id>.out files and no plan.json."""
        d = "%s/runs/%s/steps" % (self.e.state_dir, run_id)
        os.makedirs(d, exist_ok=True)
        for sid, t in finished.items():
            write(d + "/%s.out" % sid, "OUTPUT")
            os.utime(d + "/%s.out" % sid, (t, t))

    def test_repo_work_runs_belong_to_their_repo_even_though_the_task_is_not_in_the_catalog(self):
        self.repo_work_entry("20261207T010000", 300, "dsm0014-dsm-shai")
        self.repo_work_entry("20261207T020000", 400, "dsm0014-dsm-realm")
        self.repo_work_entry("20261207T030000", 500, "someone-else-unlisted")                 # not an allowed repository
        st, body = history.list_runs(self.e.scfg, "dsm0014/dsm-realm")
        self.assertEqual([r["run_id"] for r in body["runs"]], ["20261207T020000"])
        self.assertEqual([r["run_id"] for r in history.list_runs(self.e.scfg, "dsm0014/dsm-shai")[1]["runs"]], ["20261207T010000"])
        self.assertEqual(history.list_runs(self.e.scfg, "someone/else-unlisted")[1]["runs"], [])

    def test_a_run_without_a_plan_has_detail_from_its_output_files_and_says_the_plan_is_not_kept(self):
        self.repo_work_entry("20261207T020000", 2000, "dsm0014-dsm-realm", seconds=36)
        self.outputs_only_run("20261207T020000", {"s2": 1990, "s1": 1985})
        self.assertTrue(history.list_runs(self.e.scfg, "dsm0014/dsm-realm")[1]["runs"][0]["has_detail"])
        st, body = history.run_detail(self.e.scfg, "20261207T020000")
        self.assertEqual((st, body["has_detail"], body["plan_known"]), (200, True, False))
        self.assertEqual((body["start"], body["end"]), (2000 - 36, 2000))                  # start = the audit time minus its seconds
        self.assertEqual([(s["id"], s["finished_ts"]) for s in body["steps"]], [("s1", 1985), ("s2", 1990)])    # oldest first
        s = body["steps"][0]
        self.assertEqual((s["worker"], s["tag"], s["deps"], s["title"]), (None, None, [], "s1"))               # nothing invented
        self.assertNotIn("OUTPUT", json.dumps(body))

    def test_a_run_directory_with_no_plan_and_no_outputs_has_no_detail(self):
        self.repo_work_entry("20261207T020000", 2000, "dsm0014-dsm-realm")
        os.makedirs(self.e.state_dir + "/runs/20261207T020000/steps", exist_ok=True)
        self.assertFalse(history.list_runs(self.e.scfg, "dsm0014/dsm-realm")[1]["runs"][0]["has_detail"])
        body = history.run_detail(self.e.scfg, "20261207T020000")[1]
        self.assertEqual((body["has_detail"], body["steps"]), (False, []))

    def test_traversal_and_malformed_ids_are_refused_and_read_nothing_outside_the_runs_directory(self):
        outside = tempfile.mkdtemp(prefix="outside-")
        write(outside + "/plan.json", json.dumps({"steps": STEPS}))
        os.makedirs(os.path.join(self.e.state_dir, "runs"), exist_ok=True)
        os.symlink(outside, os.path.join(self.e.state_dir, "runs", "linked"))
        for bad in ("..", ".", "../x", "a/b", "/etc/passwd", "x" * 101, "", "a b", "a\x00b", None, "..%2f", "%2e%2e"):
            self.assertEqual(history.run_detail(self.e.scfg, bad)[0], 400, repr(bad))
        st, body = history.run_detail(self.e.scfg, "linked")                       # a link that leaves the runs directory is not followed
        self.assertEqual(st, 404)
        self.assertNotIn("steps", body)


class HistoryHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = Env()
        cls.e.publish_catalog()
        write(cls.e.state_dir + "/audit.jsonl", json.dumps({"ts": 10, "task": "swarm-example", "run_id": "r1", "status": "ok"}) + "\n")
        cls.realm = server.Realm(cls.e.scfg, token="tok", web=cls.e.root)
        cls.httpd = server.serve("127.0.0.1", 0, cls.realm)
        cls.port = cls.httpd.server_address[1]
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.e.close()

    def get(self, path):
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path), timeout=5) as r:
                return r.status, json.loads(r.read()), r.headers
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read()), e.headers
            finally:
                e.close()

    def test_routes_need_no_token_are_not_cached_and_refuse_bad_input(self):
        st, body, h = self.get("/api/runs?repo=" + REPO)
        self.assertEqual((st, h["Cache-Control"]), (200, "no-store"))
        self.assertEqual([r["run_id"] for r in body["runs"]], ["r1"])
        self.assertEqual(self.get("/api/runs")[0], 400)
        self.assertEqual(self.get("/api/runs?repo=../../etc")[0], 400)
        self.assertEqual(self.get("/api/runs/r1")[0], 200)
        self.assertEqual(self.get("/api/runs/..%2f..%2fetc%2fpasswd")[0], 400)
        self.assertEqual(self.get("/api/runs/%2e%2e")[0], 400)
        self.assertEqual(self.get("/api/runs/missing")[0], 404)


if __name__ == "__main__":
    unittest.main()
