"""web/layout.js under Node (spec 04): villages and hamlets never overlap and stay inside the 1000 x 700 map, from 1 to 60
repositories. Skipped when node is not installed."""
import json, os, shutil, subprocess, unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")

DRIVER = r'''
const fs = require('fs'), vm = require('vm');
const box = { Math, Array, Object, Number };
vm.createContext(box);
vm.runInContext(fs.readFileSync(process.argv[process.argv.length - 1] + '/layout.js', 'utf8'), box);
const L = vm.runInContext('Layout', box), out = {};
for (let n = 0; n <= 60; n++) {
  const list = Array.from({ length: n }, (_, i) => ({ repo: 'r' + i }));
  const lay = L.layoutMap(list);
  out[n] = { rects: lay.ring.map(v => [v.x, v.y, L.VW * v.s, L.VH * v.s]).concat(lay.hamlets.map(h => [h.x, h.y, h.w, h.h])),
             ring: lay.ring.length, hamlets: lay.hamlets.length };
}
console.log(JSON.stringify(out));
'''


def overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class LayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = subprocess.run(["node", "-e", DRIVER, WEB], capture_output=True, text=True, timeout=30)
        assert p.returncode == 0, p.stderr
        cls.out = json.loads(p.stdout)

    def test_every_repository_is_placed_once(self):
        for n in range(61):
            o = self.out[str(n)]
            self.assertEqual(o["ring"] + o["hamlets"], n, n)
            self.assertEqual(len(o["rects"]), n, n)

    def test_hamlets_never_overlap_each_other_or_a_village(self):
        for n in (9, 20, 50, 60):
            rects = self.out[str(n)]["rects"]
            ring = self.out[str(n)]["ring"]
            for i in range(ring, len(rects)):                 # hamlet against everything before it
                for j in range(i):
                    self.assertFalse(overlap(rects[i], rects[j]), "n=%d: %d overlaps %d" % (n, i, j))

    def test_villages_leave_room_for_the_curfew_banner(self):
        for n in range(1, 61):
            ring = self.out[str(n)]["ring"]
            for x, y, w, h in self.out[str(n)]["rects"][:ring]:
                self.assertGreaterEqual(y, 44, "n=%d: a village reaches into the 40-unit curfew banner" % n)

    def test_everything_stays_inside_the_map(self):
        for n in range(61):
            for x, y, w, h in self.out[str(n)]["rects"]:
                self.assertTrue(x >= 0 and y >= 0 and x + w <= 1000 and y + h <= 700, "n=%d rect %s" % (n, (x, y, w, h)))


if __name__ == "__main__":
    unittest.main()
