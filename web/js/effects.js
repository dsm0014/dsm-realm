/* effects.js - event effects (spec 09): a sparkle when a step passes or a run ends well, a puff when a run ends failed or capped,
 * bell waves when the realm becomes halted. diff() compares two snapshots (no effects for the first one); create() keeps the live
 * effects (at most MAX, the oldest dropped, each about 600 ms and the bell 5 s); draw() paints them with the atlas sprites, with a
 * plain drawing when the atlas is missing. Loaded before app.js; needs Layout and Fmt. */
import { Fmt } from './format.js';
import { atlas } from './atlas.js';
import { Layout } from './layout.js';
import { BoardLayout } from './board-layout.js';
import { Metrics } from './metrics.js';
export const Effects = (function () {
  'use strict';

  var DURATION = 600, BELL = 5000, MAX = 8, BELL_AT = { x: 976, y: 30 };

  function halted(w) {
    var g = (w && w.global) || {};
    return g.paused === true || (Array.isArray(g.kill_switches) && g.kill_switches.length > 0);
  }
  function repoMap(w) {
    var m = {};
    (w && Array.isArray(w.repos) ? w.repos : []).forEach(function (r) { if (r && typeof r.repo === 'string') m[r.repo] = r; });
    return m;
  }

  // Effects for what changed from prev to next: [{ kind: 'sparkle' | 'fail_puff' | 'bell', repo, step }]. Nothing without both
  // snapshots, and while the realm is halted only the bell (spec 09: a halted realm plays no effects, except the bell).
  function diff(prev, next) {
    var out = [];
    if (!prev || !next) return out;
    if (!halted(prev) && halted(next)) out.push({ kind: 'bell', repo: null, step: null });
    if (halted(next)) return out;
    var a = repoMap(prev), b = repoMap(next);
    Object.keys(b).forEach(function (name) {
      var p = a[name], n = b[name];
      if (!p) return;
      var before = {}, passed = 0;
      (p.running && Array.isArray(p.running.steps) ? p.running.steps : []).forEach(function (s) { if (s && s.id !== undefined) before[String(s.id)] = s.state; });
      (n.running && Array.isArray(n.running.steps) ? n.running.steps : []).forEach(function (s) {
        if (s && s.id !== undefined && s.state === 'passed' && String(s.id) in before && before[String(s.id)] !== 'passed' && passed < 3) {
          passed++;
          out.push({ kind: 'sparkle', repo: name, step: String(s.id) });
        }
      });
      if (p.running && typeof p.running === 'object' && n.running === null) {
        var last = Array.isArray(n.recent) && n.recent.length ? n.recent[n.recent.length - 1] : null, st = last && last.status;
        out.push({ kind: st === 'failed' || st === 'capped' ? 'fail_puff' : 'sparkle', repo: name, step: null });
      }
    });
    return out;
  }

  function create() {
    var list = [];
    return {
      add: function (effects, now) {
        effects.forEach(function (e) { list.push({ kind: e.kind, repo: e.repo, step: e.step, at: now }); });
        while (list.length > MAX) list.shift();       // more than MAX at once: the oldest are dropped
      },
      active: function (now) {
        list = list.filter(function (e) { return now - e.at < (e.kind === 'bell' ? BELL : DURATION); });
        return list.slice();
      },
      clear: function () { list = []; }
    };
  }

  // Where an effect plays, in map units, with the scale of the village it belongs to; null when its village is not on the ring.
  function locate(e, ring) {
    if (e.kind === 'bell') return { x: BELL_AT.x, y: BELL_AT.y, s: 1 };
    var v = null;
    ring.forEach(function (r) { if (r.rep.repo === e.repo) v = r; });
    if (!v) return null;
    var lx = Layout.VW / 2, ly = 22;
    if (e.step !== null && v.rep.running && Array.isArray(v.rep.running.steps)) {
      BoardLayout.boardGraph(v.rep.running.steps, Fmt.stateOf).nodes.forEach(function (n) { if (n.id === e.step) { lx = n.x; ly = n.y; } });
    }
    return { x: v.x + lx * v.s, y: v.y + ly * v.s, s: v.s };
  }

  var SPRITE = { sparkle: 'sparkle', fail_puff: 'fail_puff', bell: 'bell_waves' };
  // Paint the live effects. still = true draws each at a fixed phase (screenshots of still scenarios).
  function draw(c, now, ring, effects, still) {
    effects.forEach(function (e) {
      var at = locate(e, ring);
      if (!at) return;
      var dur = e.kind === 'bell' ? BELL : DURATION, age = still ? 300 : now - e.at, k = Math.max(0, Math.min(1, age / dur));
      var frame = e.kind === 'bell' ? Math.floor(age / 160) % 4 : Math.min(3, Math.floor(k * 4)), h = (e.kind === 'bell' ? Metrics.H.bellWaves : Metrics.H.sparkle) * Math.max(1, at.s);
      if (atlas.ready && atlas.drawH(c, SPRITE[e.kind], frame, at.x, at.y + h / 2, h)) return;
      c.save();                                       // no atlas: a plain drawing
      c.globalAlpha = 1 - (e.kind === 'bell' ? 0 : k);
      c.strokeStyle = e.kind === 'fail_puff' ? '#aaaaaa' : '#f0cf6a';
      c.fillStyle = c.strokeStyle;
      c.lineWidth = 1.5;
      c.beginPath();
      c.arc(at.x, at.y, 4 + k * 8 + (e.kind === 'bell' ? (age / 160 % 4) * 3 : 0), 0, Math.PI * 2);
      if (e.kind === 'sparkle') c.fill(); else c.stroke();
      c.restore();
    });
  }

  return { diff: diff, create: create, locate: locate, draw: draw, MAX: MAX, DURATION: DURATION, BELL: BELL };
})();
