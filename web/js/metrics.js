/* metrics.js - the sizes the sprites are drawn at, in one table (spec 07). Heights are in map units, drawn bottom-centre anchored from
 * the sprite's atlas cell; boxes are { w, h }. No draw function carries a bare sprite size: it names one of these. Loaded before art.js. */
export const Metrics = (function () {
  'use strict';

  var H = {
    villager: 22,          // the cell that holds the tallest figure (the guard's spear); the others stand shorter in it
    cookpot: 26, fish: 6,
    note: 8, runGlow: 7,   // a step's note on the quest board, and the glow under a running one
    millWheel: 62, millLamps: 10,
    gate: 84, gateOpen: 26, bell: 32,
    banner: 22, emblem: 14,
    selectRing: 24, gauge: 28,
    scarecrow: 26, sheaf: 12, wateringCan: 10,
    questionMax: 20,       // the question mark on a fog panel is as tall as the panel up to this
    sparkle: 16, bellWaves: 22, smoke: 24,
    board: null            // the idle notice board is as tall as the board's box (art.drawBoard passes h)
  };

  var BOX = {
    scroll: { w: 12, h: 11 }, seal: { w: 7, h: 6 },       // a recent-run scroll, and the wax seal on it
    houseSprite: { w: 26 }                                 // the hamlet house sprite's width (its height is the hamlet's)
  };

  // Where things stand inside a village (village-local units, 200 x 150). village.js draws at these positions and the layout test checks
  // them, so there is one source of truth. Items that stand in a spot (a farmer, a cook) are given by their feet.
  var VW = 200, VH = 150;
  var L = {
    label: { x: 6, y: 8 }, board: { x: 6, y: 16, w: 80, h: 42 }, tavern: { x: 92, y: 16, w: 58, h: 40 },
    banner: { x: 150, y: 15, w: 46, h: 8 }, crier: { x: 178, y: 62 }, emblem: { x: 158, y: 62 }, gateOpen: { x: 178, y: 146 },
    props: { x: 6, y: 66, w: 188, h: 78 }, parcel: { x: 150, y: 138, w: 12, h: 10 }, resters: [{ x: 104, y: 62 }, { x: 136, y: 62 }]
  };
  L.field = function (i) { return { x: 8 + (i % 6) * 30, y: i < 6 ? 64 : 90, w: 26, h: 20 }; };         // twelve fields: two rows of six
  L.pot = function (i) { return { x: 6 + i * 34 + 6, y: 134 }; };                                          // a cauldron's feet; its cook stands 9 to the right
  L.pond = function (k) { return { x: 110 + k * 40, y: 118, w: 38, h: 16 }; };
  L.scroll = function (i) { return { x: 6 + i * 12, y: 139 }; };

  // The boxes a village draws, for the layout test. opts: { fields, pots, ponds, scrolls, idle, halted }. Each item has a group: two items of
  // one group may overlap (a cook at its cauldron, a farmer on their field); items of different groups may not. A sprite item says which
  // sprite, its feet (x centre, y bottom) and height: the test turns that into the sprite's opaque bounds.
  function villageBoxes(o) {
    var out = [];
    function box(group, kind, b) { out.push({ group: group, kind: kind, x: b.x, y: b.y, w: b.w, h: b.h }); }
    function sprite(group, kind, id, x, y, h) { out.push({ group: group, kind: kind, sprite: id, cx: x, by: y, height: h }); }
    box('board', 'board', L.board);
    if (o.idle || o.halted) {
      box('tavern', 'tavern', L.tavern);
      L.resters.forEach(function (r, i) { sprite('tavern', 'rester', 'rester_sit', r.x, r.y, H.villager); });
    }
    sprite('banner', 'banner', 'banner_ok', L.banner.x + L.banner.w / 2, L.banner.y + 9, H.banner);
    if (o.parcel) box('parcel', 'parcel', L.parcel);
    box('banner', 'plaque', { x: L.banner.x, y: L.banner.y + 10, w: L.banner.w, h: 7 });
    sprite('emblem', 'emblem', 'emblem_merge', L.emblem.x, L.emblem.y, H.emblem);
    sprite('crier', 'crier', 'crier_idle', L.crier.x, L.crier.y, H.villager);
    if (o.halted) sprite('gateopen', 'gate_open', 'gate_open', L.gateOpen.x, L.gateOpen.y, H.gateOpen);
    for (var i = 0; i < Math.min(o.fields || 0, 12); i++) {
      var f = L.field(i);
      box('field' + i, 'field', f);
      sprite('field' + i, 'farmer', 'farmer_work', f.x + f.w - 12, f.y + f.h, H.villager);              // the farmer stands on their field, by design
    }
    for (var p = 0; p < Math.min(o.pots || 0, 3); p++) {
      var q = L.pot(p);
      sprite('pot' + p, 'cookpot', 'cookpot_running', q.x, q.y + 1, H.cookpot);
      sprite('pot' + p, 'cook', 'cook_stir', q.x + 9, q.y, H.villager);
    }
    for (var k = 0; k < Math.min(o.ponds || 0, 2); k++) {
      var d = L.pond(k);
      box('pond' + k, 'pond', { x: d.x + d.w * 0.15, y: d.y - d.h * 0.5, w: d.w * 0.85, h: d.h * 1.55 });
      sprite('pond' + k, 'fisher', 'fisher_reel', d.x + 12, d.y + d.h, H.villager);
    }
    for (var s = 0; s < Math.min(o.scrolls || 0, 12); s++) {
      var r = L.scroll(s);
      box('scroll' + s, 'scroll', { x: r.x - 1, y: r.y, w: BOX.scroll.w, h: BOX.scroll.h });
    }
    return out;
  }

  // The map's fixed stations (1000 x 700 map units): the mill, the granary and the river. main.js draws them here, the scenery layout keeps clear of them.
  var MAP = { w: 1000, h: 700, mill: { x: 392, y: 300, w: 56, h: 44 }, granary: { x: 552, y: 300, w: 56, h: 44 }, river: { x0: 240, x1: 760, y: 372, h: 26 } };

  return { H: H, BOX: BOX, L: L, MAP: MAP, VW: VW, VH: VH, villageBoxes: villageBoxes };
})();
