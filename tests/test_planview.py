"""web/planview.js under Node (spec 10): which plan is offered, ghosted steps carry no state, and when a shown plan ends.
Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const WEB = process.argv[process.argv.length - 1];
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
const P = (await imp('planview.js')).PlanView;
const plan = (n) => ({ task: 't', steps: Array.from({ length: n }, (_, i) => ({ id: 's' + i, title: 'T' + i, tag: i ? 'hard' : 'normal', deps: i ? ['s' + (i - 1)] : [] })) });
const cmd = (id, repo, o) => Object.assign({ id, verb: 'plan', repo, state: 'done', plan: plan(2) }, o || {});
const w = (rows) => ({ commands: { recent: rows } });
const out = {};
out.latest = [
  P.latest(w([cmd('a', 'r/x'), cmd('b', 'r/x', { plan: plan(3) })]), 'r/x').id,                                   // the newest wins
  P.latest(w([cmd('a', 'r/x'), cmd('b', 'r/y')]), 'r/x').id,                                                      // only that repo
  P.latest(w([cmd('a', 'r/x', { state: 'running' })]), 'r/x'),                                                    // not finished
  P.latest(w([cmd('a', 'r/x', { verb: 'run' })]), 'r/x'),                                                         // not a plan command
  P.latest(w([cmd('a', 'r/x', { plan: undefined })]), 'r/x'),                                                     // no plan carried
  P.latest(w([cmd('a', 'r/x', { plan: { steps: [] } })]), 'r/x'),                                                 // an empty plan is nothing to show
  P.latest(w([cmd('a', 'r/x', { plan: { steps: 'x' } })]), 'r/x'),
  P.latest(null, 'r/x'), P.latest({}, 'r/x'), P.latest({ commands: {} }, 'r/x'), P.latest(w([null, 5, 'x']), 'r/x'),
  P.latest(w([cmd('old', 'r/x'), cmd('new', 'r/x', { state: 'failed' })]), 'r/x').id                                // a later failed dry run does not hide an earlier plan
];
out.steps = P.steps(plan(2));
out.noState = P.steps(plan(5)).every(s => s.state === null);
out.stepsOfNothing = [P.steps(null), P.steps({}), P.steps({ steps: [] })];
const shown = { repo: 'r/x', plan: plan(1), at: 1000 };
out.active = [
  P.active(shown, { repo: 'r/x', running: null }, 1000),
  P.active(shown, { repo: 'r/x', running: null }, 1000 + 599999),
  P.active(shown, { repo: 'r/x', running: null }, 1000 + 600000),                        // ten minutes: gone
  P.active(shown, { repo: 'r/x', running: { task: 't' } }, 2000),                        // a run started: gone
  P.active(shown, { repo: 'r/x', running: undefined }, 2000),                            // unknown run state: still shown
  P.active(shown, { repo: 'r/y', running: null }, 2000),                                 // another repo
  P.active(shown, null, 2000), P.active(null, { repo: 'r/x', running: null }, 2000)
];
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class PlanViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_the_newest_finished_plan_of_that_repository_with_steps_is_offered(self):
        self.assertEqual(self.o["latest"], ["b", "a", None, None, None, None, None, None, None, None, None, "old"])

    def test_ghosted_steps_never_have_a_state(self):
        self.assertTrue(self.o["noState"])
        self.assertEqual(self.o["steps"][1], {"id": "s1", "title": "T1", "tag": "hard", "worker": "haiku", "deps": ["s0"], "state": None})
        self.assertEqual(self.o["stepsOfNothing"], [[], [], []])

    def test_a_shown_plan_ends_after_ten_minutes_or_when_a_run_starts_and_only_applies_to_its_repository(self):
        self.assertEqual(self.o["active"], [True, True, False, False, True, False, False, False])


if __name__ == "__main__":
    unittest.main()
