"""Spec 20: static layers are cached. Redrawing an unchanged village does not redraw its ground texture (a counter of the texture draws on
fake offscreen canvases); a new pixel scale or a new size draws it again. Needs node."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
DRIVER = r"""
const WEB = process.argv[process.argv.length - 1];
const imp = (f) => import(require('url').pathToFileURL(WEB + '/js/' + f).href);
(async () => {
let textureRects = 0, offscreen = 0, blits = 0;
function ctx2d(k, isOff) {
  const base = { getTransform: () => ({ a: k, b: 0 }), createLinearGradient: () => ({ addColorStop() {} }), createRadialGradient: () => ({ addColorStop() {} }) };
  return new Proxy(base, { get(t, p) {
    if (p in t) return t[p];
    if (p === 'fillRect') return () => { if (isOff) textureRects++; };
    if (p === 'drawImage') return () => { if (!isOff) blits++; };
    return () => {}; }, set() { return true; } });
}
globalThis.document = { createElement: () => { offscreen++; const cv = { width: 0, height: 0 }; cv.getContext = () => ctx2d(1, true); return cv; } };
const art = (await imp('art/core.js')).art;
await imp('art/terrain.js');
const main = ctx2d(1, false), out = {};
art.ground(main, 0, 0, 200, 120, false);
out.first = { canvases: offscreen, rects: textureRects };
const base = { canvases: offscreen, rects: textureRects };
for (let i = 0; i < 50; i++) art.ground(main, 0, 0, 200, 120, i % 2 === 0);      // an unchanged village, redrawn, selected or not
out.redraw = { canvases: offscreen - base.canvases, rects: textureRects - base.rects, blits };
art.ground(main, 0, 0, 210, 120, false);                                         // another size: its own texture
out.otherSize = textureRects > base.rects;
const mid = textureRects; art.ground(ctx2d(2, false), 0, 0, 200, 120, false);    // another pixel scale: drawn again at that scale
out.otherScale = textureRects > mid;
const bg = textureRects; art.background(main, 1000, 700); const bg1 = textureRects; art.background(main, 1000, 700); art.background(main, 1000, 700);
out.background = { first: bg1 - bg, again: textureRects - bg1 };
console.log(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class StaticCacheTests(unittest.TestCase):
    def test_an_unchanged_village_does_not_redraw_its_ground(self):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        o = json.loads(p.stdout)
        self.assertGreater(o["first"]["rects"], 100)                  # the first draw paints the texture once
        self.assertEqual(o["first"]["canvases"], 1)
        self.assertEqual(o["redraw"]["rects"], 0)                     # 50 more draws: no texture work, no new canvas
        self.assertEqual(o["redraw"]["canvases"], 0)
        self.assertGreaterEqual(o["redraw"]["blits"], 50)             # the cached bitmap is copied instead
        self.assertTrue(o["otherSize"])
        self.assertTrue(o["otherScale"])
        self.assertGreater(o["background"]["first"], 100)
        self.assertEqual(o["background"]["again"], 0)


if __name__ == "__main__":
    unittest.main()
