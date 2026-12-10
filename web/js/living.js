/* living.js - what spec 23 draws from the snapshot: the lane marks between villages and the parcels. Pure: data in, data out.
 * Times in the snapshot are seconds. A mark needs an audit hand-off younger than 2 minutes between two villages on the map. */
import { activeHandoffs } from './handoff.js';
import { parcelsFor } from './parcels.js';
export const Living = (function () {
  'use strict';

  var WINDOW_S = 120, LANE_MS = 3000;

  // The hand-offs that count now (snapshot time `now`, seconds): [{ from, to }], each pair once.
  function handoffs(world, now) {
    var g = world && world.global;
    return activeHandoffs(g && g.handoffs, now, WINDOW_S);
  }
  // Where a snapshot received at `ts` stands now: the snapshot's clock plus the time since it arrived (so a page left open ages its marks).
  function nowOf(world, receivedAtMs, nowMs) {
    return world && typeof world.ts === 'number' ? world.ts + Math.max(0, (nowMs - receivedAtMs) / 1000) : 0;
  }
  // A mark for each hand-off whose two ends are villages in the ring: the lane runs from one village through the hub (mill) to the other.
  function marks(list, ring, hub) {
    var at = {};
    ring.forEach(function (v) { at[v.rep.repo] = v; });
    return list.filter(function (h) { return at[h.from] && at[h.to]; }).map(function (h) {
      return { from: h.from, to: h.to, a: { x: at[h.from].cx, y: at[h.from].cy }, via: hub, b: { x: at[h.to].cx, y: at[h.to].cy } };
    });
  }
  // The mark's position along its lane at clock t (ms). t = 0 is the still picture: the middle of the lane.
  function point(m, t) {
    var l1 = Math.hypot(m.via.x - m.a.x, m.via.y - m.a.y), l2 = Math.hypot(m.b.x - m.via.x, m.b.y - m.via.y), total = l1 + l2 || 1;
    var d = (t ? (t % LANE_MS) / LANE_MS : 0.5) * total;
    return d <= l1 ? lerp(m.a, m.via, l1 ? d / l1 : 0) : lerp(m.via, m.b, l2 ? (d - l1) / l2 : 0);
  }
  function lerp(p, q, k) { return { x: p.x + (q.x - p.x) * k, y: p.y + (q.y - p.y) * k }; }
  function sentence(list) {
    return list.length ? 'Hand-off in the last 2 minutes: ' + list.map(function (h) { return h.from + ' to ' + h.to; }).join('; ') : '';
  }
  // The parcel of one repository, or null: { repo, url } only for a provably open pull request.
  function parcel(rep) { var p = parcelsFor([rep]); return p.length ? p[0] : null; }

  return { WINDOW_S: WINDOW_S, handoffs: handoffs, nowOf: nowOf, marks: marks, point: point, sentence: sentence, parcel: parcel };
})();
