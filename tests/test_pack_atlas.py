"""Packer tests (tools/pack_atlas.py). Pillow is a build-time tool only, so these are skipped when it is not installed."""
import hashlib, importlib.util, io, json, os, shutil, sys, tempfile, unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    Image = importlib.import_module("PIL.Image")  # not an import statement: tests may import only the standard library (spec 01)
    spec = importlib.util.spec_from_file_location("pack_atlas", os.path.join(ROOT, "tools", "pack_atlas.py"))
    pack = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pack)
except ImportError:
    Image = pack = None

MAGENTA, NAVY = (255, 0, 255, 255), (16, 16, 32, 255)
HALO = (200, 125, 190, 255)  # pink spill: not flat magenta, but red and blue high and green low


def open_image(path):
    with Image.open(path) as im:
        return im.convert("RGBA")


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def block(im, x, y, w, h, colour, halo=False):
    """A solid sprite at x, y; with halo, a one pixel pink ring round it (what anti-aliasing leaves)."""
    if halo:
        im.paste(Image.new("RGBA", (w + 2, h + 2), HALO), (x - 1, y - 1))
    im.paste(Image.new("RGBA", (w, h), colour), (x, y))


def make_sheets(folder):
    """alpha: three sprites on magenta (b has two frames of different heights); beta: two on navy; gamma: three, layout expects four."""
    alpha = Image.new("RGBA", (400, 200), MAGENTA)
    block(alpha, 20, 20, 40, 40, (200, 40, 40, 255), halo=True)          # a
    block(alpha, 140, 20, 40, 30, (40, 200, 40, 255), halo=True)         # b frame 1 (30 tall)
    block(alpha, 240, 20, 50, 60, (40, 40, 200, 255))                    # b frame 2 (60 tall)
    alpha.save(os.path.join(folder, "alpha.png"))
    beta = Image.new("RGBA", (300, 150), NAVY)
    block(beta, 30, 30, 50, 50, (230, 100, 200, 255))                    # pink on navy is legitimate (a flower)
    block(beta, 150, 40, 60, 60, (240, 220, 40, 255))
    beta.save(os.path.join(folder, "beta.png"))
    gamma = Image.new("RGBA", (300, 100), MAGENTA)
    for x in (20, 120, 220):
        block(gamma, x, 20, 40, 40, (10, 200, 200, 255))
    gamma.save(os.path.join(folder, "gamma.png"))


LAYOUTS = {"alpha": {"ids": ["a", ["b", 2]]},
           "beta": {"background": "#101020", "tolerance": 6, "atlas": "extra", "ids": ["flower", "sun"]},
           "gamma": {"ids": ["g1", "g2", "g3", "g4"]}}


