"""web/demo.js and web/scenarios.js under Node (spec 21): the ten named scenarios exist, are deterministic and build the right
number of repositories. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r'''
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const box = { Math, String, Object, Array, Number, JSON, Date };
vm.createContext(box);
for (const f of ['demo.js', 'scenarios.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const D = vm.runInContext('Demo', box), out = { names: D.scenarios, worlds: {}, again: {}, bad: D.scenario('nope'), proto: D.scenario('constructor') };
for (const n of D.scenarios) { out.worlds[n] = D.scenario(n); out.again[n] = D.scenario(n); }
console.log(JSON.stringify(out));
'''

NAMES = ["idle", "running", "halted", "kill-switch", "executor-offline", "unknown", "many", "fleet", "failures", "long-names"]


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class ScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.out = json.loads(p.stdout)

    def test_the_ten_named_scenarios_exist(self):
        self.assertEqual(self.out["names"], NAMES)
        self.assertEqual(sorted(self.out["worlds"]), sorted(NAMES))

    def test_unknown_names_return_null(self):
        self.assertIsNone(self.out["bad"])
        self.assertIsNone(self.out["proto"])

    def test_scenarios_are_deterministic(self):
        for n in NAMES:
            self.assertEqual(self.out["worlds"][n], self.out["again"][n], n)
            self.assertEqual(self.out["worlds"][n]["ts"], 1790000000, n)

    def test_repository_counts(self):
        self.assertEqual(len(self.out["worlds"]["many"]["repos"]), 20)
        self.assertEqual(len(self.out["worlds"]["fleet"]["repos"]), 50)
        self.assertEqual(len(self.out["worlds"]["running"]["repos"]), 3)

    def test_state_differences_that_define_each_scenario(self):
        w = self.out["worlds"]
        self.assertTrue(w["halted"]["global"]["paused"])
        self.assertEqual(w["kill-switch"]["global"]["kill_switches"], ["haiku-disabled"])
        self.assertFalse(w["executor-offline"]["global"]["executor"]["alive"])
        self.assertIsNone(w["unknown"]["global"]["haiku"]["used_today"])
        self.assertNotIn("running", w["unknown"]["repos"][0])
        self.assertIsNone(w["idle"]["repos"][0]["running"])

    def test_no_real_names_or_tokens(self):
        text = json.dumps(self.out["worlds"])
        for bad in ("dsm0014", "ghp_", "token"):
            self.assertNotIn(bad, text)


if __name__ == "__main__":
    unittest.main()
