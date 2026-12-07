"""Spec 20: a snapshot of 50 repositories, each with tasks, a run in progress and recent audit history, builds in at most 100 ms
(best of five, so a busy machine does not fail it)."""
import json, os, time, unittest

from realm import state
from tests.helpers import Env, write


class SnapshotBudget(unittest.TestCase):
    def test_fifty_repositories_build_within_100_ms(self):
        e = Env()
        try:
            repos = ["owner/repo-%02d" % i for i in range(50)]
            tasks = [{"dir": "task-%02d-%d" % (i, k), "kind": "swarm", "name": "task-%02d-%d" % (i, k), "repo": r} for i, r in enumerate(repos) for k in range(3)]
            write(e.spool + "/catalog.json", json.dumps({"swarm_repos": repos, "maint_repos": repos[:5], "maint_modes": {r: "observe" for r in repos}, "tasks": tasks, "ts": int(time.time())}))
            now = int(time.time())
            lines = []
            for i, r in enumerate(repos):
                for k in range(12):
                    lines.append(json.dumps({"ts": now - 60 * (i + k), "task": "task-%02d-%d" % (i, k % 3), "repo": r, "status": "ok", "chat_calls": 3, "haiku_calls": 1, "seconds": 40}))
            write(e.state_dir + "/audit.jsonl", "\n".join(lines) + "\n")
            for i in range(0, 50, 5):                                           # ten runs in progress
                e.make_run("run-%02d" % i, [{"id": "s%d" % n, "title": "step", "tag": "chat", "deps": []} for n in range(6)], done=["s0", "s1"])
            best = 1e9
            for _ in range(5):
                t0 = time.perf_counter()
                w = state.build_world(e.scfg, now=now)
                best = min(best, time.perf_counter() - t0)
            self.assertGreaterEqual(len(w["repos"]), 50)
            self.assertLess(best, 0.100, "snapshot took %.0f ms" % (best * 1000))
        finally:
            e.close()


if __name__ == "__main__":
    unittest.main()
