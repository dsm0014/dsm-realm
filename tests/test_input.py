"""web/input.js under Node with a fake canvas and pointer events (spec 13): zoom 1x to 4x, pan, pinch, double tap, Fit,
click suppression after a drag, hit-testing under zoom. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
function node() { const n = { handlers: {}, style: {}, children: [], hidden: false, offsetWidth: 10, offsetHeight: 10,
  addEventListener(t, f) { (this.handlers[t] = this.handlers[t] || []).push(f); }, appendChild(c) { this.children.push(c); },
  setAttribute() {}, getBoundingClientRect() { return { left: 0, top: 0, width: 800, height: 560 }; } }; return n; }
const canvas = node(), stage = node(), tip = node();
const box = { Math, Object, Array, Number, Date, document: { createElement: () => node() } };
vm.createContext(box);
vm.runInContext(fs.readFileSync(WEB + '/input.js', 'utf8'), box);
const I = vm.runInContext('Input', box);
let clicked = [], repaints = 0;
const regions = [{ x: 100, y: 100, w: 50, h: 50, tip: 'village', click: () => clicked.push('village') }];
I.attach(canvas, stage, tip, () => regions, () => 0.8, () => { repaints++; });   // scale 0.8: 1000 units = 800 px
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
console.log(JSON.stringify(out));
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

    def test_pinch_double_tap_fit_and_buttons(self):
        self.assertTrue(self.o["pinchZoom"])
        self.assertEqual(self.o["doubleTapZoom"], 2.5)
        self.assertEqual(self.o["fit"], 1)
        self.assertEqual(self.o["buttons"], 3)
        self.assertTrue(self.o["repaints"])


if __name__ == "__main__":
    unittest.main()
