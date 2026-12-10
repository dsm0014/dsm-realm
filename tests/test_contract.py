"""Contract test: the world snapshot built by realm.state has exactly the fields documented in docs/contract.md."""
import json, os, re, time, unittest
from realm import executor, state
from tests.helpers import Env, cmd, write, read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def paths(value, prefix=""):
    """Field paths of a JSON value; list elements are merged under `[]`."""
    out = set()
    if isinstance(value, dict):
        for k, v in value.items():
            p = prefix + "." + k if prefix else k
            out.add(p)
            out |= paths(v, p)
    elif isinstance(value, list):
        for v in value:
            out |= paths(v, prefix + "[]")
    return out


def documented():
    text = read(os.path.join(ROOT, "docs", "contract.md"), encoding="utf-8")
    block = re.search(r"## World snapshot.*?```json\n(.*?)```", text, re.S).group(1)
    return paths(json.loads(block))


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.e.publish_catalog()
        self.e.make_run("swarm-example-20260101-000000",
                        [{"id": "s0", "title": "a", "tag": "normal", "deps": []},
                         {"id": "s1", "title": "b", "tag": "hard", "deps": ["s0"]}], done=["s0"])
        self.e.make_run("legacy-20260101-000000", [{"id": "s0", "title": "a", "tag": "normal", "deps": []}], done=["s0"])   # finished, unassigned: fills repos[].last
        with open(self.e.state_dir + "/audit.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": int(time.time()), "task": "legacy", "run_id": "legacy-20260101-000000", "status": "ok", "dry_run": False}) + "\n")
            f.write(json.dumps({"ts": int(time.time()), "repo": "dsm0014/dsm-shai", "task": "t", "run_id": "t-1", "status": "ok", "pr_url": "https://github.com/dsm0014/dsm-shai/pull/7"}) + "\n")
            f.write(json.dumps({"ts": int(time.time()), "event": "handoff", "from": "dsm0014/dsm-shai", "to": "dsm0014/dsm-realm"}) + "\n")
        executor.write_json(self.e.spool + "/heartbeat.json", {"ts": int(time.time())})
        executor.write_json(self.e.spool + "/results/c1-abcdef123456.json", {"state": "done", "message": "ok", "ts": int(time.time()),
                                                                          "plan": {"task": "swarm-example", "steps": [{"id": "f1", "title": "edit a", "tag": "normal", "deps": []}]}})
        executor.write_json(self.e.spool + "/commands/c1-abcdef123456.json", cmd())

    def tearDown(self):
        self.e.close()

    def test_snapshot_fields_match_the_documented_contract(self):
        have = paths(state.build_world(self.e.scfg))
        want = documented()
        self.assertEqual(sorted(want - have), [], "documented but missing from a built snapshot")
        self.assertEqual(sorted(have - want), [], "built but not documented in docs/contract.md")


if __name__ == "__main__":
    unittest.main()
