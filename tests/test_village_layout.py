"""Spec 07: the village layout (Metrics.L / Metrics.villageBoxes) has no unintended overlaps. Sprite widths come from the real atlas aspect
ratios; items of one group (a cook and their cauldron) may overlap, items of different groups may not, except the pairs listed below."""
import json, os, shutil, subprocess, unittest

from tests.helpers import read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# By design: the open gate stands over the pond row's right end; the plaque hangs from the banner above the crier and emblem.
ALLOWED = {frozenset(p) for p in [("gateopen", "pond1"), ("gateopen", "pond0"), ("gateopen", "scroll11"), ("gateopen", "pot2")]}

SCENES = {
    "idle": dict(idle=True, scrolls=12),
    "running6": dict(fields=4, pots=3, ponds=2, scrolls=12),
    "busy12": dict(fields=12, pots=3, ponds=2, scrolls=12, parcel=True),
    "parcel_halted": dict(halted=True, fields=12, pots=3, ponds=2, scrolls=12, parcel=True),
    "halted": dict(halted=True, fields=3, pots=1, ponds=1, scrolls=6),
}


def boxes(opts):
    url = "file://" + os.path.join(ROOT, "web", "js", "metrics.js")
    prog = "import(%s).then(m => console.log(JSON.stringify(m.Metrics.villageBoxes(%s))));" % (json.dumps(url), json.dumps(opts))
    out = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=30)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


def rects(items, atlas):
    out = []
    for b in items:
        if "sprite" in b:
            f = atlas[b["sprite"]]
            w = b["height"] * f["w"] / f["h"]
            out.append((b["group"], b["kind"], b["cx"] - w / 2, b["by"] - b["height"], w, b["height"]))
        else:
            out.append((b["group"], b["kind"], b["x"], b["y"], b["w"], b["h"]))
    return out


@unittest.skipUnless(shutil.which("node"), "node not installed")
class VillageLayoutTests(unittest.TestCase):
    def test_no_unintended_overlaps(self):
        atlas = json.loads(read(os.path.join(ROOT, "web", "assets", "atlas.json"), encoding="utf-8"))
        for name, opts in SCENES.items():
            rs = rects(boxes(opts), atlas)
            for i, a in enumerate(rs):
                for b in rs[i + 1:]:
                    if a[0] == b[0] or frozenset((a[0], b[0])) in ALLOWED:
                        continue
                    ox = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
                    oy = min(a[3] + a[5], b[3] + b[5]) - max(a[3], b[3])
                    self.assertFalse(ox > 1 and oy > 1, "%s: %s/%s overlaps %s/%s by %.0fx%.0f" % (name, a[0], a[1], b[0], b[1], ox, oy))

    def test_everything_stays_inside_the_village(self):
        atlas = json.loads(read(os.path.join(ROOT, "web", "assets", "atlas.json"), encoding="utf-8"))
        for name, opts in SCENES.items():
            for g, k, x, y, w, h in rects(boxes(opts), atlas):
                self.assertTrue(x >= -1 and y >= -1 and x + w <= 201 and y + h <= 151, "%s: %s/%s sticks out (%.0f,%.0f,%.0f,%.0f)" % (name, g, k, x, y, w, h))


if __name__ == "__main__":
    unittest.main()
