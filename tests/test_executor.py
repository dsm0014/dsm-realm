import json, os, tempfile, signal, time, unittest
from realm import executor
from tests.helpers import Env, FakeProc, cmd, write, read


class ValidateTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.cat = executor.load_catalog(self.e.ecfg)

    def tearDown(self):
        self.e.close()

    def v(self, c, **ov):
        cfg = dict(self.e.ecfg, **ov)
        return executor.validate(c, self.cat, cfg)

    def test_good_plan_and_run(self):
        self.assertTrue(self.v(cmd())[0])
        self.assertTrue(self.v(cmd(verb="run", confirm=True))[0])

    def test_refusals(self):
        bad = {
            "not a dict": ["x"],
            "unknown verb": cmd(verb="rm"),
            "shell in task": cmd(task="swarm-example;id"),
            "traversal in task": cmd(task="../../etc/passwd"),
            "space in repo": cmd(repo="dsm0014/dsm shai"),
            "stale": cmd(ts=int(time.time()) - 500),
            "future": cmd(ts=int(time.time()) + 500),
            "no ts": cmd(ts=None),
            "bool ts": cmd(ts=True),
            "bad id": cmd(id="x"),
            "repo not allowed": cmd(repo="evil/repo"),
            "task of another repo": cmd(repo="dsm0014/fishdex", task="swarm-example"),
            "unknown task": cmd(task="nope"),
            "run without confirm": cmd(verb="run"),
            "run confirm string": cmd(verb="run", confirm="true"),
            "maint repo not allowed": cmd(verb="maint-run", repo="dsm0014/fishdex", task=None, confirm=True),
            "maint without confirm": cmd(verb="maint-run", repo="dsm0014/dsm-shai", task=None),
            "maint-suspend is always refused": cmd(verb="maint-suspend", repo=None, task=None),
            "maint-resume is always refused": cmd(verb="maint-resume", repo=None, task=None),
        }
        for label, c in bad.items():
            with self.subTest(label):
                self.assertFalse(self.v(c)[0], label)

    def test_empty_allowlist_fails_closed(self):
        self.assertFalse(self.v(cmd(), swarm_repos=[])[0])

    def test_global_verbs_need_no_repo(self):
        for verb in ("stop", "pause", "resume"):
            self.assertTrue(self.v(cmd(verb=verb, repo=None, task=None))[0], verb)


class HandleTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.started = []

        def popen(argv, **kw):
            self.started.append(argv)
            return FakeProc(argv)
        self.runs = []

        def runner(argv, **kw):
            self.runs.append(argv)
            return type("R", (), {"returncode": 0})()
        self.kills = []
        self.x = executor.Executor(self.e.ecfg, popen=popen, runner=runner, killer=lambda p, s: self.kills.append((p, s)), pids=lambda: [])

    def tearDown(self):
        self.e.close()

    def result(self, cid="c1-abcdef123456"):
        return json.loads(read("%s/results/%s.json" % (self.e.spool, cid)))

    def test_run_uses_argv_list_and_known_path(self):
        self.assertEqual(self.x.handle(cmd(verb="run", confirm=True)), "running")
        argv = self.started[0]
        self.assertIsInstance(argv, list)
        self.assertEqual(argv[:2], ["bash", "/x/swarm/run.sh"])
        self.assertTrue(argv[2].endswith("jobs/swarm-example/task.yaml"))
        self.assertIn("--run-id", argv)
        self.assertNotIn("--dry-run", argv)
        rid = argv[argv.index("--run-id") + 1]
        self.assertTrue(rid.startswith("swarm-example-"))
        self.assertLessEqual(len(rid), 64)

    def test_maintainer_switches_are_always_refused_with_the_make_commands(self):
        for verb in ("maint-suspend", "maint-resume"):
            cid = "c-%s-abcdef123456" % verb.split("-")[1]
            self.x.handle(cmd(id=cid, verb=verb, repo=None, task=None))
            r = self.result(cid)
            self.assertEqual(r["state"], "refused", verb)
            self.assertIn("make maint-suspend or make maint-resume in dsm-shai", r["message"])
        self.assertEqual(self.started, [])

    def test_plan_is_dry_run(self):
        self.x.handle(cmd())
        self.assertIn("--dry-run", self.started[0])

    def test_second_run_is_busy(self):
        self.x.handle(cmd(verb="run", confirm=True))
        self.x.handle(cmd(id="c2-abcdef123456", verb="run", repo="dsm0014/fishdex", task="fishdex-digest", confirm=True))
        self.assertEqual(self.result("c2-abcdef123456")["state"], "refused")
        self.assertIn("busy", self.result("c2-abcdef123456")["message"])
        self.assertEqual(len(self.started), 1)

    def test_busy_when_run_dir_has_no_audit_entry(self):
        self.e.make_run("20261201T010101", [{"id": "s1", "deps": []}])
        self.x.handle(cmd(verb="run", confirm=True))
        self.assertEqual(self.result()["state"], "refused")

    def test_plan_allowed_while_busy(self):
        self.e.make_run("20261201T010101", [{"id": "s1", "deps": []}])
        self.assertEqual(self.x.handle(cmd()), "running")

    def test_stop_signals_tracked_children(self):
        self.x.handle(cmd(verb="run", confirm=True))
        self.x.handle(cmd(id="c3-abcdef123456", verb="stop", repo=None, task=None))
        self.assertEqual(self.kills, [(4242, signal.SIGTERM)])

    def test_pause_resume_call_hermes(self):
        self.x.handle(cmd(verb="pause", repo=None, task=None))
        self.x.handle(cmd(id="c4-abcdef123456", verb="resume", repo=None, task=None))
        self.assertEqual(self.runs[0][:2], ["hermes", "pause"])
        self.assertEqual(self.runs[1], ["hermes", "resume"])

    def test_maint_run_args(self):
        self.x.handle(cmd(verb="maint-run", task=None, confirm=True))
        self.assertEqual(self.started[0], ["bash", "/x/maint/run.sh", "--manual", "--repo", "dsm0014/dsm-shai", "--confirm"])

    def test_refused_command_starts_nothing(self):
        self.x.handle(cmd(repo="evil/repo"))
        self.assertEqual(self.started, [])
        self.assertEqual(self.result()["state"], "refused")

    def test_garbage_does_not_raise(self):
        for junk in (None, [], "x", {"id": 5}, {"id": "../../etc/x1234567"}):
            self.assertIsNone(self.x.handle(junk))

    def test_tick_processes_spool_once_and_publishes(self):
        os.makedirs(self.e.spool + "/commands", exist_ok=True)
        write(self.e.spool + "/commands/c1-abcdef123456.json", json.dumps(cmd()))
        self.x.tick()
        self.x.tick()
        self.assertEqual(len(self.started), 1)
        self.assertTrue(os.path.exists(self.e.spool + "/catalog.json"))
        self.assertTrue(os.path.exists(self.e.spool + "/heartbeat.json"))

    def test_tick_refuses_id_mismatch(self):
        os.makedirs(self.e.spool + "/commands", exist_ok=True)
        write(self.e.spool + "/commands/c1-abcdef123456.json", json.dumps(cmd(id="c9-zzzzzzzzzzzz")))
        self.x.tick()
        self.assertEqual(self.started, [])
        self.assertEqual(self.result()["state"], "refused")

    def test_reap_updates_result(self):
        self.x.handle(cmd(verb="run", confirm=True))
        self.x.children["c1-abcdef123456"][0].rc = 0
        self.x.reap()
        self.assertEqual(self.result()["state"], "done")
        self.assertIn("run_id", self.result())

    def plan_result(self, plan=None, raw=None, rc=0, rid=None):
        """Run a plan command, let its child exit with rc, with the swarm's plan.json in place (a dict, or raw text)."""
        self.x.handle(cmd())
        rid = rid or self.result()["run_id"]
        d = "%s/runs/%s" % (self.e.state_dir, rid)
        os.makedirs(d, exist_ok=True)
        if plan is not None or raw is not None:
            write(d + "/plan.json", raw if raw is not None else json.dumps(plan))
        self.x.children["c1-abcdef123456"][0].rc = rc
        self.x.reap()
        return self.result()

    def test_a_finished_plan_carries_its_bounded_plan_and_the_task_name(self):
        steps = [{"id": "f1", "title": "edit docs/a.md", "tag": "normal", "deps": [], "inputs": ["docs/a.md"], "instruction": "SECRET INSTRUCTION"},
                 {"id": "f2", "title": "edit b", "tag": "hard", "deps": ["f1"]}]
        r = self.plan_result({"steps": steps})
        self.assertEqual((r["state"], r["kind"], r["task"]), ("done", "plan", "swarm-example"))
        self.assertEqual(r["plan"], {"task": "swarm-example", "steps": [
            {"id": "f1", "title": "edit docs/a.md", "tag": "normal", "deps": []}, {"id": "f2", "title": "edit b", "tag": "hard", "deps": ["f1"]}]})
        self.assertNotIn("SECRET INSTRUCTION", json.dumps(r))                  # inputs and instructions are never passed on

    def test_the_plan_is_cut_to_twelve_steps_with_short_plain_titles(self):
        steps = [{"id": "s%d" % i, "title": "t%d\x1b[31m\nx" % i + "y" * 200, "tag": "normal", "deps": []} for i in range(20)]
        steps.append("junk")
        r = self.plan_result({"steps": steps})
        self.assertEqual(len(r["plan"]["steps"]), 12)
        for st in r["plan"]["steps"]:
            self.assertLessEqual(len(st["title"]), 80)
            self.assertNotRegex(st["title"], r"[\x00-\x1f]")

    def test_no_plan_when_the_file_is_missing_broken_or_the_run_failed(self):
        self.assertNotIn("plan", self.plan_result())                              # no plan.json at all
        self.setUp()
        self.assertNotIn("plan", self.plan_result(raw="{not json"))
        self.setUp()
        self.assertNotIn("plan", self.plan_result({"steps": "nope"}))
        self.setUp()
        r = self.plan_result({"steps": [{"id": "a", "title": "t"}]}, rc=1)       # the dry run failed: its plan is not offered
        self.assertEqual((r["state"], "plan" in r), ("failed", False))

    def test_a_plan_run_id_that_leaves_the_runs_directory_is_never_read(self):
        outside = tempfile.mkdtemp(prefix="outside-plan-")
        write(outside + "/plan.json", json.dumps({"steps": [{"id": "leak", "title": "LEAKED"}]}))
        for bad in ("..", "../x", "a/b", "x" * 65, "", None):
            self.assertIsNone(executor.bounded_plan(self.e.state_dir, bad, "t"), repr(bad))
        os.makedirs(self.e.state_dir + "/runs", exist_ok=True)
        os.symlink(outside, self.e.state_dir + "/runs/linked")
        self.assertIsNone(executor.bounded_plan(self.e.state_dir, "linked", "t"))

    def test_a_real_run_does_not_carry_a_plan(self):
        self.x.handle(cmd(verb="run", confirm=True))
        self.x.children["c1-abcdef123456"][0].rc = 0
        self.x.reap()
        self.assertNotIn("plan", self.result())

    def test_catalog_has_modes_and_tasks(self):
        cat = executor.load_catalog(self.e.ecfg)
        self.assertEqual(cat["maint_modes"]["dsm0014/dsm-shai"], "merge-and-run")
        self.assertIn(("swarm-example", "dsm0014/dsm-shai"), [(t["name"], t["repo"]) for t in cat["tasks"]])


if __name__ == "__main__":
    unittest.main()


class IntegrationCopyTests(unittest.TestCase):
    def test_dsm_shai_copy_matches_source(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        a = read(os.path.join(root, "realm", "executor.py"))
        b = read(os.path.join(root, "integration", "dsm-shai", "deploy", "hermes", "jobs", "realm", "executor.py"))
        self.assertEqual(a, b, "re-copy realm/executor.py into integration/dsm-shai/deploy/hermes/jobs/realm/")
