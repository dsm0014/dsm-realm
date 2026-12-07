"""web/demo.js and web/scenarios.js under Node (spec 21): the ten named scenarios exist, are deterministic and build the right
number of repositories. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r'''
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const box = { Math, String, Object, Array, Number, JSON, Date, URLSearchParams };
vm.createContext(box);
for (const f of ['demo.js', 'scenarios.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const D = vm.runInContext('Demo', box), out = { names: D.scenarios, worlds: {}, again: {}, bad: D.scenario('nope'), proto: D.scenario('constructor') };
for (const n of D.scenarios) { out.worlds[n] = D.scenario(n); out.again[n] = D.scenario(n); }
const fq = (q) => { const r = D.fromQuery(q); return { repos: r.world.repos.length, still: r.still, error: r.error, zoom: r.q.get('zoom') }; };
const gp = (q) => D.fromQuery(q).world.global.gpu;
out.gpu = [gp('?gpu=0.5'), gp('?gpu=7'), gp('?gpu=-2'), gp('?gpu=abc'), gp('')];
out.q = { none: fq(''), named: fq('?demo=1&scenario=fleet'), still: fq('?still=1'), bad: fq('?scenario=nope&zoom=2') };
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

    def test_query_string_selects_the_scenario_and_stillness(self):
        q = self.out["q"]
        self.assertEqual(q["none"], {"repos": 3, "still": False, "error": "", "zoom": None})        # the animated sample world
        self.assertEqual((q["named"]["repos"], q["named"]["still"]), (50, True))                      # a named scenario is fixed
        self.assertTrue(q["still"]["still"])
        self.assertEqual(q["bad"]["repos"], 3)                                                       # unknown name: the sample, with a message
        self.assertTrue(q["bad"]["error"].startswith('Unknown scenario "nope". Known: idle, running'))
        self.assertEqual(q["bad"]["zoom"], "2")

    def test_the_gpu_parameter_gives_the_river_a_level_clamped_to_zero_to_one_and_is_ignored_when_not_a_number(self):
        g = self.out["gpu"]
        self.assertEqual(g[0], {"vram_used_mb": 8192, "vram_total_mb": 16384})
        self.assertEqual(g[1]["vram_used_mb"], 16384)
        self.assertEqual(g[2]["vram_used_mb"], 0)
        self.assertEqual(g[3], {"vram_used_mb": None, "vram_total_mb": None})      # the sample's own unknown level
        self.assertEqual(g[4], g[3])

    def test_no_real_names_or_tokens(self):
        text = json.dumps(self.out["worlds"])
        for bad in ("dsm0014", "ghp_", "token"):
            self.assertNotIn(bad, text)


if __name__ == "__main__":
    unittest.main()
