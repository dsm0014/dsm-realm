import json, os, time, unittest
from realm import state
from tests.helpers import Env

STEPS = [{"id": "s1", "title": "a", "tag": "normal", "deps": []}, {"id": "s2", "title": "b", "tag": "normal", "deps": []},
         {"id": "s3", "title": "c", "tag": "normal", "deps": []}, {"id": "merge", "title": "m", "tag": "hard", "deps": ["s1", "s2", "s3"]}]


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()

    def tearDown(self):
        self.e.close()

    def world(self):
        return state.build_world(self.e.scfg)

    def repo(self, w, name):
        return next(r for r in w["repos"] if r["repo"] == name)

    def command_rows(self, verb, state, plan):
        from realm import executor
        executor.write_json(self.e.spool + "/commands/c9-abcdef123456.json", {"id": "c9-abcdef123456", "ts": 1, "verb": verb, "repo": "dsm0014/dsm-shai", "task": "swarm-example"})
        executor.write_json(self.e.spool + "/results/c9-abcdef123456.json", {"state": state, "message": "m", "ts": 2, "plan": plan})
        return self.world()["commands"]["recent"]

    def test_a_finished_plan_command_carries_its_plan_cut_again_to_the_limits(self):
        plan = {"task": "swarm-example", "steps": [{"id": "s%d" % i, "title": "T\x1b[1m" + "y" * 200, "tag": "hard", "deps": ["s0", 7], "inputs": ["SECRET"], "instruction": "SECRET"} for i in range(20)] + ["junk", {"id": ""}]}
        row = self.command_rows("plan", "done", plan)[-1]
        self.assertEqual(len(row["plan"]["steps"]), 12)
        st = row["plan"]["steps"][0]
        self.assertEqual(sorted(st), ["deps", "id", "tag", "title"])
        self.assertLessEqual(len(st["title"]), 80)
        self.assertNotIn("\x1b", st["title"])
        self.assertEqual(st["deps"], ["s0"])                                           # a non-string dependency is dropped
        self.assertNotIn("SECRET", json.dumps(row))

    def test_only_a_done_plan_command_carries_a_plan_and_a_malformed_plan_is_dropped(self):
        good = {"task": "t", "steps": [{"id": "a", "title": "x"}]}
        self.assertNotIn("plan", self.command_rows("plan", "running", good)[-1])
        self.assertNotIn("plan", self.command_rows("plan", "failed", good)[-1])
        self.assertNotIn("plan", self.command_rows("run", "done", good)[-1])           # a real run never shows a plan
        for bad in ("x", ["a"], {"steps": "no"}, None, {}):
            self.assertNotIn("plan", self.command_rows("plan", "done", bad)[-1], bad)

    def test_repo_work_entries_land_in_their_village_not_in_unassigned(self):
        import json as _json
        from tests.helpers import write
        self.e.publish_catalog()
        entries = [{"ts": 10, "kind": "repo_work", "task": "repo-work-dsm0014-dsm-realm", "run_id": "r1", "status": "ok"},
                   {"ts": 11, "kind": "repo_work", "task": "repo-work-dsm0014-dsm-shai", "run_id": "r2", "status": "failed", "reason": "tests"},
                   {"ts": 12, "kind": "repo_work", "task": "repo-work-nobody-listed", "run_id": "r3", "status": "ok"}]
        write(self.e.state_dir + "/audit.jsonl", "".join(_json.dumps(x) + "\n" for x in entries))
        w = self.world()
        by = {r["repo"]: r for r in w["repos"]}
        self.assertEqual([x["run_id"] for x in by["dsm0014/dsm-realm"]["recent"] if x["run_id"] in ("r1", "r2", "r3")], ["r1"])
        self.assertEqual([x["run_id"] for x in by["dsm0014/dsm-shai"]["recent"] if x["run_id"] in ("r1", "r2", "r3")], ["r2"])
        self.assertIn("r3", [x["run_id"] for x in by["unassigned"]["recent"]])         # a repo-work task for a repo that is not allowed stays unassigned
        self.assertEqual(state.task_repo_map({"swarm_repos": ["a-b/c-d"], "tasks": []}), {"repo-work-a-b-c-d": "a-b/c-d"})   # hyphens in both names

    def test_snapshot_carries_its_contract_version(self):
        self.assertEqual(self.world()["version"], state.SNAPSHOT_VERSION)
        self.assertEqual(state.SNAPSHOT_VERSION, 1)

    def test_unknown_when_nothing_published(self):
        w = self.world()
        self.assertTrue(any("catalog" in x for x in w["global"]["source_errors"]))
        self.assertTrue(any("executor" in x for x in w["global"]["source_errors"]))
        self.assertIsNone(w["global"]["gpu"]["vram_used_mb"])
        self.assertFalse(w["global"]["executor"]["alive"])

    def test_catalog_builds_villages_per_repo(self):
        self.e.publish_catalog()
        w = self.world()
        self.assertEqual({r["repo"] for r in w["repos"]}, {"dsm0014/dsm-shai", "dsm0014/dsm-realm", "dsm0014/fishdex"})
        self.assertEqual({t["name"] for t in self.repo(w, "dsm0014/dsm-shai")["tasks"]}, {"swarm-example", "swarm-repo-work"})
        self.assertEqual(self.repo(w, "dsm0014/dsm-shai")["maintainer"]["mode"], "merge-and-run")

    def test_recent_maps_task_to_repo_and_orders_newest_last(self):
        self.e.publish_catalog()
        r = self.repo(self.world(), "dsm0014/dsm-shai")
        self.assertEqual(r["recent"][-1]["task"], "maintainer")
        self.assertIn("swarm-example", [x["task"] for x in r["recent"]])
        self.assertEqual(self.repo(self.world(), "dsm0014/fishdex")["recent"][-1]["status"], "capped")

    def test_running_run_and_slot_caps(self):
        self.e.publish_catalog()
        self.e.make_run("swarm-example-20261201T010101", STEPS, done=["s1"])
        w = self.world()
        run = self.repo(w, "dsm0014/dsm-shai")["running"]
        self.assertEqual(run["task"], "swarm-example")
        st = {s["id"]: s["state"] for s in run["steps"]}
        self.assertEqual(st["s1"], "passed")
        self.assertEqual(st["merge"], "queued")
        self.assertLessEqual(sum(1 for s in run["steps"] if s["state"] == "running" and s["worker"] == "chat"), 2)
        self.assertLessEqual(w["global"]["local_slots"]["in_use"], 2)

    def test_cap_never_exceeded_with_many_ready_steps(self):
        steps = [{"id": "s%d" % i, "title": "x", "tag": "normal", "deps": []} for i in range(8)]
        self.e.publish_catalog()
        self.e.make_run("swarm-example-20261201T010102", steps)
        run = self.repo(self.world(), "dsm0014/dsm-shai")["running"]
        self.assertEqual(sum(1 for s in run["steps"] if s["state"] == "running"), 2)

    def test_finished_stale_and_planless_runs_are_not_running(self):
        self.e.publish_catalog()
        self.e.make_run("20261120T030000", STEPS)  # has an audit entry in the demo history
        self.e.make_run("swarm-example-old", STEPS, age=7200)  # stale
        os.makedirs(self.e.state_dir + "/runs/noplan")
        w = self.world()
        self.assertTrue(all(r["running"] is None for r in w["repos"]))

    def test_last_task_work_is_shown_only_while_idle_and_only_when_it_did_something(self):
        self.e.publish_catalog()
        audit = os.path.join(self.e.state_dir, "audit.jsonl")
        def entry(rid, status):
            with open(audit, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": int(time.time()), "task": "swarm-example", "run_id": rid, "status": status, "dry_run": False}) + "\n")
        self.e.make_run("swarm-example-20261120T010000", STEPS, done=["s1"])            # a finished step: the last task did work
        entry("swarm-example-20261120T010000", "failed")
        r = self.repo(self.world(), "dsm0014/dsm-shai")
        self.assertIsNone(r["running"])
        self.assertEqual(r["last"]["task"], "swarm-example")
        self.assertTrue(r["last"]["did_work"])
        self.assertEqual([x["state"] for x in r["last"]["steps"]][:2], ["passed", "queued"])
        self.e.make_run("swarm-example-20261121T010000", STEPS)                          # nothing finished: the last task did nothing
        entry("swarm-example-20261121T010000", "skipped")
        r = self.repo(self.world(), "dsm0014/dsm-shai")
        self.assertIsNone(r["running"])
        self.assertFalse(r["last"]["did_work"])

    def test_unattributable_run_goes_to_unassigned(self):
        self.e.publish_catalog()
        self.e.make_run("20269999T000000", STEPS)
        w = self.world()
        self.assertEqual(w["repos"][-1]["repo"], "unassigned")
        self.assertIsNotNone(w["repos"][-1]["running"])

    def test_unassigned_is_marked_as_not_a_repository(self):
        self.e.publish_catalog()
        self.e.make_run("20269999T000000", STEPS)
        by = {r["repo"]: r for r in self.world()["repos"]}
        u = by["unassigned"]
        self.assertEqual(u["kind"], "unassigned")
        self.assertIsNone(u["allowed"])                      # no allowlist applies: neither allowed nor refused
        self.assertEqual(u["tasks"], [])
        for name, r in by.items():
            if name != "unassigned":
                self.assertNotIn("kind", r)
                self.assertIsInstance(r["allowed"], bool)

    def test_maintainer_events_come_from_the_maintainer_audit(self):
        # the maintainer CronJob writes run/merge/close to $MAINT_STATE/audit.jsonl, not to the swarm audit (seen live 2026-12-10)
        self.e.publish_catalog()
        now = int(time.time()) + 100
        os.makedirs(self.e.data + "/maintainer", exist_ok=True)
        with open(self.e.data + "/maintainer/audit.jsonl", "w") as f:
            f.write(json.dumps({"event": "run", "repo": "dsm0014/dsm-shai", "mode": "merge-and-run", "status": "ok", "ts": now}) + "\n")
            f.write(json.dumps({"event": "close", "repo": "dsm0014/dsm-shai", "pr": 7, "ts": now + 1}) + "\n")
        r = self.repo(state.build_world(dict(self.e.scfg, maint_state=self.e.data + "/maintainer")), "dsm0014/dsm-shai")
        self.assertEqual((r["maintainer"]["last_ts"], r["maintainer"]["last_status"]), (now, "ok"))
        self.assertEqual([x["reason"] for x in r["recent"][-1:]], ["closed PR #7"])

    def test_repo_work_steps_take_the_worker_from_the_audit_call_counts(self):
        self.e.publish_catalog()
        names = {"dsm0014/dsm-shai": "rw-haiku", "dsm0014/dsm-realm": "rw-mixed"}
        calls = {"rw-haiku": (0, 2), "rw-mixed": (1, 1)}
        with open(self.e.state_dir + "/audit.jsonl", "a") as f:
            for repo, rid in names.items():
                os.makedirs("%s/runs/%s/steps" % (self.e.state_dir, rid), exist_ok=True)
                open("%s/runs/%s/steps/s1.out" % (self.e.state_dir, rid), "w").close()
                task = "repo-work-" + repo.replace("/", "-")
                f.write(json.dumps({"task": task, "run_id": rid, "status": "ok", "ts": int(time.time()) + 50, "chat_calls": calls[rid][0], "haiku_calls": calls[rid][1]}) + "\n")
        w = self.world()
        self.assertEqual([s["worker"] for s in self.repo(w, "dsm0014/dsm-shai")["last"]["steps"]], ["haiku"])
        self.assertEqual([s["worker"] for s in self.repo(w, "dsm0014/dsm-realm")["last"]["steps"]], [None])   # both called: not claimed

    def test_kill_switches(self):
        os.makedirs(self.e.data + "/maintainer", exist_ok=True)
        open(self.e.data + "/ESTOP", "w").close()
        open(self.e.data + "/claude-haiku/disabled", "w").close()
        g = self.world()["global"]
        self.assertTrue(g["paused"])
        self.assertEqual(set(g["kill_switches"]), {"estop", "haiku-disabled"})

    def test_haiku_gauge_and_missing_file_is_zero(self):
        self.assertEqual(self.world()["global"]["haiku"], {"used_today": 37, "daily_cap": 200})
        os.remove(self.e.data + "/claude-haiku/calls-" + time.strftime("%Y-%m-%d"))
        self.assertEqual(self.world()["global"]["haiku"]["used_today"], 0)

    def test_prometheus_down_is_unknown_not_error(self):
        cfg = dict(self.e.scfg, prom_url="http://127.0.0.1:9", prom_timeout=0.3)
        g = state.build_world(cfg)["global"]
        self.assertIsNone(g["gpu"]["vram_used_mb"])
        self.assertTrue(any(x.startswith("prometheus") for x in g["source_errors"]))

    def test_torn_and_bad_audit_lines_are_skipped(self):
        with open(self.e.state_dir + "/audit.jsonl", "a") as f:
            f.write("not json\n{\"task\": \"swarm-example\", \"stat")
        self.e.publish_catalog()
        self.assertTrue(self.world()["repos"])

    def test_snapshot_is_json_serialisable(self):
        self.e.publish_catalog()
        json.dumps(self.world())


if __name__ == "__main__":
    unittest.main()
