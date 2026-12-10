/* terrain.js - ground, grass, roads, river and village props for dsm-realm; adds its functions to `art`.
 * Everything here is procedural and deterministic (seeded), so nothing shimmers between frames.
 */
import { art } from './core.js';
import { atlas } from '../atlas.js';
import { Metrics } from '../metrics.js';

(function (art) {
  'use strict';

  var TAU = Math.PI * 2;
  var COL = art.COL, rr = art.rr, text = art.text, M = Metrics.H;
  function A() { return atlas.ready ? atlas : null; }

  // Deterministic pseudo-random numbers so the grass never shimmers between frames.
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // Grass tufts and flecks scattered over a rectangle (cached per size by the caller's canvas use).
  function tufts(c, x, y, w, h, seed, count, tones) {
    var r = rng(seed);
    for (var i = 0; i < count; i++) {
      var px = x + r() * w, py = y + r() * h, k = r();
      c.fillStyle = tones[Math.floor(r() * tones.length)];
      if (k < 0.6) {
        c.fillRect(px, py, 1, 2.2);
        c.fillRect(px + 1.6, py + 0.8, 1, 1.6);
      } else {
        c.fillRect(px, py, 1.6, 1.2);
      }
    }
  }

  // A drawing that never changes is drawn once into an offscreen bitmap at the current pixel scale and copied afterwards (spec 20).
  // Returns the bitmap's canvas, or null when there is no document or no getTransform (Node tests): the caller then draws directly.
  var bitmaps = {};
  function bitmap(key, w, h, c, drawFn) {
    if (typeof document === 'undefined' || typeof c.getTransform !== 'function') return null;
    var m = c.getTransform(), k = Math.max(1, Math.round(Math.hypot(m.a, m.b) * 2) / 2);     // device pixels per map unit, in half steps
    var e = bitmaps[key];
    if (!e || e.k !== k) {
      var cv = document.createElement('canvas'), g = cv.getContext('2d');
      cv.width = Math.ceil(w * k); cv.height = Math.ceil(h * k);
      g.scale(cv.width / w, cv.height / h);
      drawFn(g);
      e = bitmaps[key] = { k: k, cv: cv };
    }
    return e.cv;
  }

  var GRASS = ['#3d4a22', '#4a5a2b', '#2f3b1a', '#566a30'];
  var SOIL_TUFT = ['#4a3a24', '#2e2214', '#57442a'];

  function paintBackground(c, w, h) {
    var g0 = c.createLinearGradient(0, 0, 0, h);
    g0.addColorStop(0, '#26301a');
    g0.addColorStop(1, '#1b2314');
    c.fillStyle = g0;
    c.fillRect(0, 0, w, h);
    tufts(c, 0, 0, w, h, 1234, 900, GRASS);
    var g = c.createRadialGradient(w / 2, h / 2, 120, w / 2, h / 2, w * 0.75);
    g.addColorStop(0, 'rgba(255,225,150,0.10)');
    g.addColorStop(1, 'rgba(0,0,0,0.45)');
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);
  }
  function background(c, w, h) {
    var cv = bitmap('bg' + w + 'x' + h, w, h, c, function (g) { paintBackground(g, w, h); });
    if (cv) c.drawImage(cv, 0, 0, w, h); else paintBackground(c, w, h);
  }

  function ground(c, x, y, w, h, selected, repo, closed) {
    c.save();
    c.fillStyle = 'rgba(0,0,0,0.35)';             // soft shadow under the plot
    rr(c, x + 3, y + 4, w, h, 8);
    c.fill();
    c.fillStyle = COL.ground;
    rr(c, x, y, w, h, 8);
    c.fill();
    c.clip();
    c.beginPath();
    rr(c, x, y, w, h, 8);
    c.clip();
    var seed = 77 + Math.round(w * 3 + h), n = Math.round(w * h / 90);
    if (!(art.floor && art.floor(c, x, y, w, h, repo, closed))) {   // the scenery floor (ground.js), else the procedural soil
      var cv = bitmap('soil' + w + 'x' + h, w, h, c, function (g) { tufts(g, 0, 0, w, h, seed, n, SOIL_TUFT); });
      if (cv) c.drawImage(cv, x, y, w, h); else tufts(c, x, y, w, h, seed, n, SOIL_TUFT);
    }
    c.restore();
    c.strokeStyle = selected ? COL.gold : COL.groundEdge;
    c.lineWidth = selected ? 2 : 1.2;
    rr(c, x, y, w, h, 8);
    c.stroke();
  }

  // A packed-earth road with a darker edge and a lighter centre.
  function road(c, x1, y1, x2, y2) {
    c.save();
    c.lineCap = 'round';
    c.strokeStyle = '#3a2c1a';
    c.lineWidth = 9;
    c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
    c.strokeStyle = '#8a6e45';
    c.lineWidth = 6.2;
    c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
    c.strokeStyle = 'rgba(214,184,130,0.55)';
    c.lineWidth = 1.4;
    c.setLineDash([3, 6]);
    c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
    c.restore();
  }

  // The river is the GPU memory channel: water fills the bed from the bottom by VRAM used / total, and the caption says what it measures
  // and the value (or that it is unknown). The fill is the only thing that moves; no decorative ripples.
  function drawRiver(c, x0, x1, y, h, level, caption) {
    var w = x1 - x0, known = typeof level === 'number';
    c.save();
    c.fillStyle = '#5b4a2e';                      // bank
    rr(c, x0 - 3, y - 3, w + 6, h + 6, 8);
    c.fill();
    c.beginPath();
    rr(c, x0, y, w, h, 6);
    c.clip();
    var bed = c.createLinearGradient(0, y, 0, y + h);
    bed.addColorStop(0, '#1d2a33');
    bed.addColorStop(1, '#141c22');
    c.fillStyle = bed;
    c.fillRect(x0, y, w, h);
    if (known) {
      var wh = h * Math.max(0, Math.min(1, level)), top = y + h - wh;
      var wg = c.createLinearGradient(0, top, 0, y + h);
      wg.addColorStop(0, '#5fb4e6');
      wg.addColorStop(1, '#2a6fa8');
      c.fillStyle = wg;
      if (!(art.water && art.water(c, x0, y, w, h, wh))) c.fillRect(x0, top, w, wh);   // water tiles (ground.js) when the scenery atlas is there
    } else {
      c.fillStyle = 'rgba(150,175,195,0.38)';      // mist: the level is not known
      c.fillRect(x0, y, w, h);
    }
    c.restore();
    if (caption) text(c, caption, x0 + w / 2, y + h / 2, 12, known ? '#f4fbff' : '#e6ecf2', 'center', true);
    drawGauge(c, x0 + (x1 - x0) * 0.92, y + h + 8, level);       // in the open stretch of the bank, clear of the villages that sit at the ends
  }

  // Decorative props for a village with nothing to show in its lower area. They carry no state.
  function drawProps(c, x, y, w, h) {
    if (!A()) return;
    var base = y + h - 6;
    atlas.drawH(c, 'scarecrow', 1, x + w * 0.22, base, M.scarecrow);
    atlas.drawH(c, 'sheaf', 1, x + w * 0.50, base + 2, M.sheaf);
    atlas.drawH(c, 'sheaf', 1, x + w * 0.58, base - 2, M.sheaf);
    atlas.drawH(c, 'watering_can', 1, x + w * 0.78, base + 1, M.wateringCan);
  }


  // The selected village stands on a ring (select_ring); drawn before the village so the plot covers its upper half. No fallback:
  // the gold edge of the plot already marks the selection.
  function drawSelectRing(c, x, y) {
    if (A()) atlas.drawH(c, 'select_ring', 0, x, y, M.selectRing);
  }

  // A village that is allowed but halted keeps its gate open and quiet in a corner (spec 07). No fallback: the curfew banner and the
  // seated villagers already say it is halted.
  function drawGateOpen(c, x, y) {
    if (A()) atlas.drawH(c, 'gate_open', 0, x, y, M.gateOpen);
  }

  // The river-level gauge at the bank, by thirds of the level (spec 07); only for a known level, so it never claims a reading.
  function drawGauge(c, x, y, level) {
    if (typeof level !== 'number' || !A()) return;
    atlas.drawH(c, level < 1 / 3 ? 'gauge_low' : level < 2 / 3 ? 'gauge_mid' : 'gauge_high', 0, x, y, M.gauge);
  }

  art.bitmap = bitmap;
  art.drawSelectRing = drawSelectRing;
  art.drawGateOpen = drawGateOpen;
  art.drawGauge = drawGauge;
  // Decoration must never hide the status picture: an exception inside it is logged and the rest of the frame is drawn. The canvas state
  // is saved and restored around the call. (The river carries a status, the water level, so it is not guarded.)
  function guarded(fn) {
    return function (c) {
      c.save();
      try { return fn.apply(null, arguments); } catch (e) { if (typeof console !== 'undefined') console.error('realm: scenery failed', e); } finally { c.restore(); }
    };
  }
  art.background = guarded(background);
  art.ground = guarded(ground);
  art.road = guarded(road);
  art.drawRiver = drawRiver;
  art.drawProps = guarded(drawProps);
})(art);
