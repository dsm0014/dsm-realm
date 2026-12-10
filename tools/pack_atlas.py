#!/usr/bin/env python3
"""Slice the five hand-made sprite sheets into sprites and pack them into one atlas.

    python3 tools/pack_atlas.py --sheets DIR [--scale 0.5] [--colors 255] [--out DIR] [--layouts DIR] [--only a,b]

DIR holds villagers.png, stations.png, terrain.png, farm.png and icons.png (the ChatGPT sheets from art/PROMPTS.md, sprites on
flat magenta) and one PNG for each layout file in art/layouts/ (the scenery tileset, spec 08). A layout file is JSON,
{"ids": ["name", ["name", frames], ...] in reading order, "background": "#RRGGBB" or "magenta", "tolerance": N, "grow": [...],
"min_pixels": N, "cell": N, "atlas": "name", "bands": [y, ...], "absorb": true, "grids": [{"cols": [[x0, x1], ...], "rows": [[y0, y1], ...]}]}.
Sprites inside a grid (touching tiles) are cut by its bounds, row by row, and come first; the others are found by detection; a new sheet needs a layout file and no code change. Each sprite is found by connected-component detection, not by a fixed grid, because the image model does not keep
to the grid it is given. Sprites are read in reading order and named from LAYOUT below; road and river tiles are named from
the edges they open to, and any missing orientation is derived by rotating one that exists (listed as "derived").

Writes art/sprites/<id>_<frame>.png, art/manifest.json, web/assets/atlas.png and web/assets/atlas.json (and one more png and json for each layout that names its own "atlas", e.g. scenery)
({id: {x, y, w, h, frames}}; frames sit left to right, each w wide; the sprite's anchor is its bottom centre).
Pillow is needed here only; the server and the web UI stay dependency-free. Offline: no network, no image API.
The output is deterministic: sheets, layouts and sprites are visited in a fixed order and the PNGs carry no timestamps.
"""
import argparse, json, os, sys
from collections import deque
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEETS = ("villagers", "stations", "terrain", "farm", "icons")
MAGENTA = "magenta"

LAYOUT = {  # (id, frames) in reading order
    "villagers": [("farmer_idle", 2), ("farmer_work", 4), ("cook_idle", 2), ("cook_stir", 4), ("fisher_sit", 2), ("fisher_cast", 2),
                  ("fisher_reel", 2), ("crier_idle", 2), ("crier_ring", 4), ("guard_stand", 2), ("guard_walk", 4),
                  ("rester_sit", 2), ("rester_drink", 2), ("rester_sleep", 2)],
    "stations": [("mill_wheel", 4), ("mill_lamps_off", 1), ("mill_lamps_on", 1), ("granary", 5), ("cookpot_queued", 1),
                 ("cookpot_running", 3), ("cookpot_done", 1), ("board", 1), ("note_queued", 1), ("note_running", 1),
                 ("note_passed", 1), ("tavern", 1), ("house", 3), ("gate_open", 1), ("gate_closed", 1), ("bell", 3)],
    "farm": [("field_bare", 1), ("field_sprout", 1), ("field_growing", 1), ("field_golden", 1), ("field_blight", 1), ("scarecrow", 1),
             ("sheaf", 1), ("watering_can", 1), ("pier", 1), ("pier_end", 1), ("bobber_calm", 1), ("bobber_bite", 1), ("fish", 1),
             ("pond", 2)],
    "icons": [("scroll_ok", 1), ("scroll_failed", 1), ("scroll_capped", 1), ("scroll_skipped", 1), ("sealed_letter", 1),
              ("banner_ok", 1), ("banner_failed", 1), ("banner_capped", 1), ("banner_skipped", 1), ("emblem_observe", 1),
              ("emblem_merge", 1), ("emblem_merge_run", 1), ("smoke", 4), ("sparkle", 4), ("fail_puff", 4), ("bell_waves", 4),
              ("select_ring", 1), ("run_glow", 1)],
}
EDGES = "NESW"
ROAD_IDS = ["road_h", "road_v", "road_corner_ne", "road_corner_nw", "road_corner_se", "road_corner_sw", "road_t_n", "road_t_e",
            "road_t_s", "road_t_w", "road_cross", "road_end_n", "road_end_e", "road_end_s", "road_end_w"]
