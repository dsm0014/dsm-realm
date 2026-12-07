/* layout.js - where villages and hamlets stand on the 1000 x 700 map (spec 04). Pure: no canvas, no DOM. Loaded before app.js. */
var Layout = (function () {
  'use strict';

  var MAX_RING = 8;                       // repos beyond this become hamlet houses
  var VW = 200, VH = 150, VS_BIG = 1.3, TOP = 48;   // one village, in map units

  // Ring villages for the first MAX_RING repos; hamlet houses for the rest, HAM_COLS to a row, rows stacked upward from
  // the bottom edge. Extra rows shrink the ring so nothing overlaps (20 and 50 repositories, spec 04).
  var HAM_COLS = 12, HAM_W = 78, HAM_H = 30, HAM_STEP = 82, HAM_ROW = 32, HAM_BOTTOM = 664;
  function layoutMap(list) {
    var n = Math.min(list.length, MAX_RING), ring = [], hamlets = [];
    var extra = Math.max(0, list.length - MAX_RING), rows = Math.ceil(extra / HAM_COLS);
    var vs = n <= 3 ? 1.35 : n <= 4 ? VS_BIG : rows >= 2 ? 0.85 : 1;   // few villages: larger so sprites read; big fleets: smaller
    var laneY = rows ? HAM_BOTTOM - (rows - 1) * HAM_ROW - 6 : null;
    var ccy = n <= 4 ? 350 : 340, ry = n <= 4 ? 200 : 215;     // the top village stays below the 40-unit curfew banner (TOP)
    if (rows) {
      var bottom = laneY - 4;
      ccy = Math.min(ccy, (TOP + bottom) / 2);
      ry = Math.max(110, Math.min(ry, (bottom - TOP) / 2 - VH * vs / 2));
    }
    list.forEach(function (rep, i) {
      if (i < MAX_RING) {
        var a = -Math.PI / 2 + (2 * Math.PI * i) / n;
        var cx = 500 + 370 * Math.cos(a), cy = ccy + ry * Math.sin(a);
        ring.push({ rep: rep, x: cx - VW * vs / 2, y: cy - VH * vs / 2, cx: cx, cy: cy, s: vs });
      } else {
        var k = i - MAX_RING, col = k % HAM_COLS, row = Math.floor(k / HAM_COLS);
        var left = (1000 - (HAM_COLS * HAM_STEP - (HAM_STEP - HAM_W))) / 2;
        var hx = left + col * HAM_STEP, hy = HAM_BOTTOM - row * HAM_ROW;
        hamlets.push({ rep: rep, x: hx, y: hy, w: HAM_W, h: HAM_H, cx: hx + HAM_W / 2, cy: hy + HAM_H / 2 });
      }
    });
    return { ring: ring, hamlets: hamlets, laneY: laneY };
  }

  // Dependency graph for the quest board (spec 10), in village-local units. Notes are laid out in columns by dependency depth: a step
  // sits one column right of its deepest dependency, and rows within a column keep the order of the plan. At most MAX_NOTES steps are
  // drawn (the first ones); `more` counts the rest. Each node says which entry of `steps` it came from (`src`) for its tooltip.
  // Steps without an id are ignored, a repeated id keeps its first step, and a dependency cycle cannot hang the layout (the steps
  // in a cycle just get the depth reached when the cycle is noticed).
  var MAX_NOTES = 12;
  function boardGraph(steps, stateOf) {
    var list = [], at = {};
    (Array.isArray(steps) ? steps : []).forEach(function (s, i) {
      if (!s || typeof s !== 'object' || s.id === undefined || s.id === null || at[String(s.id)] !== undefined) return;
      at[String(s.id)] = list.length;
      list.push({ id: String(s.id), s: s, src: i });
    });
    var more = Math.max(0, list.length - MAX_NOTES);
    list = list.slice(0, MAX_NOTES);
    var byId = {}, depth = {}, busy = {}, cols = {}, maxD = 0, nodes = [], edges = [], idx = {};
    list.forEach(function (e) { byId[e.id] = e; });
    function deps(e) { return (Array.isArray(e.s.deps) ? e.s.deps : []).map(String).filter(function (p) { return byId[p] && p !== e.id; }); }
    function d(e) {
      if (depth[e.id] !== undefined) return depth[e.id];
      if (busy[e.id]) return 0;                     // a cycle: stop here
      busy[e.id] = true;
      var best = 0;
      deps(e).forEach(function (p) { best = Math.max(best, d(byId[p]) + 1); });
      busy[e.id] = false;
      depth[e.id] = best;
      return best;
    }
    list.forEach(function (e) {
      var k = d(e);
      (cols[k] = cols[k] || []).push(e.id);
      maxD = Math.max(maxD, k);
    });
    list.forEach(function (e, n) {
      var k = depth[e.id], col = cols[k], j = col.indexOf(e.id);
      idx[e.id] = n;
      nodes.push({ x: 12 + (maxD ? k * 62 / maxD : 31), y: 36 + (j + 0.5) * 16 / col.length, state: stateOf(e.s), src: e.src, id: e.id });
    });
    list.forEach(function (e) { deps(e).forEach(function (p) { edges.push([idx[p], idx[e.id]]); }); });
    return { nodes: nodes, edges: edges, more: more };
  }

  return { boardGraph: boardGraph, MAX_NOTES: MAX_NOTES, layoutMap: layoutMap, MAX_RING: MAX_RING, VW: VW, VH: VH, HAM_COLS: HAM_COLS };
})();
// global for the other modules and tests
globalThis.Layout = Layout;
