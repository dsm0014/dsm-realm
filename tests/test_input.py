"""web/input.js under Node with a fake canvas and pointer events (spec 13): zoom 1x to 4x, pan, pinch, double tap, Fit,
click suppression after a drag, hit-testing under zoom. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const WEB = process.argv[process.argv.length - 1];
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
function node() { const n = { handlers: {}, style: {}, children: [], hidden: false, offsetWidth: 10, offsetHeight: 10,
  addEventListener(t, f) { (this.handlers[t] = this.handlers[t] || []).push(f); }, appendChild(c) { this.children.push(c); },
  attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, getBoundingClientRect() { return { left: 0, top: 0, width: 800, height: 560 }; } }; return n; }
const canvas = node(), stage = node(), tip = node();
globalThis.document = { createElement: () => node() };
const I = (await imp('input.js')).Input;
let clicked = [], repaints = 0;
const regions = [{ x: 100, y: 100, w: 50, h: 50, tip: 'village', click: () => clicked.push('village') },
  { x: 400, y: 100, w: 50, h: 50, tip: 'east', focus: true, click: () => clicked.push('east') },
  { x: 100, y: 400, w: 50, h: 50, tip: 'south', focus: true, click: () => clicked.push('south') },
  { x: 600, y: 400, w: 50, h: 50, tip: 'station', focus: true },
  { x: 700, y: 100, w: 10, h: 10, tip: 'scroll', click: () => clicked.push('scroll') }];   // small: padded to 44 px for pointing
regions[0].focus = true;
const said = []; let escaped = 0;
I.attach(canvas, stage, tip, () => regions, () => 0.8, () => { repaints++; }, { escape: () => escaped++, announce: t => said.push(t) });   // scale 0.8: 1000 units = 800 px
function fire(type, e) { (canvas.handlers[type] || []).forEach(f => f(Object.assign({ clientX: 0, clientY: 0, pointerId: 1, pointerType: 'mouse', preventDefault() {}, stopImmediatePropagation() { this.stopped = true; } }, e))); }
const out = {};
out.start = { z: I.zoom(), touch: canvas.style.touchAction };
fire('wheel', { ctrlKey: false, deltaY: -100 }); out.plainWheel = I.zoom();
fire('wheel', { ctrlKey: true, deltaY: -100, clientX: 400, clientY: 280 }); out.ctrlWheelIn = I.zoom();
for (let i = 0; i < 30; i++) fire('wheel', { ctrlKey: true, deltaY: -100, clientX: 400, clientY: 280 }); out.maxZoom = I.zoom();
for (let i = 0; i < 60; i++) fire('wheel', { ctrlKey: true, deltaY: 100, clientX: 400, clientY: 280 }); out.minZoom = I.zoom();
out.touchAtFit = canvas.style.touchAction;
// the same point stays under the cursor while zooming
const ctx = { m: null, setTransform(...a) { this.m = a; } };
I.fit(); I.view(ctx, 1, 0.8); const before = ctx.m.slice();
fire('wheel', { ctrlKey: true, deltaY: -100, clientX: 400, clientY: 280 }); I.view(ctx, 1, 0.8);
const k = ctx.m[0]; out.anchor = [(400 - ctx.m[4]) / k, (280 - ctx.m[5]) / k];   // map point under the cursor now
out.touchZoomed = canvas.style.touchAction;
// drag pans while zoomed, and the click after it is swallowed
I.fit(); I.zoomAt(2, 500, 350); I.view(ctx, 1, 0.8); const t0 = ctx.m[4];
fire('pointerdown', { pointerId: 1, clientX: 400, clientY: 300 });
fire('pointermove', { pointerId: 1, clientX: 340, clientY: 300 });
fire('pointerup', { pointerId: 1, clientX: 340, clientY: 300 });
I.view(ctx, 1, 0.8); out.panMoved = ctx.m[4] !== t0;
const ev = {}; fire('click', ev); out.clickAfterDragSwallowed = clicked.length === 0;
// a plain click on a region fires it (fit view: 80 px per 100 units)
I.fit(); fire('click', { clientX: 100 * 0.8 + 5, clientY: 100 * 0.8 + 5 }); out.clickedRegion = clicked.slice();
// hit-testing under zoom: zoomed 2x at the origin, the region at map (100,100) is at screen 160,160
I.fit(); I.zoomAt(2, 0, 0); clicked.length = 0;
fire('click', { clientX: 100 * 0.8 * 2 + 4, clientY: 100 * 0.8 * 2 + 4 }); out.clickedUnderZoom = clicked.slice();
// a 10-unit region (8 px) answers within 44 px: 18 px off hits it, 30 px off does not; an exact hit on a bigger region still wins
I.fit(); clicked.length = 0;
fire('click', { clientX: 565 + 18, clientY: 85 }); fire('click', { clientX: 565 + 30, clientY: 85 }); out.paddedHit = clicked.slice();
// pinch
I.fit();
fire('pointerdown', { pointerId: 1, clientX: 300, clientY: 280 }); fire('pointerdown', { pointerId: 2, clientX: 500, clientY: 280 });
fire('pointermove', { pointerId: 2, clientX: 700, clientY: 280 });
out.pinchZoom = I.zoom() > 1.5;
fire('pointerup', { pointerId: 1 }); fire('pointerup', { pointerId: 2 });
// double tap (touch) zooms in, another zooms out
I.fit(); fire('pointerdown', { pointerId: 5, pointerType: 'touch', clientX: 200, clientY: 200 }); fire('pointerup', { pointerId: 5 });
fire('pointerdown', { pointerId: 5, pointerType: 'touch', clientX: 200, clientY: 200 }); fire('pointerup', { pointerId: 5 });
out.doubleTapZoom = I.zoom();
I.fit(); out.fit = I.zoom();
out.buttons = stage.children[0].children.length;
out.repaints = repaints > 0;
// keyboard: arrows move between focusable regions, Enter activates, Escape clears, +/-/0 zoom
I.fit(); clicked.length = 0;
const key = (k, e) => fire('keydown', Object.assign({ key: k }, e));
key('ArrowRight'); out.first = said.slice();                         // first focus: top-left in reading order
key('ArrowRight'); key('ArrowDown'); out.afterMoves = said.slice();   // village -> east -> station (below east, to the right)
key('ArrowLeft'); out.left = said[said.length - 1];
key('ArrowUp'); out.up = said[said.length - 1];
const n = said.length; key('ArrowUp'); out.noTargetKeepsFocus = said.length === n;   // nothing further up
key('Enter'); out.enter = clicked.slice();
key('Escape'); out.escaped = escaped;
key('Enter'); out.enterAfterEscapeDoesNothing = clicked.length === 1;
key('+'); out.keyZoom = I.zoom() > 1; key('0'); out.keyFit = I.zoom();
const ring = { calls: [], save() {}, restore() {}, strokeRect(...a) { this.calls.push(a); } };
canvas.handlers.focus.forEach(f => f()); key('ArrowRight'); I.drawFocus(ring); out.ringWhenFocused = ring.calls.length;
canvas.handlers.blur.forEach(f => f()); ring.calls.length = 0; I.drawFocus(ring); out.ringWhenBlurred = ring.calls.length;
// Shift + arrows pan the zoomed map (and do nothing at Fit); plain arrows still move the focus
I.fit(); key('ArrowRight', { shiftKey: true }); out.panAtFit = I.pan();
I.zoomAt(2, 500, 350); const p0 = I.pan();
key('ArrowRight', { shiftKey: true }); const p1 = I.pan(); key('ArrowDown', { shiftKey: true }); const p2 = I.pan();
key('ArrowLeft', { shiftKey: true }); key('ArrowLeft', { shiftKey: true }); key('ArrowLeft', { shiftKey: true }); const p3 = I.pan();
for (let i = 0; i < 40; i++) key('ArrowDown', { shiftKey: true }); const p4 = I.pan();
out.pan = { right: p1.x - p0.x, down: p2.y - p1.y, left: p3.x, clampedY: p4.y };
I.fit();
out.tabindex = canvas.attrs && canvas.attrs.tabindex;
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.o = json.loads(p.stdout)

    def test_zoom_is_limited_to_1x_to_4x_and_plain_wheel_scrolls_the_page(self):
        o = self.o
        self.assertEqual(o["start"], {"z": 1, "touch": "pan-y"})
        self.assertEqual(o["plainWheel"], 1)
        self.assertGreater(o["ctrlWheelIn"], 1)
        self.assertEqual(o["maxZoom"], 4)
        self.assertEqual(o["minZoom"], 1)
        self.assertEqual((o["touchAtFit"], o["touchZoomed"]), ("pan-y", "none"))

    def test_zoom_keeps_the_point_under_the_cursor(self):
        x, y = self.o["anchor"]
        self.assertAlmostEqual(x, 500, delta=1)      # screen (400, 280) is map (500, 350) at scale 0.8
        self.assertAlmostEqual(y, 350, delta=1)

    def test_drag_pans_when_zoomed_and_its_click_is_swallowed(self):
        self.assertTrue(self.o["panMoved"])
        self.assertTrue(self.o["clickAfterDragSwallowed"])

    def test_clicks_hit_regions_at_fit_and_under_zoom(self):
        self.assertEqual(self.o["clickedRegion"], ["village"])
        self.assertEqual(self.o["clickedUnderZoom"], ["village"])

    def test_small_regions_answer_within_44_px(self):
        self.assertEqual(self.o["paddedHit"], ["scroll"])

    def test_keyboard_arrows_enter_escape_and_zoom_keys(self):
        o = self.o
        self.assertEqual(o["first"], ["village"])                      # reading order: top-left first
        self.assertEqual(o["afterMoves"], ["village", "east", "station"])
        self.assertEqual(o["left"], "south")
        self.assertEqual(o["up"], "village")
        self.assertTrue(o["noTargetKeepsFocus"])
        self.assertEqual(o["enter"], ["village"])
        self.assertEqual(o["escaped"], 1)
        self.assertTrue(o["enterAfterEscapeDoesNothing"])
        self.assertTrue(o["keyZoom"])
        self.assertEqual(o["keyFit"], 1)

    def test_shift_arrows_pan_the_zoomed_map_and_stay_inside_it(self):
        p = self.o["pan"]
        self.assertEqual(self.o["panAtFit"], {"x": 0, "y": 0})
        self.assertAlmostEqual(p["right"], 62.5)       # an eighth of the 500-unit view at 2x
        self.assertAlmostEqual(p["down"], 43.75)
        self.assertEqual(p["left"], 125)                # 250 + 62.5 - 3 x 62.5
        self.assertEqual(p["clampedY"], 350)            # 700 - 700 / 2

    def test_focus_ring_only_while_the_map_has_keyboard_focus_and_the_map_is_focusable(self):
        self.assertEqual(self.o["ringWhenFocused"], 1)
        self.assertEqual(self.o["ringWhenBlurred"], 0)
        self.assertEqual(self.o["tabindex"], "0")

    def test_pinch_double_tap_fit_and_buttons(self):
        self.assertTrue(self.o["pinchZoom"])
        self.assertEqual(self.o["doubleTapZoom"], 2.5)
        self.assertEqual(self.o["fit"], 1)
        self.assertEqual(self.o["buttons"], 3)
        self.assertTrue(self.o["repaints"])


if __name__ == "__main__":
    unittest.main()
