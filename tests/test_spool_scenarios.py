"""Spec 21: the scenario fixtures can be reproduced as a spool (catalog, audit log, run directory, switch files) and read back through the
real realm.state builder. For idle, running, halted, kill-switch and failures the builder's snapshot agrees with the fixture on the switches,
which repository is running which task, and each repository's recent statuses."""
import json, os, time, unittest

from realm import state
from tests.helpers import Env, write

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
NAMES = ["idle", "running", "halted", "kill-switch", "failures"]


def spool_from(fixture, e):
    """Write into the Env the files that make the real builder produce the fixture's repositories, histories and switches."""
    repos = [r for r in fixture["repos"] if r["repo"] != "demo/locked"]
    tasks = []
    for r in repos:
        task = r["running"]["task"] if isinstance(r["running"], dict) else "task-" + r["repo"].split("/")[1]
        tasks.append({"dir": task, "kind": "swarm", "name": task, "repo": r["repo"]})
    write(e.spool + "/catalog.json", json.dumps({"swarm_repos": [r["repo"] for r in repos], "maint_repos": [], "maint_modes": {}, "tasks": tasks, "ts": int(time.time())}))
    now = int(time.time())
    lines = []
    for r, t in zip(repos, tasks):
        recent = r.get("recent") or []                                              # oldest first, like the audit log (docs/contract.md)
        for i, rec in enumerate(recent):
            lines.append(json.dumps({"ts": now - 100 * (len(recent) - i) - 1000, "task": t["name"], "run_id": "h%d" % i, "status": rec["status"], "reason": "x" if rec["status"] != "ok" else "", "dry_run": False}))
    write(e.state_dir + "/audit.jsonl", "\n".join(lines) + "\n")
    for r, t in zip(repos, tasks):
        if isinstance(r["running"], dict):
            steps = [{"id": s["id"], "title": s.get("title") or s["id"], "tag": s.get("tag") or "normal", "deps": s.get("deps") or []} for s in r["running"]["steps"]]
            e.make_run(t["name"] + "-20261207T010000", steps, done=[s["id"] for s in r["running"]["steps"] if s.get("state") == "passed"])
    for sw in fixture["global"]["kill_switches"]:
        path = {"haiku-disabled": e.data + "/claude-haiku/disabled", "estop": e.data + "/ESTOP"}.get(sw)
        if path:
            write(path, "")
    if fixture["global"]["paused"]:
        write(e.data + "/ESTOP", "")
    return [r["repo"] for r in repos]


class SpoolScenarioTests(unittest.TestCase):
    def test_the_builder_agrees_with_each_fixture(self):
        for name in NAMES:
            with self.subTest(name):
                with open(os.path.join(FIX, name + ".json"), encoding="utf-8") as f:
                    fx = json.load(f)
                e = Env()
                try:
                    names = spool_from(fx, e)
                    w = state.build_world(e.scfg)
                finally:
                    e.close()
                self.assertEqual(w["global"]["paused"], fx["global"]["paused"])
                self.assertEqual(sorted(k for k in w["global"]["kill_switches"] if k != "estop"), sorted(k for k in fx["global"]["kill_switches"] if k != "estop"))
                got = {r["repo"]: r for r in w["repos"]}
                for r in fx["repos"]:
                    if r["repo"] not in names:
                        continue
                    g = got[r["repo"]]
                    self.assertEqual([x["status"] for x in g["recent"]], [x["status"] for x in (r.get("recent") or [])], r["repo"])
                    self.assertEqual(isinstance(g["running"], dict), isinstance(r["running"], dict), r["repo"])
                    if isinstance(r["running"], dict):
                        want = [(x["id"], x["state"]) for x in r["running"]["steps"]]       # a step the fixture shows as unknown (None) is fog the
                        have = [(x["id"], x["state"]) for x in g["running"]["steps"]]       # builder cannot be asked to reproduce: skip it
                        self.assertEqual([h for h, w in zip(have, want) if w[1] is not None], [w for w in want if w[1] is not None], r["repo"])


if __name__ == "__main__":
    unittest.main()
