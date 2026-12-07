"""web/listview.js under Node (spec 14): the List view has the same data as the snapshot with 'unknown' spelled out, plus the
canvas label and page title. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const box = { Math, String, Array, Object, Number, Date, JSON, isFinite, document: {} };
vm.createContext(box);
for (const f of ['format.js', 'listview.js', 'demo.js', 'scenarios.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const L = vm.runInContext('ListView', box), D = vm.runInContext('Demo', box);
const out = { running: L.model(D.scenario('running')), unknown: L.model(D.scenario('unknown')), halted: L.model(D.scenario('halted')),
  sentence: L.sentence(D.scenario('running')), sentenceNull: L.sentence(null), titles: {}, empty: L.model({}), nullModel: L.model(null) };
for (const n of D.scenarios) out.titles[n] = L.title(D.scenario(n));
out.titleNull = L.title(null);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class ListViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def station(self, m, label):
        return next(x["value"] for x in m["stations"] if x["label"] == label)

    def test_one_row_per_village_with_state_task_steps_last_run_and_maintainer(self):
        v = self.o["running"]["villages"]
        self.assertEqual([x["repo"] for x in v], ["demo/alpha", "demo/beta", "demo/locked"])
        self.assertEqual([x["state"] for x in v], ["running", "idle", "closed (refused)"])
        self.assertEqual(v[0]["task"], "swarm-example")
        self.assertEqual(v[0]["steps"], "6 steps (inferred): 2 passed, 2 running, 1 queued, 1 unknown")
        self.assertTrue(v[0]["last"].startswith("capped (daily cap) · swarm-example · "))
        self.assertTrue(v[0]["maintainer"].startswith("mode merge-and-run · suspended or running unknown · last ok at "))
        self.assertTrue(v[1]["maintainer"].startswith("mode observe · suspended · last capped at "))
        self.assertEqual((v[1]["task"], v[1]["steps"]), ("none", "none"))
        self.assertEqual(v[2]["last"], "unknown")                      # recent: null means unknown, not "no runs"

    def test_stations_list_slots_granary_river_executor_and_kill_switches(self):
        m = self.o["running"]
        self.assertEqual(self.station(m, "Mill (local model slots)"), "1 of 2 in use")
        self.assertEqual(self.station(m, "Haiku slots"), "1 of 2 in use")
        self.assertEqual(self.station(m, "Granary (Haiku calls today)"), "137 used of 200, 63 left")
        self.assertEqual(self.station(m, "River (GPU memory)"), "unknown")
        self.assertEqual(self.station(m, "Kill switches"), "none")
        self.assertEqual(self.station(m, "Executor"), "unknown")       # the sample has no heartbeat field
        self.assertEqual(self.station(self.o["halted"], "Realm"), "paused")

    def test_everything_missing_is_spelled_unknown(self):
        u = self.o["unknown"]
        for label in ("Realm", "Mill (local model slots)", "Haiku slots", "Granary (Haiku calls today)", "River (GPU memory)", "Executor"):
            self.assertEqual(self.station(u, label), "unknown", label)
        for v in u["villages"][:2]:
            self.assertEqual((v["state"], v["steps"], v["last"]), ("unknown", "unknown", "unknown"))
            self.assertEqual(v["maintainer"], "mode unknown · suspended or running unknown · last unknown at unknown")

    def test_no_snapshot_gives_empty_tables_not_errors(self):
        for m in (self.o["empty"], self.o["nullModel"]):
            self.assertEqual(m["villages"], [])
            self.assertEqual(len(m["stations"]), 7)

    def test_canvas_label_and_page_title_follow_the_world(self):
        self.assertEqual(self.o["sentence"], "Map of the kingdom: 3 villages (1 running, 1 idle, 1 closed). Realm running. "
                         "Haiku calls: 137 used of 200, 63 left. Use the village list or the List view for keyboard access.")
        self.assertEqual(self.o["sentenceNull"], "Map of the kingdom: waiting for the realm.")
        t = self.o["titles"]
        self.assertEqual((t["running"], t["idle"], t["halted"], t["kill-switch"]), ("dsm-realm: 1 running", "dsm-realm: idle", "dsm-realm: halted", "dsm-realm: halted"))
        self.assertEqual(self.o["titleNull"], "dsm-realm")


if __name__ == "__main__":
    unittest.main()
