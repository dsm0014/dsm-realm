"""web/heartbeat.js under Node (spec 23): the elapsed-time words, the text the header shows before and after a change, and that it
updates a text node with a timer and never requests an animation frame. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const frames = [];
const timers = [];
const el = { textContent: '' };
const box = { Math, Date, String, Number, setInterval: (fn, ms) => { timers.push([fn, ms]); return timers.length; },
              requestAnimationFrame: (fn) => { frames.push(fn); return 1; } };
vm.createContext(box);
vm.runInContext(fs.readFileSync(WEB + '/heartbeat.js', 'utf8'), box);
const H = vm.runInContext('Heartbeat', box);
const out = {};
out.words = [H.ago(0), H.ago(59999), H.ago(60000), H.ago(252000), H.ago(3600000), H.ago(7380000), H.ago(-5), H.ago(undefined)];
let changed = null;
let now = 1000000;
H.start(el, () => changed, () => now);
out.before = el.textContent;
changed = 1000000 - 252000;
timers[0][0]();
out.after = el.textContent;
now += 1000; changed = now - 1000; timers[0][0]();
out.later = el.textContent;
out.intervalMs = timers[0][1];
out.frames = frames.length;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class HeartbeatTest(unittest.TestCase):
    def setUp(self):
        proc = subprocess.run(["node", "-e", DRIVER, "--", WEB], capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.out = json.loads(proc.stdout.strip().splitlines()[-1])

    def test_elapsed_words(self):
        self.assertEqual(self.out["words"], ["0 s", "59 s", "1 min 0 s", "4 min 12 s", "1 h 0 min", "2 h 3 min", "0 s", "0 s"])

    def test_text_before_and_after_change(self):
        self.assertEqual(self.out["before"], "waiting for the first snapshot")
        self.assertEqual(self.out["after"], "unchanged for 4 min 12 s")
        self.assertEqual(self.out["later"], "unchanged for 1 s")

    def test_timer_not_animation_frames(self):
        self.assertEqual(self.out["intervalMs"], 1000)
        self.assertEqual(self.out["frames"], 0)


if __name__ == "__main__":
    unittest.main()
