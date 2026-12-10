"""Spec 11: a replay never sends a command and leaves the other villages live. Under Node: with a replay open, Health.block (the check the
page's send() makes before any request) refuses with the replay reason even when every other condition would allow a command, and
World.repos shows the past run only on the replayed village. The page-level path (the Pause and Stop handlers send nothing while a replay
is open, the banner is shown) is walked in real Chrome by `tools/walk_check.py` (`make a11y`). Needs node."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
DRIVER = r"""
const WEB = process.argv[process.argv.length - 1];
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
const Health = (await imp('health.js')).Health, World = await imp('world.js');
const world = { version: 1, ts: 1, global: {}, repos: [
  { repo: 'demo/a', allowed: true, running: { task: 'live-a', steps: [], dry_run: false } },
  { repo: 'demo/b', allowed: true, running: { task: 'live-b', steps: [], dry_run: false } },
  { repo: 'demo/c', allowed: true, running: null } ] };
const detail = { run_id: 'r1', start: 100, end: 400, audit: { task: 'past-task' }, steps: [{ id: 's', title: 'S', tag: 'normal', worker: 'chat', deps: [], finished_ts: 200 }] };
const ready = { demo: false, world, sessionKnown: true, commandsEnabled: true, token: 't' };
const out = {};
out.liveBlock = Health.block(Object.assign({}, ready, { replay: null }));
out.replayBlock = Health.block(Object.assign({}, ready, { replay: { repo: 'demo/a', detail, t: 150 } }));
const state = Object.assign({}, ready, { replay: { repo: 'demo/a', detail, t: 150 } });
const list = World.repos(state);
out.tasks = list.map(r => r.running && r.running.task);
out.others = JSON.stringify(list.slice(1)) === JSON.stringify(world.repos.slice(1));
out.found = World.findRepo(state, 'demo/b').running.task;
out.busy = World.anyBusy(state);
out.worldUntouched = world.repos[0].running.task;
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ReplayBlocksCommandsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_with_everything_else_ready_a_replay_still_blocks_commands(self):
        self.assertEqual(self.o["liveBlock"], "")
        self.assertEqual(self.o["replayBlock"], "Replay is not live: close it to send commands.")

    def test_only_the_replayed_village_shows_the_past_run_the_others_stay_live(self):
        self.assertEqual(self.o["tasks"], ["past-task", "live-b", None])
        self.assertTrue(self.o["others"])
        self.assertEqual(self.o["found"], "live-b")
        self.assertTrue(self.o["busy"])
        self.assertEqual(self.o["worldUntouched"], "live-a")           # the snapshot itself is never changed by a replay


if __name__ == "__main__":
    unittest.main()
