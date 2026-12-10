"""Spec 08 (scenery and ground) and spec 07 (smoothing, fallbacks) under Node with stubs: the layout is seeded and identical on every run, no
decoration overlaps a hit region or another item, decoration has no tooltip or region, ?scenery=0 leaves the status picture unchanged,
and every scenery id exists in art/manifest.json. Skipped when node is not installed."""
import hashlib, json, os, re, shutil, subprocess, unittest

from tests.helpers import read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")

LAYOUT = r'''
const [WEB, kind] = process.argv.slice(-2);
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
const { SceneryLayout: S } = await imp('scenery-layout.js'), { Layout: L } = await imp('layout.js'), { Metrics: M } = await imp('metrics.js');
const out = {};
const demo = [{ repo: 'demo/alpha', allowed: true }, { repo: 'demo/beta', allowed: true }, { repo: 'demo/locked', allowed: false }];
const many = Array.from({ length: 20 }, (_, i) => ({ repo: 'org/repo-' + String(i).padStart(2, '0'), allowed: i % 7 !== 3 }));
const sets = { demo, many20: many };
for (let n = 1; n <= 30; n++) sets['n' + n] = Array.from({ length: n }, (_, i) => ({ repo: 'acme/service-' + i, allowed: i % 5 !== 4 }));
for (const [k, list] of Object.entries(sets)) {
  const lay = L.layoutMap(list), items = S.place(lay, M.MAP), bl = S.blockers(lay, M.MAP);
  out[k] = { items, rects: bl.rects, panels: lay.ring.map(v => [v.x, v.y, 200 * v.s, 150 * v.s]) };
}
out.hash = [S.hash('demo/alpha'), S.hash(''), S.hash('dsm0014/dsm-realm')];
out.rng = (() => { const r = S.rng(12345); return [r(), r(), r()]; })();
out.flips = S.flips('demo/alpha', 8);
out.aspect = S.ASPECT;
console.log(JSON.stringify(out));
})();
'''

PICTURE = r'''
const [WEB, mode] = process.argv.slice(-2);
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
const log = [];
function recorder() {
  return new Proxy({}, { get(t, k) {
    if (k === 'measureText') return () => ({ width: 5 });
    if (k === 'createRadialGradient' || k === 'createLinearGradient') return () => ({ addColorStop() {} });
    if (typeof k === 'symbol') return undefined;
    return (...a) => { log.push(k + JSON.stringify(a)); };
  }, set(t, k, v) { log.push('set ' + String(k) + JSON.stringify(v)); return true; } });
}
(async () => {
const calls = [];
const { atlas } = await imp('atlas.js'), { art } = await imp('art/core.js');
const present = mode !== 'noatlas' && mode !== 'noatlas-ground';
const rec = (name) => (c, id, ...r) => { calls.push(id); log.push('atlas ' + name + ' ' + id + JSON.stringify(r)); return true; };
Object.assign(atlas, { ready: present, has: () => present, size: () => ({ w: 40, h: 10 }), draw: rec('draw'), drawH: rec('drawH'), fit: rec('fit'), rect: rec('rect'), tile: rec('tile') });
for (const f of ['villagers', 'stations', 'icons', 'terrain']) await imp('art/' + f + '.js');
const withGround = mode === 'on' || mode === 'off' || mode === 'noatlas-ground';
if (withGround) await imp('art/ground.js');
if (mode === 'off') art.scenery.on = false;
const { Village } = await imp('village.js'), { Layout } = await imp('layout.js'), { Metrics } = await imp('metrics.js');
const c = recorder(), regs = [];
const T = { ox: 0, oy: 0, s: 1, reg: (x, y, w, h, tip) => regs.push([x, y, w, h, tip]) };
const reps = [{ repo: 'o/a', allowed: true, running: null, maintainer: { mode: 'observe', last_status: 'ok' }, recent: [{ status: 'ok' }], last: null },
  { repo: 'o/b', allowed: true, running: { task: 't', steps: [{ id: 's1', worker: 'chat', state: 'running' }, { id: 's2', worker: 'haiku', state: 'queued', title: 'research' }] }, maintainer: {}, recent: [] },
  { repo: 'o/c', allowed: false }];
art.background(c, 1000, 700);
const lay = Layout.layoutMap(reps);
if (art.drawMapGround) art.drawMapGround(c, lay, Metrics.MAP);
else lay.ring.forEach((v) => { art.road(c, v.cx, v.cy, 420, 322); art.road(c, v.cx, v.cy, 580, 322); });
art.drawRiver(c, 240, 760, 372, 26, 0.5, 'GPU'); art.drawRiver(c, 240, 760, 372, 26, null, 'GPU');
reps.forEach((r) => Village.draw(c, T, r, 0, false, false));
Village.draw(c, T, reps[0], 0, true, true);
const sceneryId = /^(tile_|tree_|bush_|flower_|rock_|dead_tree|lamp_post|signpost|barrel|crate|bench|well|castle|tower_wizard)/;
console.log(JSON.stringify({ digest: require('crypto').createHash('sha1').update(log.join('\n')).digest('hex'), ops: log.length,
  status: calls.filter((i) => !sceneryId.test(i)), scenery: calls.filter((i) => sceneryId.test(i)), regs }));
})();
'''

