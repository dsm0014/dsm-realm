"""Specs 09 and 23 under Node (no browser): the animation table (sprite id and frame for a fixed clock), no animation moves a hit region,
the ambient layer has no label and no region and changes the picture, the frame loop (hidden tab, reduced motion, still, halted, the
8 fps ambient clock, one redraw on return), the Motion toggle, the hand-off window and parcels. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")

DRIVER = r"""
const ROOT = process.argv[process.argv.length - 1], WEB = ROOT + '/web';
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
const fs = require('fs');
(async () => {
const out = {};
const calls = [];
const { atlas } = await imp('atlas.js');
let alpha = null;
const rec = (kind) => (c, id, f, ...r) => { calls.push([kind, id, f, c.globalAlpha]); return true; };
Object.assign(atlas, { ready: true, has: () => true, size: () => ({ w: 10, h: 10 }), frames: () => 4, drawH: rec('h'), rect: rec('r'), fit: rec('f'), draw: rec('d') });
const mk = () => new Proxy({ globalAlpha: 1 }, { get: (t, k) => (k in t ? t[k] : (...a) => {}), set: (t, k, v) => { t[k] = v; return true; } });
const { art } = await imp('art/core.js');
await imp('art/villagers.js'); await imp('art/stations.js'); await imp('art/icons.js'); await imp('art/terrain.js'); await imp('art/living.js');
const seen = (fn) => { calls.length = 0; fn(); return calls.map((c) => [c[1], c[2]]); };
const c = mk();
// ---- the animation table: sprite id and frame for a fixed clock t (ms)
out.farmer = seen(() => art.drawField(c, 0, 0, 26, 20, 'running', { animate: true, t: 140 * 5 })).filter((x) => x[0] === 'farmer_work');
out.farmerStill = seen(() => art.drawField(c, 0, 0, 26, 20, 'running', { animate: false, t: 0 })).filter((x) => x[0] === 'farmer_sit' || x[0] === 'rester_sit');
out.cook = seen(() => art.drawCookpot(c, 10, 10, 'running', { animate: true, t: 681 }));
out.cookIdle = seen(() => art.drawCookpot(c, 10, 10, 'queued', { animate: true, t: 681 })).filter((x) => x[0].startsWith('cookpot'));
out.fisher = seen(() => art.drawPond(c, 0, 0, 38, 16, 'running', { animate: true, t: 2250 }));
out.crierRing = seen(() => art.drawVillager(c, 'crier', 5, 5, 160 * 6, 'bell'));
out.crierIdle = seen(() => art.drawVillager(c, 'crier', 5, 5, 1500, 'stand'));
out.crierStill = seen(() => art.drawVillager(c, 'crier', 5, 5, 0, 'stand'));
out.restDrink = seen(() => art.drawVillager(c, 'idle', 5, 5, 2700, 'stand'));
out.restSit = seen(() => art.drawVillager(c, 'idle', 5, 5, 2700, 'sit'));
out.wheel = [art.wheelAngle(0, 2), art.wheelAngle(1000, 0), art.wheelAngle(600 * Math.PI, 2)];
out.millFrame = seen(() => art.drawMill(c, 0, 0, { inUse: 1, cap: 2, angle: art.wheelAngle(600 * Math.PI, 1) })).filter((x) => x[0] === 'mill_wheel');
const glow = (t) => { calls.length = 0; art.drawBoard(c, 0, 0, 80, 42, { title: 'q', idle: false, nodes: [{ x: 10, y: 10, state: 'running' }], edges: [], animate: !!t, t }); return calls.filter((x) => x[1] === 'run_glow').map((x) => x[3]); };
out.glow = [glow(0)[0], glow(500)[0], glow(500 + 2 * Math.PI * 250)[0]];
// ---- the ambient layer: nothing at t = 0, no text, and a different picture each 125 ms
const ops = [];
const rc = new Proxy({}, { get: (t, k) => (...a) => { ops.push(k + ':' + a.map((v) => (typeof v === 'number' ? v.toFixed(2) : v)).join(',')); }, set: (t, k, v) => { ops.push('set:' + k + '=' + v); return true; } });
art.drawAmbient(rc, 0, 1000, 700); out.ambientStill = ops.length; ops.length = 0;
const frames = []; for (let t = 1000; t <= 4000; t += 125) { ops.length = 0; art.drawAmbient(rc, t, 1000, 700); frames.push(ops.join('|')); out.ambientText = (out.ambientText || 0) + ops.filter((o) => /^(fillText|strokeText)/.test(o)).length; }
out.ambientChanges = frames.filter((f, i) => i && f !== frames[i - 1]).length; out.ambientFrames = frames.length;
out.ambientArity = art.drawAmbient.length;
// ---- hit regions do not move with the clock
const { Village } = await imp('village.js');
const { Layout } = await imp('layout.js');
const worlds = {};
for (const n of ['running', 'idle', 'halted', 'living', 'many']) worlds[n] = JSON.parse(fs.readFileSync(ROOT + '/tests/fixtures/' + n + '.json', 'utf8'));
const regsAt = (rep, t, halted) => { const r = []; const T = { ox: 0, oy: 0, s: 1, reg: (x, y, w, h, tip, click, focus) => r.push([x, y, w, h, tip, !!click, !!focus]) }; Village.draw(mk(), T, rep, t, halted, false); return JSON.stringify(r); };
out.regionsStable = {};
for (const useAtlas of [false, true]) {
  atlas.ready = useAtlas;
  for (const [n, w] of Object.entries(worlds)) for (const rep of w.repos.slice(0, 6)) {
    const halted = w.global.paused === true || w.global.kill_switches.length > 0;
    const base = regsAt(rep, 0, halted);
    out.regionsStable[n + ':' + rep.repo + ':' + useAtlas] = [1, 137, 4321, 99999].every((t) => regsAt(rep, t, halted) === base);
  }
}
atlas.ready = true;
out.layoutStable = JSON.stringify(Layout.layoutMap(worlds.many.repos)) === JSON.stringify(Layout.layoutMap(worlds.many.repos));
// ---- parcels in the village: a hit region with a tooltip, only for an open pull request
const parcelRegs = (rep) => { const r = []; const T = { ox: 0, oy: 0, s: 1, reg: (x, y, w, h, tip, click, focus) => r.push({ x, y, w, h, tip, click: !!click, focus: !!focus }) }; Village.draw(mk(), T, rep, 0, false, false); return r.filter((q) => /^Parcel/.test(q.tip)); };
const lv = worlds.living.repos;
out.parcel = { open: parcelRegs(lv[0]), merged: parcelRegs(lv[1]), none: parcelRegs(Object.assign({}, lv[0], { pr: null })), absent: parcelRegs(Object.assign({}, lv[0], { pr: undefined })),
  unknown: parcelRegs(Object.assign({}, lv[0], { pr: { state: null, url: null, number: null, ts: 1 } })), http: parcelRegs(Object.assign({}, lv[0], { pr: { state: 'open', url: 'http://x/pull/1' } })) };
// ---- hand-off marks: only within 2 minutes
const { Living } = await imp('living.js');
const NOW = 1790000000, ev = (ago, from, to) => ({ from: from || 'a', to: to || 'b', ts: NOW - ago });
const hw = (list) => ({ ts: NOW, global: { handoffs: list } });
out.handoff = { fresh: Living.handoffs(hw([ev(30)]), NOW).length, edge: Living.handoffs(hw([ev(120)]), NOW).length, old: Living.handoffs(hw([ev(121)]), NOW).length,
  future: Living.handoffs(hw([ev(-5)]), NOW).length, none: Living.handoffs(hw([]), NOW).length, missing: Living.handoffs({ global: {} }, NOW).length, nullWorld: Living.handoffs(null, NOW).length,
  mixed: Living.handoffs(hw([ev(500), ev(10, 'c', 'd'), ev(11, 'c', 'd')]), NOW), junk: Living.handoffs(hw([null, { from: 'a' }, { from: 'a', to: 'b', ts: 'x' }, { from: '', to: 'b', ts: NOW }]), NOW).length,
  aged: [Living.handoffs(hw([ev(100)]), Living.nowOf(hw([]), 0, 0)).length, Living.handoffs(hw([ev(100)]), Living.nowOf(hw([]), 0, 19000)).length, Living.handoffs(hw([ev(100)]), Living.nowOf(hw([]), 0, 21000)).length] };
const ring = ['a', 'b', 'c'].map((n, i) => ({ rep: { repo: n }, cx: 100 + i * 100, cy: 100 }));
const ms = Living.marks([{ from: 'a', to: 'b' }, { from: 'a', to: 'zzz' }], ring, { x: 200, y: 300 });
out.marks = { n: ms.length, still: Living.point(ms[0], 0), moving: [Living.point(ms[0], 1), Living.point(ms[0], 1500)] };
out.lc = { world: Living.sentence([{ from: 'a', to: 'b' }]), none: Living.sentence([]) };
// ---- the Motion toggle
const { createMotion } = await imp('motion.js');
const changes = []; const m = createMotion(true, (v) => changes.push(v));
const m1 = [m.reduced()]; m.toggle(); m1.push(m.reduced()); m.setPreference(false); m1.push(m.reduced()); m.toggle(); m1.push(m.reduced()); m.setPreference(true); m1.push(m.reduced());
out.motion = { seq: m1, changes };
const m2 = createMotion(false, null); m2.toggle(); out.motionOff = [m2.reduced(), (m2.setPreference(true), m2.reduced()), (m2.toggle(), m2.reduced())];
// ---- the frame loop with fakes
const { createLoop } = await imp('loop.js');
function rig(opts) {
  const o = Object.assign({ hidden: false, reduced: false, still: false, halted: false, animating: false }, opts), r = { raf: 0, painted: [], redraws: 0, cancelled: 0, listeners: {}, timers: new Map(), nextId: 1, queued: [] };
  const doc = { get hidden() { return o.hidden; }, addEventListener: (n, f) => { r.listeners[n] = f; } };
  r.loop = createLoop({ doc, raf: (f) => { r.raf++; r.queued.push(f); return r.nextId++; }, caf: () => { r.cancelled++; r.queued.length = 0; }, every: (f, ms) => { const id = r.nextId++; r.timers.set(id, { f, ms }); return id; }, clear: (id) => r.timers.delete(id),
    paint: (t) => r.painted.push(t), redraw: () => r.redraws++, reduced: () => o.reduced, still: () => o.still, halted: () => o.halted, animating: () => o.animating });
  r.o = o;
  r.advance = (ms) => { for (let t = 0; t < ms; t += 125) { r.timers.forEach((x) => x.f()); const q = r.queued.splice(0); q.forEach((f) => f(t)); } };
  r.loop.start();
  return r;
}
const a = rig({}); a.advance(10000); out.idle = { raf: a.raf, painted: a.painted.length, timers: a.timers.size, ms: [...a.timers.values()][0].ms };
const h = rig({ hidden: true }); h.advance(10000); out.hiddenFromStart = { raf: h.raf, timers: h.timers.size };
const v = rig({}); v.advance(1000); const before = v.raf; v.o.hidden = true; v.queued.length && 0; v.listeners = v.listeners; v.loop.onVisibility(); v.advance(10000); const during = v.raf - before;
v.o.hidden = false; v.loop.onVisibility(); const back = { redraws: v.redraws, timers: v.timers.size, raf: v.raf - before - during }; v.advance(1000);
out.visibility = { during, back, cancelled: v.cancelled, timersWhileHidden: 0, rafAfter: v.raf - before };
const pend = rig({ animating: true }); pend.loop.schedule(); const pendBefore = pend.loop.pending(); pend.o.hidden = true; pend.loop.onVisibility(); out.pendingCancelled = [pendBefore, pend.loop.pending(), pend.cancelled];
const hf = rig({ hidden: false }); hf.loop.schedule(); hf.o.hidden = true; hf.queued.splice(0).forEach((f) => f(5)); out.hiddenFrameDrops = hf.painted.length;
for (const k of ['reduced', 'still', 'halted']) { const x = rig({ [k]: true, animating: k !== 'halted' }); if (k !== 'halted') x.loop.schedule(); x.advance(10000); out['no_frames_' + k] = x.raf; }
const an = rig({ animating: true }); an.loop.schedule(); an.advance(1000); out.animating = an.raf;
const lis = rig({}); out.listener = typeof lis.listeners.visibilitychange;
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class MotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, ROOT], capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    # ---- spec 09: the animation table
    def test_farmer_cook_fisher_frames_come_from_the_clock(self):
        o = self.o
        self.assertEqual(o["farmer"], [["farmer_work", 1]])                 # 700 ms at 140 ms a frame: frame 5 of 4
        self.assertEqual(o["farmerStill"], [])                              # still: no working farmer
        self.assertIn(["cook_stir", 1], o["cook"])                           # 681 ms at 130 ms: 5 % 4
        self.assertIn(["cookpot_running", 1], o["cook"])                     # 681 ms at 170 ms: 4 % 3
        self.assertEqual([x for x in o["cookIdle"]], [["cookpot_queued", 1]])   # a queued pot is not animated
        self.assertIn(["fisher_reel", 1], o["fisher"])                       # 2250 ms at 450 ms: 5 % 2
        self.assertIn(["pond", 0], o["fisher"])                              # 2250 ms at 900 ms: 2 % 2

    def test_crier_resters_wheel_and_glow(self):
        o = self.o
        self.assertEqual(o["crierRing"], [["crier_ring", 2]])               # 960 ms at 160 ms: 6 % 4
        self.assertEqual(o["crierIdle"], [["crier_idle", 1]])               # 1500 ms at 500 ms: 3 % 2
        self.assertEqual(o["crierStill"], [["crier_idle", 0]])
        self.assertEqual(o["restDrink"], [["rester_drink", 1]])             # 2700 ms at 900 ms: 3 % 2
        self.assertEqual(o["restSit"], [["rester_sit", 1]])                 # 2700 ms at 700 ms: 3 % 2 (a sitting rester, halted draws t = 0)
        self.assertEqual(o["wheel"][:2], [0, 0])                            # still, or no slot in use: the wheel does not turn
        self.assertAlmostEqual(o["wheel"][2], 3.14159265, 5)
        self.assertEqual(o["millFrame"], [["mill_wheel", 2]])               # half a turn of four frames
        g = o["glow"]
        self.assertEqual(g[0], 0.8)                                         # still: a steady ring
        self.assertNotEqual(g[1], 0.8)
        self.assertAlmostEqual(g[1], 0.65 + 0.35 * __import__('math').sin(2), 5)   # the pulse follows the clock
        self.assertAlmostEqual(g[2], g[1], 5)                                # and repeats every 2 pi * 250 ms

    def test_no_animation_moves_a_hit_region_or_the_layout(self):
        self.assertTrue(self.o["layoutStable"])
        bad = [k for k, ok in self.o["regionsStable"].items() if not ok]
        self.assertEqual(bad, [])
        self.assertGreater(len(self.o["regionsStable"]), 30)

    # ---- spec 23: ambient motion
    def test_ambient_motion_changes_the_picture_and_has_no_label_region_or_still_draw(self):
        o = self.o
        self.assertEqual(o["ambientStill"], 0)                              # t = 0 (still, reduced, halted): nothing
        self.assertEqual(o["ambientText"], 0)                               # no label
        self.assertEqual(o["ambientArity"], 4)                              # (ctx, t, w, h): it is given no region maker, so it cannot add a hit region or tooltip
        self.assertGreaterEqual(o["ambientChanges"], 2 * 8)                 # 8 fps: at least two changes in any 3 s (here every step of 125 ms changes)
        self.assertEqual(o["ambientFrames"], 25)

    def test_a_parcel_has_a_tooltip_and_a_hit_region_only_for_an_open_pull_request(self):
        p = self.o["parcel"]
        self.assertEqual(len(p["open"]), 1)
        r = p["open"][0]
        self.assertTrue(r["click"] and r["focus"] and r["w"] > 0 and r["h"] > 0)
        self.assertIn("https://github.com/demo/alpha/pull/7", r["tip"])
        for k in ("merged", "none", "absent", "unknown", "http"):
            self.assertEqual(p[k], [], k)

    def test_a_handoff_mark_only_for_a_handoff_in_the_last_two_minutes(self):
        h = self.o["handoff"]
        self.assertEqual((h["fresh"], h["edge"], h["old"], h["future"], h["none"], h["missing"], h["nullWorld"], h["junk"]), (1, 1, 0, 0, 0, 0, 0, 0))
        self.assertEqual(h["mixed"], [{"from": "c", "to": "d"}])           # the old one is dropped, the repeat counted once
        self.assertEqual(h["aged"], [1, 1, 0])                              # a page left open for 21 s ages a 100 s old hand-off out
        m = self.o["marks"]
        self.assertEqual(m["n"], 1)                                          # the pair with an unknown village has no mark
        self.assertAlmostEqual(m["still"]["x"], 194.72, 1)                  # still: the middle of the lane a (100,100) - hub (200,300) - b (200,100), 211.8 of 423.6 long
        self.assertAlmostEqual(m["still"]["y"], 289.44, 1)
        self.assertNotEqual(m["moving"][0], m["moving"][1])
        self.assertIn("a to b", self.o["lc"]["world"])
        self.assertEqual(self.o["lc"]["none"], "")

    # ---- spec 09: reduced motion and the Motion toggle
    def test_the_motion_toggle_overrides_the_preference(self):
        m = self.o["motion"]
        self.assertEqual(m["seq"][0], True)       # the preference says reduced
        self.assertEqual(m["seq"][1], False)      # the toggle turns motion on over it
        self.assertEqual(m["seq"][2], False)      # a changed preference does not undo the override
        self.assertEqual(m["seq"][3], True)       # toggled again: motion off
        self.assertEqual(self.o["motionOff"], [True, True, False])   # off by the toggle stays off when the preference changes; toggled again: on

    # ---- specs 09, 20, 23: the frame loop with a fake document
    def test_an_idle_visible_page_requests_at_most_eight_frames_a_second(self):
        i = self.o["idle"]
        self.assertEqual(i["ms"], 125)
        self.assertEqual(i["raf"], 80)                                       # 10 s at 8 fps
        self.assertEqual(i["timers"], 1)

    def test_a_hidden_tab_requests_no_frames_and_returns_with_one_redraw(self):
        self.assertEqual(self.o["hiddenFromStart"], {"raf": 0, "timers": 0})
        v = self.o["visibility"]
        self.assertEqual(v["during"], 0)                                     # ten seconds hidden: not one frame request
        self.assertEqual(v["back"], {"redraws": 1, "timers": 1, "raf": 0})   # back: exactly one redraw, the ambient timer restarts, no extra frame
        self.assertGreater(v["rafAfter"], 0)                                 # and the ambient clock runs again
        self.assertEqual(self.o["pendingCancelled"], [True, False, 1])       # a frame already asked for is cancelled when the tab hides
        self.assertEqual(self.o["hiddenFrameDrops"], 0)                      # a frame that fires after hiding draws nothing

    def test_reduced_motion_a_still_view_and_a_halted_realm_request_no_frames(self):
        for k in ("reduced", "still", "halted"):
            self.assertEqual(self.o["no_frames_" + k], 0, k)
        self.assertGreater(self.o["animating"], 0)
        self.assertEqual(self.o["listener"], "function")


if __name__ == "__main__":
    unittest.main()
