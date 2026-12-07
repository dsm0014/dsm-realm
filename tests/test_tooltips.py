"""web/format.js and web/tooltips.js under Node (spec 04, spec 14): tooltip text in words, unknown values said as 'unknown'.
Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const box = { String, Array, Object, Number, Date, isFinite, document: { createElement() { return { setAttribute() {}, appendChild() {}, addEventListener() {} }; }, createTextNode() { return {}; } } };
vm.createContext(box);
for (const f of ['format.js', 'tooltips.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const T = vm.runInContext('Tips', box), F = vm.runInContext('Fmt', box);
console.log(JSON.stringify({
  txt: [F.txt(null), F.txt(undefined), F.txt(''), F.txt(0), F.txt('a')],
  num: [F.num(3), F.num(NaN), F.num('3'), F.num(null)],
  short: [F.shortName('dsm0014/dsm-shai'), F.shortName('plain'), F.shortName(null)],
  when: [F.when(null), F.when('x')],
  stateOf: [F.stateOf({ state: 'running' }), F.stateOf({}), F.stateOf(null)],
  village: [T.village({ repo: 'a/b', allowed: false, running: null }), T.village({ repo: 'a/b', allowed: true, running: { task: 't' } }), T.village({ repo: 'a/b' })],
  board: [T.board(undefined), T.board(null)],
  step: T.step({ id: 's1', title: 'x', tag: 'hard', worker: 'haiku', state: 'queued' }),
  maintainer: T.maintainer({ mode: 'observe', suspended: null, last_status: 'ok', last_ts: null }),
  recent: [T.recent(null), T.recent({ ts: null, task: 'k', status: 'failed', reason: 'red', chat_calls: 1, haiku_calls: 0, dry_run: true, pr_url: 'u' })]
}));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class TooltipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_formatting_says_unknown_for_missing_values(self):
        self.assertEqual(self.o["txt"], ["unknown", "unknown", "unknown", "0", "a"])
        self.assertEqual(self.o["num"], [3, None, None, None])
        self.assertEqual(self.o["short"], ["dsm-shai", "plain", "unknown"])
        self.assertEqual(self.o["when"], ["unknown", "unknown"])
        self.assertEqual(self.o["stateOf"], ["running", None, None])

    def test_village_tooltip_states_access_and_work_in_words(self):
        v = self.o["village"]
        self.assertEqual(v[0], "a/b · refused (not in the allowlist) · idle")
        self.assertEqual(v[1], "a/b · allowed · running t")
        self.assertEqual(v[2], "a/b · allowed: unknown · run state unknown")

    def test_board_step_maintainer_and_recent_tooltips(self):
        self.assertEqual(self.o["board"], ["Quest board: run state unknown", "Quest board: no quest, villagers are idle"])
        self.assertEqual(self.o["step"], "s1 · x · tag hard · worker haiku · state queued (inferred from the run directory)")
        self.assertEqual(self.o["maintainer"], "Maintainer: mode observe · suspended unknown · last ok at unknown")
        self.assertEqual(self.o["recent"][0], "Run: unknown")
        self.assertEqual(self.o["recent"][1], "unknown · k · failed (red) · chat 1, haiku 0 · dry run · has PR")


if __name__ == "__main__":
    unittest.main()
