/* board-layout.js - the quest board's dependency graph (spec 10). Pure: no canvas, no DOM. */
export const BoardLayout = (function () {
  'use strict';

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

  return { boardGraph: boardGraph, MAX_NOTES: MAX_NOTES };
})();