RIVER_IDS = ["river_h", "river_v", "river_bend_ne", "river_bend_nw", "river_bend_se", "river_bend_sw"]


def is_bg(p):
    r, g, b = p[0], p[1], p[2]
    return r >= 190 and b >= 190 and g <= 110 and abs(r - b) < 70  # flat magenta and its anti-aliased fringe

def is_fringe(p):
    """Magenta or pink spill: red and blue high, green low. Used on the packed result as well as while cutting."""
    r, g, b = p[0], p[1], p[2]
    return r >= 170 and b >= 170 and g <= 130 and min(r, b) - g >= 60 and abs(r - b) < 80

def bg_test(spec):
    """A function telling whether a pixel is sheet background: magenta (default) or a flat colour within a tolerance."""
    if spec is None or spec == MAGENTA:
        return is_bg
    c, tol = spec
    return lambda p: abs(p[0] - c[0]) <= tol and abs(p[1] - c[1]) <= tol and abs(p[2] - c[2]) <= tol

def despill(im):
    """Remove magenta spill from an RGBA image: a spill pixel touching transparency becomes transparent (twice, so a two pixel
    fringe goes); one inside the sprite takes the mean colour of its clean neighbours, or goes transparent if it has none."""
    p, w, h = im.load(), im.width, im.height
    near = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]
    for _ in range(2):
        gone = []
        for y in range(h):
            for x in range(w):
                if p[x, y][3] and is_fringe(p[x, y]) and any(
                        not (0 <= x + dx < w and 0 <= y + dy < h) or p[x + dx, y + dy][3] == 0 for dx, dy in near):
                    gone.append((x, y))
        for x, y in gone:
            p[x, y] = (0, 0, 0, 0)
    fixes = []
    for y in range(h):
        for x in range(w):
            if p[x, y][3] and is_fringe(p[x, y]):
                clean = [p[x + dx, y + dy] for dy in range(-3, 4) for dx in range(-3, 4)
                         if 0 <= x + dx < w and 0 <= y + dy < h and p[x + dx, y + dy][3] and not is_fringe(p[x + dx, y + dy])]
                fixes.append((x, y, tuple(sum(c[i] for c in clean) // len(clean) for i in range(3)) + (p[x, y][3],) if clean else (0, 0, 0, 0)))
    for x, y, c in fixes:
        p[x, y] = c
    return im

def fringe_count(im, index=None, ids=None):
    """Number of opaque (alpha 128 or more) magenta or pink-fringed pixels in an RGBA image; with an atlas index only the
    sprites named in ids are looked at (sheets on a magenta ground; pink flowers on another ground are legitimate)."""
    p = im.convert("RGBA").load()
    boxes = [(0, 0, im.width, im.height)] if index is None else [
        (v["x"], v["y"], v["x"] + v["w"] * v["frames"], v["y"] + v["h"]) for k, v in sorted(index.items()) if k in ids]
    return sum(1 for x0, y0, x1, y1 in boxes for y in range(y0, y1) for x in range(x0, x1)
               if p[x, y][3] >= 128 and is_fringe(p[x, y]))

def magenta_ids(manifest, layouts):
    """Ids of the sprites cut from magenta-ground sheets, the ones that must be free of fringe."""
    return {m["id"] for m in manifest if m["sheet"] not in layouts or layouts[m["sheet"]]["bg"] == MAGENTA}


def find_sprites(img, grow=1, min_pixels=150, is_bg=is_bg, cell=4, bands=None, absorb=False):
    """Bounding boxes (left, top, right, bottom) of the sprites in reading order. With bands (y values that cut the sheet into
    rows) the order is band, then left to right; with absorb a box lying wholly inside another is dropped as part of it."""
    w, h = img.size
    px = img.load()
    cw, ch = (w + cell - 1) // cell, (h + cell - 1) // cell
    small = Image.new("L", (cw, ch), 0)
    sp = small.load()
    for y in range(h):
        for x in range(w):
            if not is_bg(px[x, y]):
                sp[x // cell, y // cell] = 255
    dil = small.filter(ImageFilter.MaxFilter(2 * grow + 1)).load()
    label = [[0] * cw for _ in range(ch)]
    boxes, n = {}, 0
    for sy in range(ch):
        for sx in range(cw):
            if dil[sx, sy] and not label[sy][sx]:
                n += 1
                label[sy][sx] = n
                q = deque([(sx, sy)])
                while q:
                    cx, cy = q.popleft()
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < cw and 0 <= ny < ch and dil[nx, ny] and not label[ny][nx]:
                            label[ny][nx] = n
                            q.append((nx, ny))
    count = {}
    for y in range(h):
        row = label[y // cell]
        for x in range(w):
            k = row[x // cell]
            if k and not is_bg(px[x, y]):
                b = boxes.get(k)
                if b is None:
                    boxes[k] = [x, y, x + 1, y + 1]
                else:
                    if x < b[0]: b[0] = x
                    if y < b[1]: b[1] = y
                    if x + 1 > b[2]: b[2] = x + 1
                    if y + 1 > b[3]: b[3] = y + 1
                count[k] = count.get(k, 0) + 1
    found = [tuple(b) for k, b in boxes.items() if count[k] >= min_pixels]
    if absorb:
        found = [b for b in found if not any(o != b and o[0] <= b[0] and o[1] <= b[1] and o[2] >= b[2] and o[3] >= b[3] for o in found)]
    if bands:
        return sorted(found, key=lambda b: (sum(1 for y in bands if y <= (b[1] + b[3]) / 2), b[0], b[1]))
    heights = sorted(b[3] - b[1] for b in found)
    med = heights[len(heights) // 2] if heights else 1
    found.sort(key=lambda b: (b[1] + b[3]) / 2)
    rows, cur = [], []
    for b in found:
        yc = (b[1] + b[3]) / 2
        if cur and yc - sum((c[1] + c[3]) / 2 for c in cur) / len(cur) > 0.5 * med:
            rows.append(cur)
            cur = []
        cur.append(b)
    if cur:
        rows.append(cur)
    return [b for r in rows for b in sorted(r, key=lambda b: b[0])]


def cut(img, box, is_bg=is_bg, clean=True):
    im = img.crop(box).convert("RGBA")
    p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if is_bg(p[x, y]):
                p[x, y] = (0, 0, 0, 0)
    return despill(im) if clean else im  # the canvas keeps its size, so no anchor moves when a fringe goes


def stats(im):
    p, tot, dirt, blue, grey = im.load(), 0, 0, 0, 0
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = p[x, y]
            if a < 128:
                continue
            tot += 1
            if r > g > b and r - b > 60 and 120 < r < 225:
                dirt += 1
            if b > r + 50 and b > g + 10:
                blue += 1
            if abs(r - g) < 18 and abs(g - b) < 22 and 140 < r < 235:
                grey += 1
    full = im.width * im.height
    return {"fill": tot / full, "dirt": dirt / max(tot, 1), "blue": blue / max(tot, 1), "grey": grey / max(tot, 1)}


def open_edges(im, kind):
    """Which of N, E, S, W carry road (dirt) or river (water) along the tile's edge. The model does not centre its paths, so the
    whole edge line (a few pixels inside the border, corners left out) is scanned for a run of the right colour."""
    p, w, h, out = im.load(), im.width, im.height, ""
    inset = max(12, min(w, h) // 10)
    lines = {"N": [(x, inset) for x in range(w // 6, w - w // 6)], "S": [(x, h - 1 - inset) for x in range(w // 6, w - w // 6)],
             "W": [(inset, y) for y in range(h // 6, h - h // 6)], "E": [(w - 1 - inset, y) for y in range(h // 6, h - h // 6)]}
    for e in EDGES:
        hit = 0
        for x, y in lines[e]:
            r, g, b, a = p[x, y]
            if kind == "road":
                hit += 150 <= r <= 240 and 100 <= g <= 175 and 40 <= b <= 125 and g - b >= 25 and r - g >= 30
            else:
                hit += b >= 140 and b > r + 70 and b > g + 15
        if hit > len(lines[e]) * 0.14:
            out += e
    return out


def name_for(kind, edges):
    s = set(edges)
    if kind == "road":
        if s == {"E", "W"}: return "road_h"
        if s == {"N", "S"}: return "road_v"
        if len(s) == 2 and s <= set("NESW") and not (s == {"N", "S"} or s == {"E", "W"}):
            return "road_corner_" + "".join(sorted(s, key=lambda c: "NS".find(c) < 0)).lower()
        if len(s) == 3:
            return "road_t_" + [e for e in EDGES if {"N": "S", "S": "N", "E": "W", "W": "E"}[e] not in s][0].lower()
        if len(s) == 4: return "road_cross"
        if len(s) == 1: return "road_end_" + edges.lower()
    else:
        if s == {"E", "W"}: return "river_h"
        if s == {"N", "S"}: return "river_v"
        if len(s) == 2:
            return "river_bend_" + "".join(sorted(s, key=lambda c: "NS".find(c) < 0)).lower()
    return None


def rotate(im, k):  # k quarter turns clockwise
    for _ in range(k % 4):
        im = im.transpose(Image.ROTATE_270)
    return im


def terrain(img, notes):
    """Terrain sprites by kind: tiles are named from their open edges; the rest in reading order."""
    boxes = find_sprites(img)
    tiles, others = [], []
    for b in boxes:
        im = cut(img, b)
        st = stats(im)
        square = 0.8 < im.width / im.height < 1.25 and st["fill"] > 0.8
        (tiles if square else others).append((im, st))
    got, fog, ends = {}, [], []
    for im, st in tiles:
        if st["dirt"] > 0.12:
            n = name_for("road", open_edges(im, "road"))
            got[n or "road_?%d" % len(got)] = im
        elif st["blue"] > 0.12:
            edges = open_edges(im, "river")
            n = name_for("river", edges)
            (got.__setitem__(n, im) if n else ends.append((im, edges)))
        elif st["grey"] > 0.1:
            fog.append(im)
        else:
            notes.append("terrain tile not recognised (%dx%d); skipped" % im.size)
    # river tiles that are not a plain straight or bend: one open edge is the waterfall source, the pool with the fewest
    # open edges is the mouth, anything else (an S-curve) is kept as a wiggle variant
    single = [t for t in ends if len(t[1]) <= 1]
    rest = sorted((t for t in ends if len(t[1]) > 1), key=lambda t: len(t[1]))
    if single:
        got["river_source"] = single[0][0]
    if rest:
        got["river_mouth"] = rest[0][0]
        for n, (im, _) in enumerate(rest[1:], 1):
            got["river_wiggle" if n == 1 else "river_wiggle_%d" % n] = im
    for ids, kind in ((ROAD_IDS, "road"), (RIVER_IDS, "river")):
        for n in ids:
            if n in got:
                continue
            want = name_for(kind, "")  # placeholder so the signature is used
            src = None
            for k in (1, 2, 3):
                for m, im in list(got.items()):
                    e = open_edges(im, kind) if m.split("_")[0] == kind else None
                    if e is None:
                        continue
                    r = "".join(sorted({EDGES[(EDGES.index(c) + k) % 4] for c in e}, key=EDGES.index))
                    if name_for(kind, r) == n:
                        src = rotate(im, k)
                        break
                if src:
                    break
            if src:
                got[n] = src
                notes.append("%s derived by rotating another tile" % n)
            else:
                notes.append("%s is missing and could not be derived" % n)
    extra = sorted(n for n in got if n.startswith("river_wiggle"))
    out = [(n, [got[n]]) for n in ROAD_IDS + RIVER_IDS + ["river_source", "river_mouth"] + extra if n in got]
    for (im, st), n in zip(others[:3], ("gauge_low", "gauge_mid", "gauge_high")):
        out.append((n, [im]))
    if len(others) > 3:
        out.append(("question_mark", [others[3][0]]))
    if fog:
        out.append(("fog", fog))
    return out


def load_layouts(folder):
    """Layout files (folder/<sheet>.json) as {sheet: {"ids": [(id, frames)], "bg": test, "grow": [...], "min_pixels": N}}."""
    out = {}
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not fn.endswith(".json"):
            continue
        name = fn[:-5]
        with open(os.path.join(folder, fn)) as fh:
            d = json.load(fh)
        ids = [(e, 1) if isinstance(e, str) else (e[0], int(e[1])) for e in d["ids"]]
        if len(set(i for i, _ in ids)) != len(ids):
            raise SystemExit("%s: duplicate id in the layout" % fn)
        bg = d.get("background", MAGENTA)
        if bg != MAGENTA:
            bg = (tuple(int(bg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)), int(d.get("tolerance", 12)))
        out[name] = {"ids": ids, "bg": bg, "grow": d.get("grow", [1, 2, 3, 0]), "min_pixels": d.get("min_pixels", 150), "cell": d.get("cell", 4),
                     "bands": d.get("bands"), "absorb": bool(d.get("absorb")), "grids": d.get("grids", []), "atlas": d.get("atlas", "atlas")}
    return out

def test_bg_colour(bg):
    return (255, 0, 255) if bg == MAGENTA else bg[0]

def sheet_sprites(name, img, notes, layout=None):
    if layout is None and name == "terrain":
        return terrain(img, notes)
    ids = layout["ids"] if layout else LAYOUT[name]
    test, min_pixels = (bg_test(layout["bg"]), layout["min_pixels"]) if layout else (is_bg, 150)
    want = sum(f for _, f in ids)
    cells, found_img = [], img
    for g in (layout["grids"] if layout else []):  # touching tiles: cut by the stated bounds, then the sheet there is blanked
        for y0, y1 in g["rows"]:
            for x0, x1 in g["cols"]:
                cells.append((x0, y0, x1, y1))
        found_img = found_img.copy()
        found_img.paste(Image.new("RGBA", (g["cols"][-1][1] - g["cols"][0][0], g["rows"][-1][1] - g["rows"][0][0]),
                                  (test_bg_colour(layout["bg"]) + (255,))), (g["cols"][0][0], g["rows"][0][0]))
    for grow in (layout["grow"] if layout else (1, 2, 3, 0)):  # how far apart pieces of one sprite may be; touching sprites need less
        boxes = find_sprites(found_img, grow=grow, min_pixels=min_pixels, is_bg=test, cell=layout["cell"] if layout else 4,
                             bands=layout["bands"] if layout else None, absorb=bool(layout and layout["absorb"]))
        if len(boxes) + len(cells) == want:
            break
    else:
        raise SystemExit("%s: found %d sprites, expected %d (see art/PROMPTS.md); check the sheet" % (name, len(boxes) + len(cells), want))
    notes.append("%s: found %d sprites, as expected" % (name, want))
    trimmed = []
    for c in cells:
        sub = img.crop(c).convert("RGBA")
        inner = Image.new("L", sub.size, 0)
        ip, sp = inner.load(), sub.load()
        for y in range(sub.height):
            for x in range(sub.width):
                if not test(sp[x, y]):
                    ip[x, y] = 255
        bb = inner.getbbox()
        trimmed.append((c[0] + bb[0], c[1] + bb[1], c[0] + bb[2], c[1] + bb[3]))
    boxes = trimmed + list(boxes)
    out, i = [], 0
    for sid, frames in ids:
        out.append((sid, [cut(img, b, test, test is is_bg) for b in boxes[i:i + frames]]))
        i += frames
    return out


def normalise(items, name, notes):
    """Give every frame of a sprite the same canvas, anchored at the bottom centre; villagers and tiles share one size."""
    def pad(frames, cw, ch):
        res = []
        for f in frames:
            c = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            c.paste(f, ((cw - f.width) // 2, ch - f.height))
            res.append(c)
        return res
    if name == "villagers":
        cw = max(f.width for _, fr in items for f in fr)
        ch = max(f.height for _, fr in items for f in fr)
        return [(s, pad(fr, cw, ch)) for s, fr in items]
    if name == "terrain":
        tile = [fr[0] for s, fr in items if s.startswith(("road_", "river_")) or s == "fog"] + [f for s, fr in items if s == "fog" for f in fr]
        tw = sorted(f.width for f in tile)[len(tile) // 2]
        th = sorted(f.height for f in tile)[len(tile) // 2]
        out = []
        for s, fr in items:
            if s.startswith(("road_", "river_")) or s == "fog":
                out.append((s, [f.resize((tw, th), Image.NEAREST) for f in fr]))
            else:
                out.append((s, pad(fr, max(f.width for f in fr), max(f.height for f in fr))))
        return out
    return [(s, pad(fr, max(f.width for f in fr), max(f.height for f in fr))) for s, fr in items]


def contact_sheet(items, path, cols=10, cell=150):
    """Write a labelled contact sheet (every sprite's first frame on its cell, the id below) for a human to check the layout."""
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 14)), (40, 40, 60))
    d = ImageDraw.Draw(sheet)
    for n, (sid, frames) in enumerate(items):
        x, y = (n % cols) * cell, (n // cols) * (cell + 14)
        im = frames[0].copy()
        im.thumbnail((cell - 8, cell - 8), Image.NEAREST if max(im.size) < cell - 8 else Image.LANCZOS)
        sheet.paste(im, (x + (cell - im.width) // 2, y + 2 + cell - 8 - im.height), im)
        d.rectangle((x, y, x + cell - 1, y + cell + 13), outline=(90, 90, 120))
        d.text((x + 3, y + cell - 4), "%d %s" % (n + 1, sid), fill=(255, 255, 120))
    sheet.save(path, optimize=True)

def downscale(im, scale, clean=True):
    if scale == 1:
        return im
    size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
    im = im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    return despill(im) if clean else im


def shelf_pack(strips, width=2048, gap=2):
    x = y = row_h = 0
    pos = {}
    for sid, im in sorted(strips, key=lambda t: (-t[1].height, t[0])):
        if x + im.width > width:
            x, y, row_h = 0, y + row_h + gap, 0
        pos[sid] = (x, y)
        x += im.width + gap
        row_h = max(row_h, im.height)
    return pos, y + row_h


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sheets", required=True, help="folder with villagers.png stations.png terrain.png farm.png icons.png and the layout sheets")
    ap.add_argument("--scale", type=float, default=0.5, help="resize factor for the packed sprites (default 0.5)")
    ap.add_argument("--colors", type=int, default=255, help="palette size of the packed atlas, 0 for full colour (default 255)")
    ap.add_argument("--out", default=ROOT, help="repository root to write art/ and web/assets/ into (default: this repository)")
    ap.add_argument("--layouts", default=os.path.join(ROOT, "art", "layouts"), help="folder of <sheet>.json layout files")
    ap.add_argument("--contact", help="write a labelled contact sheet PNG of the layout-file sheets to this path")
    ap.add_argument("--only", help="comma-separated sheet names to pack (default: the five built-in sheets, then every layout)")
    a = ap.parse_args(argv)
    layouts = load_layouts(a.layouts)
    names = a.only.split(",") if a.only else list(SHEETS) + sorted(n for n in layouts if n not in SHEETS)
    notes, all_items, manifest = [], [], []
    for name in names:
        if name not in LAYOUT and name != "terrain" and name not in layouts:
            raise SystemExit("unknown sheet %s: no built-in layout and no %s.json in %s" % (name, name, a.layouts))
        path = os.path.join(a.sheets, name + ".png")
        if not os.path.exists(path):
            raise SystemExit("missing sheet: " + path)
        lay = layouts.get(name)
        items = normalise(sheet_sprites(name, Image.open(path).convert("RGBA"), notes, lay), name, notes)
        clean = lay is None or lay["bg"] == MAGENTA
        if a.contact and lay:
            contact_sheet(items, a.contact)
        for sid, frames in items:
            all_items.append((sid, [downscale(f, a.scale, clean) for f in frames]))
            manifest.append({"id": sid, "sheet": name, "atlas": lay["atlas"] if lay else "atlas", "frames": len(frames), "status": "generated"})
    if len(set(m["id"] for m in manifest)) != len(manifest):
        raise SystemExit("duplicate sprite id across sheets")
    spr = os.path.join(a.out, "art", "sprites")
    os.makedirs(spr, exist_ok=True)
    for f in os.listdir(spr):
        if f.endswith(".png"):
            os.remove(os.path.join(spr, f))
    strips = {}
    atlas_of = {m["id"]: m["atlas"] for m in manifest}
    for sid, frames in all_items:
        for n, f in enumerate(frames, 1):
            g = f.quantize(colors=a.colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) if a.colors else f
            g.save(os.path.join(spr, "%s_%d.png" % (sid, n)), optimize=True)
        w, h = frames[0].size
        strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for n, f in enumerate(frames):
            strip.paste(f, (n * w, 0))
        strips.setdefault(atlas_of[sid], []).append((sid, strip))
    assets = os.path.join(a.out, "web", "assets")
    os.makedirs(assets, exist_ok=True)
    frames_of = {m["id"]: m["frames"] for m in manifest}
    indexes, report = {}, []
    for aname in sorted(strips):  # one atlas per name, each with its own palette, so adding a sheet never shifts another atlas's colours
        pos, height = shelf_pack(strips[aname])
        atlas = Image.new("RGBA", (2048, height), (0, 0, 0, 0))
        index = {}
        for sid, strip in strips[aname]:
            x, y = pos[sid]
            atlas.paste(strip, (x, y))
            n = frames_of[sid]
            index[sid] = {"x": x, "y": y, "w": strip.width // n, "h": strip.height, "frames": n}
        if a.colors:  # a palette PNG with transparency: pixel art needs few colours and the 1 MB asset budget needs the saving
            atlas = atlas.quantize(colors=a.colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        atlas.save(os.path.join(assets, aname + ".png"), optimize=True)
        with open(os.path.join(assets, aname + ".json"), "w") as fh:
            json.dump(index, fh, indent=1, sort_keys=True)
            fh.write("\n")
        indexes[aname] = index
        report.append("%s 2048x%d (%d KB, %d sprites)" % (aname, height, os.path.getsize(os.path.join(assets, aname + ".png")) // 1024, len(index)))
    with open(os.path.join(a.out, "art", "manifest.json"), "w") as fh:
        json.dump({"assets": manifest}, fh, indent=1)
        fh.write("\n")
    print("%d sprites, %d frames; atlases: %s" % (len(manifest), sum(m["frames"] for m in manifest), "; ".join(report)))
    for n in notes:
        print("note: " + n)
    ids = magenta_ids(manifest, layouts)
    for aname, index in sorted(indexes.items()):
        bad = fringe_count(Image.open(os.path.join(assets, aname + ".png")), index, ids)
        if bad:
            raise SystemExit("%d opaque magenta or pink-fringed pixels remain in %s.png" % (bad, aname))

if __name__ == "__main__":
    main()
