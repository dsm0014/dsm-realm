"""web/effects.js under Node (spec 09): which effects a change of snapshot starts, none for the first snapshot, none while halted
except the bell, at most 8 alive (oldest dropped), expiry, where an effect plays, and drawing with and without the atlas.
Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const calls = [];
const box = { Math, String, Array, Object, Number, isFinite, Infinity };
box.atlas = { ready: true, drawH: (c, id, f, x, y, h) => { calls.push(['sprite', id, f, Math.round(x), Math.round(y), h]); return true; } };
vm.createContext(box);
for (const f of ['format.js', 'layout.js', 'metrics.js', 'effects.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const E = vm.runInContext('Effects', box);
const run = (steps) => ({ task: 't', steps });
const st = (id, state) => ({ id, state, deps: [] });
const repo = (running, recent, name) => ({ repo: name || 'a/alpha', running, recent: recent || [] });
const w = (repos, g) => ({ global: Object.assign({ paused: false, kill_switches: [] }, g || {}), repos });
const out = {};
out.passed = E.diff(w([repo(run([st('s1', 'running'), st('s2', 'queued')]))]), w([repo(run([st('s1', 'passed'), st('s2', 'running')]))]));
out.alreadyPassed = E.diff(w([repo(run([st('s1', 'passed')]))]), w([repo(run([st('s1', 'passed')]))]));
out.newStepPassed = E.diff(w([repo(run([st('s1', 'running')]))]), w([repo(run([st('s1', 'passed'), st('s9', 'passed')]))])).map(e => e.step);   // s9 was not in the previous snapshot
out.threeMax = E.diff(w([repo(run(['a','b','c','d','e'].map(i => st(i, 'running'))))]), w([repo(run(['a','b','c','d','e'].map(i => st(i, 'passed'))))])).length;
out.endOk = E.diff(w([repo(run([]))]), w([repo(null, [{ status: 'ok' }])]));
out.endFailed = E.diff(w([repo(run([]))]), w([repo(null, [{ status: 'failed' }])]));
out.endCapped = E.diff(w([repo(run([]))]), w([repo(null, [{ status: 'capped' }])]));
out.endUnknown = E.diff(w([repo(run([]))]), w([repo(null, [])]));
out.firstSnapshot = [E.diff(null, w([])), E.diff(w([]), null)];
out.bell = [E.diff(w([]), w([], { paused: true })), E.diff(w([]), w([], { kill_switches: ['haiku-disabled'] })), E.diff(w([], { paused: true }), w([], { paused: true }))];
out.haltedNoEffects = E.diff(w([repo(run([st('s1', 'running')]))]), w([repo(run([st('s1', 'passed')]))], { paused: true })).map(e => e.kind);
out.unknownIsNotAnEffect = [E.diff(w([repo(null)]), w([repo(undefined)])), E.diff(w([repo(undefined)]), w([repo(run([st('s1', 'passed')]))]))];
// the manager
const m = E.create();
m.add(Array.from({ length: 11 }, (_, i) => ({ kind: 'sparkle', repo: 'a/alpha', step: String(i) })), 1000);
out.cap = m.active(1000).map(e => e.step);
out.alive = [m.active(1599).length, m.active(1600).length];
m.add([{ kind: 'bell', repo: null, step: null }], 2000);
out.bell5s = [m.active(6999).length, m.active(7000).length];
// where an effect plays
const ring = [{ rep: { repo: 'a/alpha', running: run([st('s1', 'running'), { id: 's2', state: 'queued', deps: ['s1'] }]) }, x: 100, y: 50, s: 2 }];
out.at = [E.locate({ kind: 'sparkle', repo: 'a/alpha', step: 's2' }, ring), E.locate({ kind: 'fail_puff', repo: 'a/alpha', step: null }, ring), E.locate({ kind: 'bell' }, ring), E.locate({ kind: 'sparkle', repo: 'x/hamlet', step: null }, ring)];
// drawing
E.draw({}, 0, ring, [{ kind: 'sparkle', repo: 'a/alpha', step: null, at: 0 }, { kind: 'fail_puff', repo: 'nowhere', step: null, at: 0 }, { kind: 'bell', repo: null, step: null, at: 0 }], false);
out.sprites = calls.map(c => [c[1], c[2]]);
calls.length = 0; E.draw({}, 0, ring, [{ kind: 'sparkle', repo: 'a/alpha', step: null, at: 0 }], true); out.stillPhase = calls[0][2];   // a still draw uses a fixed phase
// no atlas: a plain drawing, no crash
box.atlas.ready = false;
const ops = []; const ctx = new Proxy({}, { get: (t, k) => (...a) => { ops.push(k); }, set: () => true });
E.draw(ctx, 100, ring, [{ kind: 'sparkle', repo: 'a/alpha', step: null, at: 0 }, { kind: 'fail_puff', repo: 'a/alpha', step: null, at: 0 }, { kind: 'bell', repo: null, step: null, at: 0 }], false);
out.fallback = { arcs: ops.filter(o => o === 'arc').length, balanced: ops.filter(o => o === 'save').length === ops.filter(o => o === 'restore').length };
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class EffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_a_step_that_turns_passed_sparkles_once_and_only_when_it_was_in_the_previous_snapshot(self):
        o = self.o
        self.assertEqual(o["passed"], [{"kind": "sparkle", "repo": "a/alpha", "step": "s1"}])
        self.assertEqual(o["alreadyPassed"], [])
        self.assertEqual(o["newStepPassed"], ["s1"])
        self.assertEqual(o["threeMax"], 3)

    def test_a_run_that_ends_sparkles_when_ok_and_puffs_when_failed_or_capped(self):
        o = self.o
        self.assertEqual(o["endOk"], [{"kind": "sparkle", "repo": "a/alpha", "step": None}])
        self.assertEqual([e[0]["kind"] for e in (o["endFailed"], o["endCapped"])], ["fail_puff", "fail_puff"])
        self.assertEqual(o["endUnknown"][0]["kind"], "sparkle")

    def test_no_effects_for_the_first_snapshot_or_for_unknown_values(self):
        self.assertEqual(self.o["firstSnapshot"], [[], []])
        self.assertEqual(self.o["unknownIsNotAnEffect"], [[], []])

    def test_the_bell_rings_once_when_the_realm_becomes_halted_and_nothing_else_plays_then(self):
        b = self.o["bell"]
        self.assertEqual([x[0]["kind"] for x in b[:2]], ["bell", "bell"])
        self.assertEqual(b[2], [])
        self.assertEqual(self.o["haltedNoEffects"], ["bell"])                  # a step passing in the same snapshot that halts the realm gets no sparkle

    def test_at_most_eight_effects_the_oldest_dropped_and_each_expires(self):
        o = self.o
        self.assertEqual(o["cap"], ["3", "4", "5", "6", "7", "8", "9", "10"])
        self.assertEqual(o["alive"], [8, 0])                                  # 600 ms
        self.assertEqual(o["bell5s"], [1, 0])                                 # the bell lasts 5 s

    def test_effects_play_at_the_note_or_the_village_or_the_bell_and_not_for_hamlets(self):
        a = self.o["at"]
        self.assertEqual(a[2], {"x": 976, "y": 30, "s": 1})
        self.assertEqual(a[1], {"x": 100 + 100 * 2, "y": 50 + 22 * 2, "s": 2})   # the village's top centre, scaled
        self.assertGreater(a[0]["x"], 100)
        self.assertIsNone(a[3])

    def test_drawing_uses_the_sprites_with_a_fixed_phase_when_still_and_has_a_plain_fallback(self):
        o = self.o
        self.assertEqual([s[0] for s in o["sprites"]], ["sparkle", "bell_waves"])    # the effect for an unknown village draws nothing
        self.assertEqual(o["stillPhase"], 2)
        self.assertEqual(o["fallback"]["arcs"], 3)
        self.assertTrue(o["fallback"]["balanced"])


if __name__ == "__main__":
    unittest.main()