SMOOTH = r'''
const [WEB] = process.argv.slice(-1);
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
Object.assign(globalThis, { Image: function () { const i = this; setTimeout(() => i.onload(), 0); }, fetch: async () => ({ ok: true, json: async () => ({ a: { x: 0, y: 0, w: 10, h: 10, frames: 1 } }) }) });
(async () => {
const { atlas } = await imp('atlas.js');
await atlas.load('x.png', 'x.json');
const res = {};
function run(name, scale, dh) {
  const ctx = { save() {}, restore() {}, getTransform: () => ({ a: scale, b: 0 }), imageSmoothingEnabled: null, drawImage() { res[name] = this.imageSmoothingEnabled; } };
  atlas.drawH(ctx, 'a', 0, 5, 10, dh);
}
run('integer1', 1, 10); run('integer2', 2, 10); run('integer3', 1, 30); run('down', 1, 5); run('downScaled', 0.5, 10); run('up', 1, 14);
const ctx2 = { save() {}, restore() {}, imageSmoothingEnabled: null, drawImage() { res.nostub = this.imageSmoothingEnabled; } };
atlas.drawH(ctx2, 'a', 0, 5, 10, 5);
atlas.tile(ctx2, 'a', 2, 0, 0, 4, 4); res.tile = ctx2.imageSmoothingEnabled;
console.log(JSON.stringify(res));
})();
'''


