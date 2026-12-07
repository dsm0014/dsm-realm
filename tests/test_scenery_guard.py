"""Spec 13: an exception thrown by scenery code is contained (logged, canvas state restored) and does not stop the caller. Needs node."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const logs = [];
const box = { Math, String, Array, Object, Number, isFinite, Infinity, console: { error: (...a) => logs.push(a[0]) } };
box.art = { COL: {}, rr() {}, text() {} };
vm.createContext(box);
for (const f of ['metrics.js', 'scenery.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
let saves = 0, restores = 0;
const ctx = new Proxy({ save() { saves++; }, restore() { restores++; } }, { get(t, k) { if (k in t) return t[k]; throw new Error('boom ' + String(k)); }, set() { throw new Error('boom set'); } });
const art = box.art;
const results = {};
for (const name of ['background', 'ground', 'road', 'drawProps']) {
  try { art[name](ctx, 0, 0, 10, 10, false); results[name] = 'returned'; } catch (e) { results[name] = 'threw'; }
}
console.log(JSON.stringify({ results, saves, restores, logged: logs.length }));
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class SceneryGuardTests(unittest.TestCase):
    def test_a_throwing_canvas_does_not_escape_and_state_is_restored(self):
        out = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(set(got["results"].values()), {"returned"}, got)
        self.assertGreaterEqual(got["restores"], 4)   # each guarded call restores the state it saved (an inner save lost to a throw cannot be undone)
        self.assertGreaterEqual(got["logged"], 1)


if __name__ == "__main__":
    unittest.main()
