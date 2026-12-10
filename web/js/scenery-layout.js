/* scenery-layout.js - where the decoration stands on the map (spec 08). Pure: no canvas, no DOM, no atlas, so a test can run it under Node.
 * The positions come from the repository names (FNV-1a hash into a seeded generator) and the map layout, never from Math.random or the
 * clock, so a map is the same on every reload and every machine. Decoration keeps clear of every hit region (a village panel, a hamlet,
 * the mill, the granary, the river and its gauge, the curfew strip) and of the roads, and carries no meaning, tooltip or region.
 */
export const SceneryLayout = (function () {
  'use strict';

  // Sprite aspect (w, h in atlas pixels) of every id placed here, so the layout needs no atlas; tests/test_scenery.py checks it against
  // web/assets/scenery.json. Quoted ids so tools/check_sprite_ids.py checks them against art/manifest.json.
  var ASPECT = {
    'tree_oak': [70, 86], 'tree_pine': [58, 90], 'tree_autumn': [70, 87], 'tree_blossom': [70, 86], 'dead_tree': [49, 50],
    'bush_1': [44, 34], 'bush_2': [46, 36], 'bush_4': [42, 36], 'bush_5': [44, 28],
    'flower_mixed': [40, 26], 'flower_yellow': [29, 31], 'flower_blue': [33, 29], 'flower_white': [30, 30], 'flower_pink': [30, 29], 'flower_red': [29, 33],
    'rock_1': [29, 24], 'rock_2': [27, 26], 'rock_4': [44, 26], 'rock_pile': [51, 34], 'rock_mossy': [25, 20],
    'lamp_post': [44, 84], 'signpost': [51, 80], 'barrel': [28, 36], 'crate': [28, 30], 'bench': [38, 28], 'well': [58, 84],
    'castle': [170, 184], 'tower_wizard': [78, 182]
  };
  // Heights in map units, by kind. A closed village has no flowers and gets bare trees.
  var KINDS = {
    tree: [['tree_oak', 54], ['tree_pine', 62], ['tree_autumn', 51], ['tree_blossom', 49]],
    bush: [['bush_1', 22], ['bush_2', 22], ['bush_4', 20], ['bush_5', 18]],
    flower: [['flower_mixed', 15], ['flower_yellow', 16], ['flower_blue', 15], ['flower_white', 15], ['flower_pink', 15], ['flower_red', 16]],
    rock: [['rock_1', 15], ['rock_2', 15], ['rock_4', 14], ['rock_pile', 19], ['rock_mossy', 14]],
    prop: [['lamp_post', 43], ['signpost', 38], ['barrel', 20], ['crate', 19], ['bench', 18], ['well', 40]],
    dead: [['dead_tree', 46]]
  };
  var MIX = ['tree', 'tree', 'tree', 'bush', 'bush', 'bush', 'flower', 'flower', 'rock', 'rock', 'prop'];
  var MIX_CLOSED = ['dead', 'dead', 'bush', 'rock', 'rock', 'rock', 'prop'];
  var VW = 200, VH = 150;
  var TOP = 46;                                   // below the curfew strip (the strip is 40 units tall)
  var PER_VILLAGE = 8, EXTRA = 12, LANDMARKS = [['castle', 58, 148, 96], ['tower_wizard', 952, 150, 104]];

  function hash(s) {                              // FNV-1a, 32 bit
    var h = 0x811c9dc5;
    s = String(s);
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }
  function rng(seed) {                            // mulberry32
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function r1(v) { return Math.round(v * 10) / 10; }

  function box(id, x, y, h) {                     // bottom-centre anchor (x, y), h tall
    var a = ASPECT[id], w = h * a[0] / a[1];
    return { id: id, x: r1(x), y: r1(y), h: h, w: r1(w), bx: x - w / 2, by: y - h, bw: w, bh: h };
  }
  function hits(a, b, m) { return a.x < b.x + b.w + m && b.x < a.x + a.w + m && a.y < b.y + b.h + m && b.y < a.y + a.h + m; }
  function inflate(r, m) { return { x: r.x - m, y: r.y - m, w: r.w + 2 * m, h: r.h + 2 * m }; }

  // The rectangles decoration must stay out of, and the road segments, for a map layout (Layout.layoutMap) and the fixed stations (Metrics.MAP).
  function blockers(lay, map) {
    var rects = [{ x: 0, y: 0, w: map.w, h: TOP - 2 }];                       // curfew strip
    var segs = [], mx = map.mill.x + map.mill.w / 2, my = map.mill.y + map.mill.h / 2, gx = map.granary.x + map.granary.w / 2;
    lay.ring.forEach(function (v) {
      rects.push({ x: v.x, y: v.y, w: VW * v.s, h: VH * v.s });
      segs.push([v.cx, v.cy, mx, my], [v.cx, v.cy, gx, my]);
    });
    lay.hamlets.forEach(function (h) { rects.push({ x: h.x, y: h.y, w: h.w, h: h.h }); });
    if (lay.laneY !== null) segs.push([40, lay.laneY, 960, lay.laneY], [500, lay.laneY, mx, my], [500, lay.laneY, gx, my]);
    rects.push(inflate({ x: map.mill.x, y: map.mill.y, w: map.mill.w, h: map.mill.h + 16 }, 10));
    rects.push(inflate({ x: map.granary.x, y: map.granary.y, w: map.granary.w, h: map.granary.h + 4 }, 10));
    var r = map.river;
    rects.push({ x: r.x0 - 6, y: r.y - 6, w: r.x1 - r.x0 + 12, h: r.h + 50 });  // the river, its bank and the gauge below it
    return { rects: rects, segs: segs };
  }

  function nearSegment(b, segs, m) {              // is the box within m of a road segment? (sampled every 6 units)
    var e = inflate({ x: b.bx, y: b.by, w: b.bw, h: b.bh }, m);
    for (var i = 0; i < segs.length; i++) {
      var s = segs[i], len = Math.hypot(s[2] - s[0], s[3] - s[1]), n = Math.max(1, Math.ceil(len / 6));
      for (var k = 0; k <= n; k++) {
        var px = s[0] + (s[2] - s[0]) * k / n, py = s[1] + (s[3] - s[1]) * k / n;
        if (px >= e.x && px <= e.x + e.w && py >= e.y && py <= e.y + e.h) return true;
      }
    }
    return false;
  }

  function fits(b, bl, items, map) {
    if (b.bx < 4 || b.bx + b.bw > map.w - 4 || b.by < TOP || b.y > map.h - 6) return false;
    var r = { x: b.bx, y: b.by, w: b.bw, h: b.bh };
    for (var i = 0; i < bl.rects.length; i++) if (hits(r, bl.rects[i], 6)) return false;
    if (nearSegment(b, bl.segs, 6)) return false;
    for (var j = 0; j < items.length; j++) if (hits(r, { x: items[j].bx, y: items[j].by, w: items[j].bw, h: items[j].bh }, 1)) return false;
    return true;
  }

  function pickOne(r, mix) {
    var list = KINDS[mix[Math.floor(r() * mix.length)]];
    return list[Math.floor(r() * list.length)];
  }

  // Place the decoration. Each ring village gets a few items around its panel from its own name; the map gets a few more from a fixed
  // seed; the castle and the wizard tower stand in the top corners. Returns the items sorted back to front (by their feet).
  function place(lay, map) {
    var bl = blockers(lay, map), items = [];
    function tryAdd(it) { if (fits(it, bl, items, map)) { items.push(it); return true; } return false; }
    LANDMARKS.forEach(function (l) { items.push(box(l[0], l[1], l[2], l[3])); });
    lay.ring.forEach(function (v) {
      var r = rng(hash(v.rep.repo)), closed = v.rep.allowed === false, mix = closed ? MIX_CLOSED : MIX, want = PER_VILLAGE, m = 55;
      var w = VW * v.s, h = VH * v.s;
      for (var a = 0; a < 90 && want > 0; a++) {
        var k = pickOne(r, mix), x = v.x - m + r() * (w + 2 * m), y = v.y - m + r() * (h + 2 * m) + 20;
        if (tryAdd(box(k[0], x, y, k[1]))) want--;
      }
    });
    var g = rng(hash('realm'));
    for (var a = 0, want = EXTRA; a < 200 && want > 0; a++) {
      var k = pickOne(g, MIX), x = 8 + g() * (map.w - 16), y = TOP + g() * (map.h - TOP - 10);
      if (tryAdd(box(k[0], x, y, k[1]))) want--;
    }
    items.sort(function (p, q) { return p.y - q.y || p.x - q.x; });
    return items.map(function (i) { return { id: i.id, x: i.x, y: i.y, h: i.h, w: i.w }; });
  }

  // Flip flags for the ground tiles of one village (cols x rows), seeded by its name: 1 = mirrored left to right.
  function flips(name, n) {
    var r = rng(hash('ground:' + name)), out = [];
    for (var i = 0; i < n; i++) out.push(r() < 0.5 ? 1 : 0);
    return out;
  }

  return { hash: hash, rng: rng, place: place, blockers: blockers, flips: flips, ASPECT: ASPECT, TOP: TOP };
})();
