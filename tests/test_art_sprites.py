"""web/js/art/*.js and web/js/atlas.js under Node with recording stubs (no browser, no network).
Checks that each draw function asks the atlas for the right sprite, that the procedural drawing still runs when the atlas is not
ready or the sprite is missing, and that the loader never rejects. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r'''
const [WEB, mode] = process.argv.slice(-2);
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
const calls = [], ops = { n: 0 };
const ctx = new Proxy({}, { get(t, k) {
  if (k === 'measureText') return () => ({ width: 5 });
  if (k === 'createRadialGradient' || k === 'createLinearGradient') return () => ({ addColorStop() {} });
  if (typeof k === 'symbol') return undefined;
  return (...a) => { ops.n++; };
}, set() { return true; } });
function stub(ready, missing) {
  const rec = (name) => (c, id, f, ...r) => { if (missing && missing.includes(id)) return false; calls.push([name, id, f]); return true; };
  return { ready, has: (id) => ready && !(missing || []).includes(id), size: () => ({ w: 40, h: 10 }),
           draw: rec('draw'), drawH: rec('drawH'), fit: rec('fit'), rect: rec('rect'), tile: rec('tile') };
}
(async () => {
const atlas = (await imp('atlas.js')).atlas;
if (mode === 'sprites') Object.assign(atlas, stub(true));
if (mode === 'notready') Object.assign(atlas, stub(false));
if (mode === 'missing') Object.assign(atlas, stub(true, ['field_bare', 'field_sprout', 'field_growing', 'field_golden', 'pond', 'granary', 'tavern', 'house',
  'mill_wheel', 'scroll_ok', 'scroll_failed', 'scroll_capped', 'scroll_skipped', 'cookpot_queued', 'cookpot_running', 'cookpot_done',
  'farmer_work', 'farmer_idle', 'cook_stir', 'cook_idle', 'fisher_reel', 'fisher_sit', 'crier_ring', 'crier_idle', 'guard_stand', 'rester_sit', 'rester_drink']));
const art = (await imp('art/core.js')).art;
for (const f of ['villagers', 'stations', 'icons', 'terrain', 'ground']) await imp('art/' + f + '.js');   // each registers its draw functions on art; terrain adds the river, the ring, the open gate and the gauge
const c = ctx;
for (const [k, p] of [['farmer', 'work'], ['farmer', 'sit'], ['cook', 'stir'], ['cook', 'stand'], ['fisher', 'fish'], ['fisher', 'sit'],
                      ['crier', 'bell'], ['guard', 'guard'], ['idle', 'sit'], ['idle', 'stand']]) art.drawVillager(c, k, 50, 60, 1234, p);
for (const st of ['queued', 'running', 'passed', null]) { art.drawField(c, 10, 10, 26, 20, st, { animate: true, t: 2500 }); art.drawCookpot(c, 40, 100, st, { animate: true, t: 500 }); art.drawPond(c, 10, 100, 38, 16, st, { animate: true, t: 500 }); }
art.drawField(c, 10, 10, 26, 20, 'running', { animate: true, t: 500 });  // early in the growth cycle: sprouts
for (const st of ['ok', 'failed', 'capped', 'skipped', null]) art.drawScroll(c, 5, 5, st, st === 'ok');
art.drawMill(c, 10, 10, { inUse: 2, cap: 4, angle: 3.2 }); art.drawMill(c, 10, 10, { inUse: null, cap: null, angle: 0 });
for (const f of [0, 0.5, 1, null]) art.drawGranary(c, 10, 10, 40, 40, f);
art.drawGate(c, 200, 150);
art.drawSelectRing(c, 100, 162); art.drawGateOpen(c, 178, 146);
for (const lv of [0, 0.2, 0.5, 0.9, 1, null, undefined, 'x']) art.drawGauge(c, 200, 400, lv);
for (const lv of [0.1, 0.5, 0.95, null]) art.drawRiver(c, 240, 760, 372, 26, lv);
for (const m of ['observe', 'merge', 'merge-and-run', 'weird', null]) art.drawEmblem(c, 158, 62, m);
art.drawCurfew(c, 1000, 700, 'paused');
for (const st of ['ok', 'failed', 'capped', 'skipped', 'weird', null, undefined]) art.drawBanner(c, 150, 15, 46, 8, 'merge-and-run', '#888', st);
art.drawBoard(c, 6, 16, 80, 42, { title: 't', nodes: [{ x: 20, y: 40, state: 'queued' }, { x: 40, y: 40, state: 'running' }, { x: 60, y: 40, state: 'passed' }, { x: 70, y: 40, state: null }, { x: 75, y: 45 }], edges: [[0, 1]], animate: true, t: 500 });
art.drawTavern(c, 92, 16, 58, 40, 0); art.drawTavern(c, 92, 16, 58, 40, 900);
art.ground(c, 0, 0, 200, 150, false, 'o/a', false); art.ground(c, 0, 0, 200, 150, true, 'o/b', true); art.road(c, 10, 10, 90, 60);
art.drawScenery(c, { ring: [{ rep: { repo: 'o/a', allowed: true }, x: 300, y: 200, cx: 400, cy: 275, s: 1 }], hamlets: [], laneY: null }, { w: 1000, h: 700, mill: { x: 392, y: 300, w: 56, h: 44 }, granary: { x: 552, y: 300, w: 56, h: 44 }, river: { x0: 240, x1: 760, y: 372, h: 26 } }); art.drawHouse(c, 10, 10, 100, 28, 'dsm0014/dsm-shai', true); art.drawHouse(c, 10, 10, 100, 28, 'other', false);
console.log(JSON.stringify({ calls, ops: ops.n }));
})();
'''

LOADER = r'''
const [WEB, mode] = process.argv.slice(-2);
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
Object.assign(globalThis, { Image: function () { const i = this; setTimeout(() => (mode === 'ok' ? i.onload() : i.onerror()), 0); },
  fetch: async () => (mode === 'ok' ? { ok: true, json: async () => ({ a: { x: 0, y: 0, w: 4, h: 8, frames: 2 } }) } : { ok: false, status: 404 }) });
const drawn = [];(async () => {
const atlas = (await imp('atlas.js')).atlas;
const ctx = { save() {}, restore() {}, drawImage(...a) { drawn.push(a); } };
atlas.load('x.png', 'x.json').then((a) => {
  console.log(JSON.stringify({ ready: a.ready, has: a.has('a'), missing: a.has('b'), frames: a.frames('a'),
    drew: a.draw(ctx, 'a', 3, 10, 20, 2), drewMissing: a.draw(ctx, 'b', 0, 0, 0, 1), fitted: a.fit(ctx, 'a', 0, 0, 0, 10, 10), calls: drawn }));
});
})();
'''


LOADER2 = r'''
const [WEB, mode] = process.argv.slice(-2);
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
Object.assign(globalThis, { Image: function () { const i = this; setTimeout(() => (mode === 'noscenery' && /scenery/.test(i.src) ? i.onerror() : i.onload()), 0); },
  fetch: async (u) => (/scenery/.test(u) ? (mode === 'noscenery' ? { ok: false, status: 404 } : { ok: true, json: async () => ({ tree: { x: 0, y: 0, w: 6, h: 6, frames: 1 } }) })
                                         : { ok: true, json: async () => ({ a: { x: 0, y: 0, w: 4, h: 8, frames: 2 } }) }) });
const drawn = [];(async () => {
const atlas = (await imp('atlas.js')).atlas;
const ctx = { save() {}, restore() {}, drawImage(...a) { drawn.push(a[0].src); } };
await Promise.all([atlas.load('atlas.png', 'atlas.json'), atlas.load('scenery.png', 'scenery.json')]);
console.log(JSON.stringify({ ready: atlas.ready, a: atlas.has('a'), tree: atlas.has('tree'), drewA: atlas.draw(ctx, 'a', 0, 0, 0, 1), drewTree: atlas.draw(ctx, 'tree', 0, 0, 0, 1), drawn }));
})();
'''


def run(script, *args):
    p = subprocess.run(["node", "-e", script, "--", WEB, *args], capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise AssertionError(p.stderr or p.stdout)
    return json.loads(p.stdout.strip().splitlines()[-1])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class ArtSprites(unittest.TestCase):
    def ids(self, r, name=None):
        return {c[1] for c in r["calls"] if name is None or c[0] == name}

    def test_each_draw_function_asks_for_its_sprite(self):
        r = run(DRIVER, "sprites")
        want = {"farmer_work", "farmer_idle", "cook_stir", "cook_idle", "fisher_reel", "fisher_sit", "crier_ring", "guard_stand", "rester_sit",
                "rester_drink", "field_bare", "field_golden", "field_sprout", "cookpot_queued", "cookpot_running", "cookpot_done", "pond", "fish",
                "scroll_ok", "scroll_failed", "scroll_capped", "scroll_skipped", "sealed_letter", "mill_wheel", "mill_lamps_off", "mill_lamps_on",
                "granary", "tavern", "house", "gate_closed", "select_ring", "gate_open", "gauge_low", "gauge_mid", "gauge_high", "run_glow", "bell", "question_mark", "emblem_observe", "emblem_merge", "emblem_merge_run", "banner_ok", "banner_failed", "banner_capped", "banner_skipped", "note_queued", "note_running", "note_passed", "smoke", "tile_grass_1", "tile_stone_1", "tile_dirt_1", "tile_water_1", "tile_water_2", "castle", "tower_wizard"}
        self.assertEqual(want - self.ids(r), set(), "sprites never requested")
        self.assertTrue({c[2] for c in r["calls"] if c[1] == "granary"} >= {0, 2, 4}, "granary frame follows the fraction")

    def test_the_banner_sprite_follows_the_last_status_and_an_unknown_status_draws_none(self):
        r = run(DRIVER, "sprites")
        banners = [c[1] for c in r["calls"] if c[1].startswith("banner_")]
        self.assertEqual(banners, ["banner_ok", "banner_failed", "banner_capped", "banner_skipped"])        # 'weird', null and undefined: no sprite

    def test_the_river_gauge_follows_the_level_in_thirds_and_never_draws_for_an_unknown_level(self):
        r = run(DRIVER, "sprites")
        gauges = [c[1] for c in r["calls"] if c[1].startswith("gauge_")]
        # drawGauge directly for 0, .2, .5, .9, 1 and then three unknown values; drawRiver for .1, .5, .95 and an unknown level
        self.assertEqual(gauges, ["gauge_low", "gauge_low", "gauge_mid", "gauge_high", "gauge_high", "gauge_low", "gauge_mid", "gauge_high"])

    def test_the_emblem_follows_the_mode_and_an_unknown_mode_draws_none(self):
        r = run(DRIVER, "sprites")
        self.assertEqual([c[1] for c in r["calls"] if c[1].startswith("emblem_")], ["emblem_observe", "emblem_merge", "emblem_merge_run"])

    def test_board_notes_are_drawn_only_for_a_known_state(self):
        r = run(DRIVER, "sprites")
        notes = [c[1] for c in r["calls"] if c[1].startswith("note_")]
        self.assertEqual(notes, ["note_queued", "note_running", "note_passed"])                          # a null or missing state stays a hollow circle

    def test_unknown_values_are_still_drawn_as_fog_not_as_sprites(self):
        r = run(DRIVER, "sprites")
        self.assertGreater(r["ops"], 0)  # the null cases fall through to the procedural fog

    def test_not_ready_falls_back_to_the_procedural_drawing(self):
        r = run(DRIVER, "notready")
        self.assertEqual(r["calls"], [])
        self.assertGreater(r["ops"], 100)

    def test_a_missing_sprite_falls_back_without_an_error(self):
        r = run(DRIVER, "missing")
        self.assertEqual(self.ids(r) & {"field_bare", "pond", "granary", "tavern", "house", "farmer_work"}, set())
        missing_new = run(DRIVER.replace("'house'", "'house', 'gate_closed', 'banner_ok', 'banner_failed', 'banner_capped', 'banner_skipped', 'note_queued', 'note_running', 'note_passed'"), "missing")
        self.assertEqual(self.ids(missing_new) & {"gate_closed", "banner_ok", "note_queued"}, set())      # a missing gate, banner or note falls back
        self.assertGreater(r["ops"], 100)

    def test_a_missing_scenery_atlas_falls_back_to_the_procedural_ground(self):
        scen = ["tile_grass_1", "tile_stone_1", "tile_dirt_1", "tile_water_1", "tile_water_2", "castle", "tower_wizard", "smoke"]
        r = run(DRIVER.replace("'field_bare',", "'field_bare', " + ", ".join("'%s'" % i for i in scen) + ",", 1), "missing")
        self.assertEqual(self.ids(r) & set(scen), set())
        self.assertGreater(r["ops"], 100)

    def test_no_atlas_at_all_is_fine(self):
        r = run(DRIVER, "none")
        self.assertEqual(r["calls"], [])
        self.assertGreater(r["ops"], 100)


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class AtlasLoader(unittest.TestCase):
    def test_load_and_draw(self):
        r = run(LOADER, "ok")
        self.assertTrue(r["ready"] and r["has"] and not r["missing"])
        self.assertEqual(r["frames"], 2)
        self.assertTrue(r["drew"] and r["fitted"])
        self.assertFalse(r["drewMissing"])
        # frame 3 of 2 wraps to frame 1: source x = 1 * 4, drawn 8 wide and 16 tall with its bottom centre at (10, 20)
        self.assertEqual(r["calls"][0][1:], [4, 0, 4, 8, 6, 4, 8, 16])

    def test_a_failed_load_never_rejects_and_draws_nothing(self):
        r = run(LOADER, "fail")
        self.assertFalse(r["ready"])
        self.assertFalse(r["has"] or r["drew"] or r["fitted"])
        self.assertEqual(r["calls"], [])

    def test_two_atlases_resolve_each_id_to_its_own_image(self):
        r = run(LOADER2, "ok")
        self.assertTrue(r["ready"] and r["a"] and r["tree"] and r["drewA"] and r["drewTree"])
        self.assertEqual(r["drawn"], ["atlas.png", "scenery.png"])

    def test_a_missing_scenery_atlas_leaves_the_sprites_working(self):
        r = run(LOADER2, "noscenery")
        self.assertTrue(r["ready"] and r["a"] and r["drewA"])
        self.assertFalse(r["tree"] or r["drewTree"])


if __name__ == "__main__":
    unittest.main()
