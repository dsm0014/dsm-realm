"""Spec 23: pull requests and hand-offs in the snapshot come only from the audit, and unknown stays null."""
import json, os, time, unittest

from realm import living, state
from tests.helpers import Env

URL = "https://github.com/o/r/pull/7"


def repo_of(e):
    return e.get("repo", "o/r")


class PrTests(unittest.TestCase):
    def test_a_run_with_a_pull_request_is_open_until_a_merge_or_close_is_recorded(self):
        run = {"ts": 10, "task": "t", "status": "ok", "pr_url": URL}
        self.assertEqual(living.pr_infos([run], repo_of)["o/r"], {"state": "open", "url": URL, "number": 7, "ts": 10})
        self.assertEqual(living.pr_infos([run, {"ts": 20, "event": "merge", "pr": 7}], repo_of)["o/r"]["state"], "merged")
        self.assertEqual(living.pr_infos([run, {"ts": 20, "event": "close", "pr": "7"}], repo_of)["o/r"]["state"], "closed")
        self.assertEqual(living.pr_infos([run, {"ts": 20, "event": "merge", "pr": 8}], repo_of)["o/r"]["state"], "open")   # another PR
        self.assertEqual(living.pr_infos([{"ts": 5, "event": "merge", "pr": 7}, run], repo_of)["o/r"]["state"], "open")     # an older record

    def test_an_odd_url_is_unknown_not_open_and_a_dry_run_has_no_pr(self):
        for url in ("http://github.com/o/r/pull/7", "https://example.com/pull/1", "javascript:alert(1)", "https://github.com/o/r/pull/x"):
            info = living.pr_infos([{"ts": 1, "pr_url": url}], repo_of)["o/r"]
            self.assertIsNone(info["state"], url)
            self.assertIsNone(info["url"], url)
        self.assertEqual(living.pr_infos([{"ts": 1, "pr_url": URL, "dry_run": True}, {"ts": 2, "pr_url": None}], repo_of), {})


class HandoffTests(unittest.TestCase):
    def test_only_a_record_between_two_known_repositories_counts(self):
        a = [{"event": "handoff", "from": "o/a", "to": "o/b", "ts": 5}, {"event": "handoff", "from": "o/a", "to": "o/zzz", "ts": 6},
             {"event": "handoff", "from": "o/a", "to": "o/a", "ts": 7}, {"event": "handoff", "from": "o/a", "to": "o/b", "ts": "x"},
             {"event": "run", "from": "o/a", "to": "o/b", "ts": 9}]
        self.assertEqual(living.handoffs(a, {"o/a", "o/b"}), [{"from": "o/a", "to": "o/b", "ts": 5}])

    def test_at_most_twenty_and_the_newest_kept(self):
        a = [{"event": "handoff", "from": "o/a", "to": "o/b", "ts": i} for i in range(30)]
        out = living.handoffs(a, {"o/a", "o/b"})
        self.assertEqual((len(out), out[0]["ts"], out[-1]["ts"]), (20, 10, 29))


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.e.publish_catalog()

    def tearDown(self):
        self.e.close()

    def audit(self, *entries):
        with open(self.e.state_dir + "/audit.jsonl", "a", encoding="utf-8") as f:
            for x in entries:
                f.write(json.dumps(x) + "\n")

    def test_the_snapshot_carries_pr_and_handoffs_and_a_handoff_makes_no_village(self):
        now = int(time.time())
        self.audit({"ts": now - 50, "repo": "dsm0014/dsm-shai", "task": "t", "run_id": "x-1", "status": "ok", "pr_url": "https://github.com/dsm0014/dsm-shai/pull/3"},
                   {"ts": now - 5, "event": "handoff", "from": "dsm0014/dsm-shai", "to": "dsm0014/dsm-realm"})
        w = state.build_world(self.e.scfg, now)
        by = {r["repo"]: r for r in w["repos"]}
        self.assertEqual(by["dsm0014/dsm-shai"]["pr"]["state"], "open")
        self.assertIsNone(by["dsm0014/dsm-realm"]["pr"])
        self.assertEqual(w["global"]["handoffs"], [{"from": "dsm0014/dsm-shai", "to": "dsm0014/dsm-realm", "ts": now - 5}])
        self.assertNotIn(state.UNASSIGNED, by)
        self.assertFalse([x for r in w["repos"] for x in r["recent"] if x["task"] == "maintainer" and x["reason"] == "handoff"])

    def test_no_records_means_no_handoffs_and_no_pr(self):
        w = state.build_world(self.e.scfg)
        self.assertEqual(w["global"]["handoffs"], [])
        self.assertTrue(all(r["pr"] is None for r in w["repos"]))


if __name__ == "__main__":
    unittest.main()
