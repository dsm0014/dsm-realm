#!/usr/bin/env python3
"""Slice the five hand-made sprite sheets into sprites and pack them into one atlas.

    python3 tools/pack_atlas.py --sheets DIR [--scale 0.5]

DIR holds villagers.png, stations.png, terrain.png, farm.png and icons.png (the ChatGPT sheets from art/PROMPTS.md, sprites on
flat magenta). Each sprite is found by connected-component detection, not by a fixed grid, because the image model does not keep
to the grid it is given. Sprites are read in reading order and named from LAYOUT below; road and river tiles are named from
the edges they open to, and any missing orientation is derived by rotating one that exists (listed as "derived").

Writes art/sprites/<id>_<frame>.png, art/manifest.json, web/assets/atlas.png and web/assets/atlas.json
({id: {x, y, w, h, frames}}; frames sit left to right, each w wide; the sprite's anchor is its bottom centre).
Pillow is needed here only; the server and the web UI stay dependency-free. Offline: no network, no image API.
"""
import argparse, json, os, sys
from collections import deque
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEETS = ("villagers", "stations", "terrain", "farm", "icons")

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


def find_sprites(img, grow=1, min_pixels=150):
    """Bounding boxes (left, top, right, bottom) of the sprites in reading order."""
    w, h = img.size
    px = img.load()
    cell = 4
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


def cut(img, box):
    im = img.crop(box).convert("RGBA")
    p = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if is_bg(p[x, y]):
                p[x, y] = (0, 0, 0, 0)
    return im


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


def sheet_sprites(name, img, notes):
    if name == "terrain":
        return terrain(img, notes)
    want = sum(f for _, f in LAYOUT[name])
    for grow in (1, 2, 3, 0):  # how far apart pieces of one sprite may be; sprites that touch need a smaller number
        boxes = find_sprites(img, grow=grow)
        if len(boxes) == want:
            break
    else:
        raise SystemExit("%s: found %d sprites, expected %d (see art/PROMPTS.md); check the sheet" % (name, len(boxes), want))
    out, i = [], 0
    for sid, frames in LAYOUT[name]:
        out.append((sid, [cut(img, b) for b in boxes[i:i + frames]]))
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


def downscale(im, scale):
    if scale == 1:
        return im
    size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
    return im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def shelf_pack(strips, width=2048, gap=2):
    x = y = row_h = 0
    pos = {}
    for sid, im in sorted(strips, key=lambda t: -t[1].height):
        if x + im.width > width:
            x, y, row_h = 0, y + row_h + gap, 0
        pos[sid] = (x, y)
        x += im.width + gap
        row_h = max(row_h, im.height)
    return pos, y + row_h


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sheets", required=True, help="folder with villagers.png stations.png terrain.png farm.png icons.png")
    ap.add_argument("--scale", type=float, default=0.5, help="resize factor for the packed sprites (default 0.5)")
    ap.add_argument("--colors", type=int, default=255, help="palette size of the packed atlas, 0 for full colour (default 255)")
    a = ap.parse_args()
    notes, all_items, manifest = [], [], []
    for name in SHEETS:
        path = os.path.join(a.sheets, name + ".png")
        if not os.path.exists(path):
            raise SystemExit("missing sheet: " + path)
        items = normalise(sheet_sprites(name, Image.open(path).convert("RGBA"), notes), name, notes)
        for sid, frames in items:
            all_items.append((sid, [downscale(f, a.scale) for f in frames]))
            manifest.append({"id": sid, "sheet": name, "frames": len(frames), "status": "generated"})
    spr = os.path.join(ROOT, "art", "sprites")
    os.makedirs(spr, exist_ok=True)
    for f in os.listdir(spr):
        if f.endswith(".png"):
            os.remove(os.path.join(spr, f))
    strips = []
    for sid, frames in all_items:
        for n, f in enumerate(frames, 1):
            g = f.quantize(colors=a.colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) if a.colors else f
            g.save(os.path.join(spr, "%s_%d.png" % (sid, n)), optimize=True)
        w, h = frames[0].size
        strip = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
        for n, f in enumerate(frames):
            strip.paste(f, (n * w, 0))
        strips.append((sid, strip))
    pos, height = shelf_pack(strips)
    atlas = Image.new("RGBA", (2048, height), (0, 0, 0, 0))
    index = {}
    for sid, strip in strips:
        x, y = pos[sid]
        atlas.paste(strip, (x, y))
        n = next(m["frames"] for m in manifest if m["id"] == sid)
        index[sid] = {"x": x, "y": y, "w": strip.width // n, "h": strip.height, "frames": n}
    assets = os.path.join(ROOT, "web", "assets")
    os.makedirs(assets, exist_ok=True)
    if a.colors:  # a palette PNG with transparency: pixel art needs few colours and the 1 MB asset budget needs the saving
        atlas = atlas.quantize(colors=a.colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    atlas.save(os.path.join(assets, "atlas.png"), optimize=True)
    with open(os.path.join(assets, "atlas.json"), "w") as fh:
        json.dump(index, fh, indent=1, sort_keys=True)
    with open(os.path.join(ROOT, "art", "manifest.json"), "w") as fh:
        json.dump({"assets": manifest}, fh, indent=1)
    kb = os.path.getsize(os.path.join(assets, "atlas.png")) // 1024
    print("%d sprites, %d frames, atlas 2048x%d (%d KB)" % (len(manifest), sum(m["frames"] for m in manifest), height, kb))
    for n in notes:
        print("note: " + n)


if __name__ == "__main__":
    main()
