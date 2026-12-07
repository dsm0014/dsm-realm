"""web/announce.js under Node (spec 14): what is announced when the snapshot changes, at most one announcement a second,
identical consecutive ones dropped. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const box = { Array, Object, String, Infinity }; vm.createContext(box);
vm.runInContext(fs.readFileSync(process.argv[process.argv.length - 1] + '/announce.js', 'utf8'), box);
const A = vm.runInContext('Announce', box);
const w = (o) => Object.assign({ global: { paused: false, kill_switches: [], executor: { alive: true } }, repos: [], commands: { recent: [] } }, o);
const repo = (running, recent) => ({ repo: 'demo/alpha', running, recent: recent || [] });
const out = {};
out.start = A.diff(w({ repos: [repo(null)] }), w({ repos: [repo({ task: 'swarm-example' })] }));
out.finish = A.diff(w({ repos: [repo({ task: 't' })] }), w({ repos: [repo(null, [{ status: 'ok' }])] }));
out.finishUnknown = A.diff(w({ repos: [repo({ task: 't' })] }), w({ repos: [repo(null)] }));
out.unknownIsNotAChange = [A.diff(w({ repos: [repo(null)] }), w({ repos: [repo(undefined)] })), A.diff(w({ repos: [repo(undefined)] }), w({ repos: [repo({ task: 'x' })] }))];
out.halt = A.diff(w({}), w({ global: { paused: true, kill_switches: ['haiku-disabled'], executor: { alive: true } } }));
out.resume = A.diff(w({ global: { paused: true, kill_switches: [], executor: { alive: true } } }), w({}));
out.executor = [A.diff(w({}), w({ global: { paused: false, kill_switches: [], executor: { alive: false } } })), A.diff(w({ global: { paused: false, kill_switches: [], executor: { alive: false } } }), w({}))];
out.noExecutorField = A.diff(w({ global: { paused: false, kill_switches: [] } }), w({ global: { paused: false, kill_switches: [], executor: { alive: false } } }));
out.command = A.diff(w({ commands: { recent: [{ id: 'c1', verb: 'plan', state: 'running' }] } }), w({ commands: { recent: [{ id: 'c1', verb: 'plan', state: 'done', message: 'dry run wrote a plan' }, { id: 'c2', verb: 'run', state: 'queued' }] } }));
out.nothing = [A.diff(null, w({})), A.diff(w({}), null), A.diff(w({}), w({}))];
// the rate limiter, on a fake clock
let t = 0; const said = [], timers = [];
const ann = A.create(s => said.push([t, s]), () => t, (fn, ms) => timers.push({ at: t + ms, fn }));
function advance(to) { while (true) { timers.sort((a, b) => a.at - b.at); const n = timers.find(x => x.at <= to); if (!n) break; timers.splice(timers.indexOf(n), 1); t = n.at; n.fn(); } t = to; }
ann.push(['a', 'a', 'b', 'c']);           // 'a' twice in a row collapses
out.immediate = said.slice();
advance(500); out.at500 = said.length;
advance(1000); advance(2000); advance(3000);
out.spaced = said.slice();
ann.push(['c']); out.dupOfLastSpoken = said.length;   // identical to the last spoken: dropped
t = 10000; ann.push(['d']); out.later = said[said.length - 1];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class AnnounceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_runs_starting_and_finishing(self):
        self.assertEqual(self.o["start"], ["alpha: run started (swarm-example)"])
        self.assertEqual(self.o["finish"], ["alpha: run finished, status ok"])
        self.assertEqual(self.o["finishUnknown"], ["alpha: run finished, status unknown"])

    def test_unknown_is_never_announced_as_a_change(self):
        self.assertEqual(self.o["unknownIsNotAChange"], [[], []])
        self.assertEqual(self.o["nothing"], [[], [], []])

    def test_halting_resuming_and_the_executor(self):
        self.assertEqual(self.o["halt"], ["Realm halted: paused, haiku-disabled"])
        self.assertEqual(self.o["resume"], ["Realm resumed"])
        self.assertEqual(self.o["executor"], [["Executor went offline"], ["Executor is back"]])
        self.assertEqual(self.o["noExecutorField"], [])

    def test_command_results_but_not_queued_commands(self):
        self.assertEqual(self.o["command"], ["Command plan done: dry run wrote a plan"])

    def test_at_most_one_announcement_a_second_and_consecutive_duplicates_dropped(self):
        self.assertEqual(self.o["immediate"], [[0, "a"]])                       # 'a','a' collapsed; 'b' and 'c' wait
        self.assertEqual(self.o["at500"], 1)
        self.assertEqual(self.o["spaced"], [[0, "a"], [1000, "b"], [2000, "c"]])
        self.assertEqual(self.o["dupOfLastSpoken"], 3)
        self.assertEqual(self.o["later"], [10000, "d"])


if __name__ == "__main__":
    unittest.main()
