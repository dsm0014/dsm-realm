"""web/replay.js under Node (spec 11): step states at a time reproduced from the finish times. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const box = { Math, Array, Object, Number, isFinite }; vm.createContext(box);
vm.runInContext(fs.readFileSync(process.argv[process.argv.length - 1] + '/replay.js', 'utf8'), box);
const R = vm.runInContext('Replay', box);
const step = (id, deps, t, worker) => ({ id, title: 'T' + id, tag: 'normal', worker: worker || 'chat', deps, finished_ts: t });
const detail = { run_id: 'r1', start: 100, end: 400, audit: { task: 'swarm-example', dry_run: false }, steps: [step('a', [], 150), step('b', ['a'], 250), step('c', ['a'], 300), step('d', ['b', 'c'], null)] };
const at = (t) => R.runningAt(detail, t).steps.map(s => s.id + ':' + s.state).join(' ');
const out = {};
out.states = [100, 149, 150, 249, 250, 299, 300, 400, 99999, -5, null, undefined, NaN].map(at);
out.run = R.runningAt(detail, 200); out.runKeys = Object.keys(out.run);
out.ticks = R.ticks(detail);
out.dupTicks = R.ticks({ steps: [step('a', [], 5), step('b', [], 5), step('c', [], 3), step('d', [], null)] });
out.clamp = [R.clamp(detail, 50), R.clamp(detail, 500), R.clamp(detail, 250), R.clamp({}, 5), R.clamp({ start: 10, end: 5 }, 7), R.clamp(null, null)];
out.noDetail = [R.runningAt(null, 1), R.runningAt({}, 1), R.runningAt({ steps: [] }, 1), R.ticks(null)];
out.explicitTask = R.runningAt(detail, 100, 'other-task').task;
out.noAudit = R.runningAt({ run_id: 'x', start: 0, end: 1, steps: [step('a', [], null)] }, 0).task;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_steps_are_passed_after_their_finish_time_running_when_ready_and_queued_otherwise(self):
        s = self.o["states"]
        self.assertEqual(s[0], "a:running b:queued c:queued d:queued")        # at the start the roots are running
        self.assertEqual(s[1], "a:running b:queued c:queued d:queued")
        self.assertEqual(s[2], "a:passed b:running c:running d:queued")       # the moment a step finishes it is passed, and its dependants start
        self.assertEqual(s[4], "a:passed b:passed c:running d:queued")
        self.assertEqual(s[6], "a:passed b:passed c:passed d:running")
        self.assertEqual(s[7], "a:passed b:passed c:passed d:running")        # d never finished (no time): still running at the end

    def test_times_outside_the_run_or_missing_are_clamped_not_errors(self):
        s = self.o["states"]
        self.assertEqual(s[8], s[7])                                           # far past the end
        self.assertEqual(s[9], s[0])                                           # before the start
        self.assertEqual(s[10:], [s[0]] * 3)                                   # null, undefined, NaN: the start
        self.assertEqual(self.o["clamp"], [100, 400, 250, 0, 10, 0])

    def test_the_result_is_a_running_object_the_village_can_draw(self):
        r = self.o["run"]
        self.assertEqual(sorted(self.o["runKeys"]), ["dry_run", "run_id", "started_ts", "steps", "task"])
        self.assertEqual((r["task"], r["run_id"], r["started_ts"], r["dry_run"]), ("swarm-example", "r1", 100, False))
        self.assertEqual(r["steps"][1], {"id": "b", "title": "Tb", "tag": "normal", "worker": "chat", "state": "running", "deps": ["a"]})
        self.assertEqual(self.o["explicitTask"], "other-task")
        self.assertIsNone(self.o["noAudit"])

    def test_scrubber_ticks_are_the_sorted_distinct_finish_times(self):
        self.assertEqual(self.o["ticks"], [150, 250, 300])
        self.assertEqual(self.o["dupTicks"], [3, 5])

    def test_a_run_without_detail_gives_null_not_an_error(self):
        self.assertEqual(self.o["noDetail"], [None, None, None, []])


if __name__ == "__main__":
    unittest.main()