@unittest.skipIf(pack is None, "Pillow is not installed (build-time tool only)")
class PackerTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="pack-test-")
        self.sheets, self.layouts = os.path.join(self.t, "sheets"), os.path.join(self.t, "layouts")
        os.makedirs(self.sheets)
        os.makedirs(self.layouts)
        make_sheets(self.sheets)
        for name, lay in LAYOUTS.items():
            with open(os.path.join(self.layouts, name + ".json"), "w") as fh:
                json.dump(lay, fh)

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def run_pack(self, out, only="alpha,beta"):
        buf = io.StringIO()
        with redirect_stdout(buf):
            pack.main(["--sheets", self.sheets, "--layouts", self.layouts, "--out", os.path.join(self.t, out), "--only", only,
                       "--scale", "1", "--colors", "0"])
        return os.path.join(self.t, out), buf.getvalue()

    def test_names_counts_and_manifest(self):
        out, text = self.run_pack("o1")
        self.assertIn("4 sprites, 5 frames", text)
        self.assertIn("atlas 2048x", text)
        self.assertIn("alpha: found 3 sprites, as expected", text)
        manifest = load_json(out + "/art/manifest.json")["assets"]
        self.assertEqual([(m["id"], m["sheet"], m["frames"]) for m in manifest],
                         [("a", "alpha", 1), ("b", "alpha", 2), ("flower", "beta", 1), ("sun", "beta", 1)])
        files = sorted(os.listdir(out + "/art/sprites"))
        self.assertEqual(files, ["a_1.png", "b_1.png", "b_2.png", "flower_1.png", "sun_1.png"])
        index, extra = load_json(out + "/web/assets/atlas.json"), load_json(out + "/web/assets/extra.json")
        self.assertEqual(sorted(index), ["a", "b"])           # a layout that names its own atlas gets its own png, json and palette
        self.assertEqual(sorted(extra), ["flower", "sun"])
        self.assertTrue(os.path.exists(out + "/web/assets/extra.png"))
        self.assertEqual(index["b"]["frames"], 2)

    def test_frames_share_a_canvas_anchored_at_the_bottom_centre(self):
        out, _ = self.run_pack("o1")
        index = load_json(out + "/web/assets/atlas.json")
        b = index["b"]
        self.assertEqual((b["w"], b["h"]), (50, 60))  # the widest and tallest frame set the canvas
        atlas = open_image(out + "/web/assets/atlas.png").convert("RGBA")
        f1 = atlas.crop((b["x"], b["y"], b["x"] + 50, b["y"] + 60))
        # frame 1 is 40x30 plus a one pixel pink ring (now transparent): 42x32, centred in 50 and sitting on the bottom edge
        self.assertEqual(f1.getpixel((25, 58))[3], 255)  # the last row with sprite pixels
        self.assertEqual(f1.getpixel((25, 59))[3], 0)    # the ring row below it
        self.assertEqual(f1.getpixel((25, 28))[3], 0)    # its top half of the canvas is empty
        self.assertEqual(f1.getpixel((25, 30))[3], 255)
        self.assertEqual(f1.getpixel((3, 58))[3], 0)     # 42 wide, centred in 50: columns 4 to 45
        self.assertEqual(f1.getpixel((6, 58))[3], 255)

    def test_magenta_and_pink_halo_are_removed_but_pink_on_navy_is_kept(self):
        out, _ = self.run_pack("o1")
        index, extra = load_json(out + "/web/assets/atlas.json"), load_json(out + "/web/assets/extra.json")
        atlas, extra_atlas = open_image(out + "/web/assets/atlas.png"), open_image(out + "/web/assets/extra.png")
        a = index["a"]
        self.assertEqual((a["w"], a["h"]), (42, 42))  # the halo ring stays in the canvas (anchors do not move) but is transparent
        self.assertEqual(atlas.getpixel((a["x"], a["y"]))[3], 0)
        self.assertEqual(atlas.getpixel((a["x"] + 1, a["y"] + 1))[3], 255)
        self.assertEqual(pack.fringe_count(atlas, index, {"a", "b"}), 0)
        f = extra["flower"]
        self.assertEqual(extra_atlas.getpixel((f["x"] + 25, f["y"] + 25)), (230, 100, 200, 255))
        self.assertEqual(f["w"], 50)  # the navy ground is cut away

    def test_wrong_count_stops_with_the_sheet_and_both_counts(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_pack("o2", only="gamma")
        msg = str(cm.exception)
        self.assertIn("gamma", msg)
        self.assertIn("found 3 sprites, expected 4", msg)

    def test_output_is_byte_identical_between_runs(self):
        def digest(folder):
            h = hashlib.sha256()
            for base, _, names in sorted(os.walk(folder)):
                for n in sorted(names):
                    h.update(os.path.relpath(os.path.join(base, n), folder).encode())
                    h.update(read_bytes(os.path.join(base, n)))
            return h.hexdigest()
        one, _ = self.run_pack("o1")
        two, _ = self.run_pack("o2")
        self.assertEqual(digest(one), digest(two))

    def test_layout_with_a_duplicate_id_is_refused(self):
        with open(os.path.join(self.layouts, "alpha.json"), "w") as fh:
            json.dump({"ids": ["a", "a", "b"]}, fh)
        with self.assertRaises(SystemExit):
            self.run_pack("o3")


@unittest.skipIf(pack is None, "Pillow is not installed (build-time tool only)")
class CommittedAtlasTests(unittest.TestCase):
    def test_no_opaque_magenta_or_pink_fringe_in_the_atlas_or_sprites(self):
        index = load_json(os.path.join(ROOT, "web", "assets", "atlas.json"))
        manifest = load_json(os.path.join(ROOT, "art", "manifest.json"))["assets"]
        layouts = pack.load_layouts(os.path.join(ROOT, "art", "layouts"))
        ids = pack.magenta_ids(manifest, layouts)
        self.assertTrue(ids)
        atlas = open_image(os.path.join(ROOT, "web", "assets", "atlas.png"))
        self.assertEqual(pack.fringe_count(atlas, index, ids), 0)
        for m in manifest:
            if m["id"] in ids:
                for n in range(1, m["frames"] + 1):
                    self.assertEqual(pack.fringe_count(open_image(os.path.join(ROOT, "art", "sprites", "%s_%d.png" % (m["id"], n)))), 0,
                                     m["id"])

    def test_scenery_layout_matches_the_manifest_and_the_budget(self):
        layouts = pack.load_layouts(os.path.join(ROOT, "art", "layouts"))
        manifest = load_json(os.path.join(ROOT, "art", "manifest.json"))["assets"]
        got = [(m["id"], m["frames"]) for m in manifest if m["sheet"] == "scenery"]
        self.assertEqual(got, layouts["scenery"]["ids"])
        total = sum(os.path.getsize(os.path.join(ROOT, "web", "assets", f)) for f in os.listdir(os.path.join(ROOT, "web", "assets")))
        self.assertLessEqual(total, 1024 * 1024)  # both atlases and their indexes together
        scenery = load_json(os.path.join(ROOT, "web", "assets", "scenery.json"))
        self.assertEqual(sorted(scenery), sorted(i for i, _ in layouts["scenery"]["ids"]))
        self.assertTrue(all(m["atlas"] == "scenery" for m in manifest if m["sheet"] == "scenery"))
        self.assertFalse(set(scenery) & set(load_json(os.path.join(ROOT, "web", "assets", "atlas.json"))))


if __name__ == "__main__":
    unittest.main()