def run(script, *args):
    p = subprocess.run(["node", "-e", script, "--", WEB, *args], capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise AssertionError(p.stderr or p.stdout)
    return json.loads(p.stdout.strip().splitlines()[-1])


def overlap(a, b, m=0):
    return a[0] < b[0] + b[2] + m and b[0] < a[0] + a[2] + m and a[1] < b[1] + b[3] + m and b[1] < a[1] + a[3] + m


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class SceneryLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = run(LAYOUT, "x")
        cls.b = run(LAYOUT, "x")

    def test_the_seeded_functions_give_the_same_numbers_on_every_machine(self):
        # fixed seeds: integer arithmetic only (FNV-1a, mulberry32), so these values never change
        self.assertEqual(self.a["hash"], [844709101, 2166136261, 4082818455])
        self.assertEqual([round(v, 6) for v in self.a["rng"]], [0.979728, 0.306752, 0.484205])
        self.assertEqual(self.a["flips"], [1, 1, 1, 1, 0, 1, 1, 1])

    def test_the_layout_is_identical_across_runs_and_matches_the_golden_digest(self):
        self.assertEqual(self.a["demo"]["items"], self.b["demo"]["items"])
        self.assertEqual(self.a["many20"]["items"], self.b["many20"]["items"])
        for name, want in GOLDEN.items():
            got = hashlib.sha1(json.dumps(self.a[name]["items"], sort_keys=True).encode()).hexdigest()[:12]
            self.assertEqual(got, want, "%s: the scenery layout changed; if that is intended, update GOLDEN" % name)

    def test_a_village_has_its_own_decoration_from_its_name(self):
        self.assertGreater(len(self.a["demo"]["items"]), 20)
        self.assertNotEqual(self.a["demo"]["items"], self.a["many20"]["items"])

    def test_no_decoration_overlaps_a_hit_region_or_another_item(self):
        for name, d in self.a.items():
            if not isinstance(d, dict) or "items" not in d:
                continue
            rects = [(r["x"], r["y"], r["w"], r["h"]) for r in d["rects"]]
            boxes = [(i["x"] - i["w"] / 2, i["y"] - i["h"], i["w"], i["h"]) for i in d["items"]]
            for i, b in zip(d["items"], boxes):
                for r in rects:
                    self.assertFalse(overlap(b, r), "%s: %s at (%s,%s) overlaps a region %s" % (name, i["id"], i["x"], i["y"], r))
                self.assertTrue(b[0] >= 0 and b[0] + b[2] <= 1000 and b[1] >= 0 and b[1] + b[3] <= 700, "%s: %s is off the map" % (name, i["id"]))
            for j, p in enumerate(boxes):
                for q in boxes[j + 1:]:
                    self.assertFalse(overlap(p, q), "%s: two decorations overlap" % name)

    def test_the_landmarks_stand_in_the_top_corners_for_every_fleet_size(self):
        for name, d in self.a.items():
            if isinstance(d, dict) and "items" in d:
                ids = {i["id"]: i for i in d["items"]}
                self.assertLess(ids["castle"]["x"], 150, name)
                self.assertGreater(ids["tower_wizard"]["x"], 850, name)

    def test_the_aspect_table_matches_the_scenery_atlas_and_the_manifest(self):
        atlas = json.loads(read(os.path.join(WEB, "assets", "scenery.json"), encoding="utf-8"))
        manifest = {a["id"]: a for a in json.loads(read(os.path.join(ROOT, "art", "manifest.json"), encoding="utf-8"))["assets"]}
        for sid, (w, h) in self.a["aspect"].items():
            self.assertEqual((atlas[sid]["w"], atlas[sid]["h"]), (w, h), sid)
            self.assertEqual(manifest[sid]["atlas"], "scenery", sid)

    def test_decoration_code_has_no_tooltip_and_no_hit_region(self):
        for f in ("web/js/scenery-layout.js", "web/js/art/ground.js"):
            src = re.sub(r"/\*.*?\*/|//[^\n]*", "", read(os.path.join(ROOT, f), encoding="utf-8"), flags=re.S)
            self.assertNotRegex(src, r"\.reg\(|[Tt]ooltip|\.tip\b|click", f)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class ScenerySwitchTests(unittest.TestCase):
    def test_off_leaves_the_status_picture_and_the_regions_unchanged(self):
        on, off = run(PICTURE, "on"), run(PICTURE, "off")
        self.assertGreater(len(on["scenery"]), 20)                      # on: tiles, decoration and the landmarks are requested
        self.assertEqual(off["scenery"], [])                            # off: not one scenery sprite
        self.assertEqual(on["status"], off["status"])                   # the status sprites are the same, in the same order
        self.assertEqual(on["regs"], off["regs"])                       # and so are the hit regions and tooltips

    def test_off_is_the_procedural_ground_exactly(self):
        plain, off = run(PICTURE, "plain"), run(PICTURE, "off")
        self.assertEqual(plain["digest"], off["digest"])                # as if ground.js did not exist

    def test_with_no_atlas_the_screen_is_the_procedural_one(self):
        a, b = run(PICTURE, "noatlas"), run(PICTURE, "noatlas-ground")
        self.assertEqual(a["digest"], b["digest"])
        self.assertEqual(b["status"] + b["scenery"], [])

    def test_the_query_and_the_reduced_motion_preference_decide_the_default(self):
        prog = "import(%s).then(m => console.log(JSON.stringify([m.SceneryUI.initial('', false), m.SceneryUI.initial('?scenery=0', false), m.SceneryUI.initial('', true), m.SceneryUI.initial('?scenery=1', true)])));" % json.dumps("file://" + os.path.join(WEB, "js", "scenery-ui.js"))
        p = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(p.stdout), [True, False, False, True], p.stderr)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class SmoothingTests(unittest.TestCase):
    def test_smoothing_is_on_only_for_a_downscale(self):
        r = run(SMOOTH)
        self.assertFalse(r["integer1"] or r["integer2"] or r["integer3"], r)   # 1x, 2x (transform) and 3x: crisp
        self.assertTrue(r["down"] and r["downScaled"], r)                      # drawn smaller than the source: smoothed
        self.assertFalse(r["up"], r)                                           # an enlargement is not smoothed either
        self.assertTrue(r["nostub"], r)                                        # no transform: the draw's own scale (5 of 10) is a downscale
        self.assertTrue(r["tile"], r)                                          # an inset tile drawn at 4 from 6 source pixels


GOLDEN = {'demo': '7ffc454354b8', 'many20': 'ef4075bce32e', 'n1': '028207024f12', 'n8': 'f373f7537b24'}

if __name__ == "__main__":
    unittest.main()
