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

  // Dependency graph for the quest board, in village-local units: columns by depth, rows within a column.
  function boardGraph(steps, stateOf) {
    var byId = {}, depth = {}, cols = {}, nodes = [], edges = [], idx = {}, maxD = 0;
    steps.forEach(function (s) { if (s.id !== undefined && s.id !== null) byId[s.id] = s; });
    var ids = Object.keys(byId);
    function d(id, seen) {
      if (depth[id] !== undefined) return depth[id];
      if (seen[id]) return 0;                       // dependency cycle: stop here
      seen[id] = true;
      var best = 0, deps = Array.isArray(byId[id].deps) ? byId[id].deps : [];
      deps.forEach(function (p) { if (byId[p]) best = Math.max(best, d(p, seen) + 1); });
      depth[id] = best;
      return best;
    }
    ids.forEach(function (id) { d(id, {}); });
    ids.forEach(function (id) {
      var k = depth[id];
      (cols[k] = cols[k] || []).push(id);
      maxD = Math.max(maxD, k);
    });
    ids.forEach(function (id) {
      var k = depth[id], col = cols[k], j = col.indexOf(id);
      idx[id] = nodes.length;
      nodes.push({ x: 12 + (maxD ? k * 62 / maxD : 31), y: 36 + (j + 0.5) * 16 / col.length, state: stateOf(byId[id]) });
    });
    ids.forEach(function (id) {
      var deps = Array.isArray(byId[id].deps) ? byId[id].deps : [];
      deps.forEach(function (p) { if (idx[p] !== undefined) edges.push([idx[p], idx[id]]); });
    });
    return { nodes: nodes, edges: edges };
  }

  return { boardGraph: boardGraph, layoutMap: layoutMap, MAX_RING: MAX_RING, VW: VW, VH: VH, HAM_COLS: HAM_COLS };
})();
