/* art.js - placeholder art for dsm-realm.
 * Every sprite on the map is drawn here from simple shapes, so real sprites can replace these
 * bodies later without touching app.js. Functions draw in the caller's local units (the caller
 * sets the transform first). Angles are in radians.
 * Unknown values are drawn with fog() and a "?" so nothing unknown is drawn as if it were known.
 */
var art = (function () {
  'use strict';

  var TAU = Math.PI * 2;
  var COL = {
    bg: '#17120c', ink: '#f1e4c6', muted: '#aa9873', gold: '#e0b04a',
    ground: '#3b2e1e', groundEdge: '#1b140b', soil: '#5a3d24', furrow: '#402a18',
    stem: '#7aa04a', crop: '#7aa04a', cropGold: '#e0b84a', skin: '#e7c6a0', outline: '#24180c',
    wood: '#6b4e2e', woodDark: '#4a331d', roof: '#7a2e24', stone: '#8a8070', stoneLit: '#f0cf6a',
    water: '#2f6f94', bed: '#2a2118', grain: '#d8b45a', fire: '#e8702a',
    fog: 'rgba(150,150,160,0.6)', road: 'rgba(200,170,110,0.45)', paper: '#e9dcc0', unknown: '#5a5a5a'
  };
  var TUNIC = { farmer: '#9a7437', cook: '#b5483a', fisher: '#3f6e8f', crier: '#7a4fa0', idle: '#6f7a5a', guard: '#4f5a66' };
  var STATE = { queued: '#6d6255', running: '#58a6d8', passed: '#7fb069' };
  var STATUS = { ok: '#7fb069', failed: '#c8553d', capped: '#e0a030', skipped: '#8a8a8a' };

  // ---- sprites: assets/atlas.png through atlas.js. Every draw function tries its sprite first and keeps its procedural drawing
  // as the fallback, so a missing atlas or a missing sprite changes nothing else.
  var VILLAGER_H = 22;  // height of the villager cell; it holds the tallest figure (the guard's spear), so the others stand shorter in it
  function A() { return typeof atlas !== 'undefined' && atlas.ready ? atlas : null; }
  function tick(t, n, ms) { return t ? Math.floor(t / ms) % n : 0; }  // animation frame from the clock; t = 0 or unset is the still frame
  function villagerSprite(kind, pose, t) {
    if (!A()) return null;
    if (kind === 'farmer') return pose === 'work' ? { id: 'farmer_work', f: tick(t, 4, 140) } : { id: 'farmer_idle', f: tick(t, 2, 500) };
    if (kind === 'cook') return pose === 'stir' ? { id: 'cook_stir', f: tick(t, 4, 130) } : { id: 'cook_idle', f: tick(t, 2, 500) };
    if (kind === 'fisher') return pose === 'fish' ? { id: 'fisher_reel', f: tick(t, 2, 450) } : { id: 'fisher_sit', f: tick(t, 2, 600) };
    if (kind === 'crier') return pose === 'bell' ? { id: 'crier_ring', f: t ? tick(t, 4, 160) : 2 } : { id: 'crier_idle', f: tick(t, 2, 500) };
    if (kind === 'guard') return { id: 'guard_stand', f: tick(t, 2, 700) };
    return pose === 'sit' ? { id: 'rester_sit', f: tick(t, 2, 700) } : { id: 'rester_drink', f: tick(t, 2, 900) };
  }
  function houseVariant(label) {
    var h = 0, str = String(label || '');
    for (var i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) % 9973;
    return h % 3;
  }

  function stateColor(s) { return STATE[s] || COL.unknown; }
  function statusColor(s) { return STATUS[s] || COL.unknown; }

  // Rounded rectangle path (caller fills or strokes).
  function rr(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y);
    c.lineTo(x + w - r, y);
    c.quadraticCurveTo(x + w, y, x + w, y + r);
    c.lineTo(x + w, y + h - r);
    c.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    c.lineTo(x + r, y + h);
    c.quadraticCurveTo(x, y + h, x, y + h - r);
    c.lineTo(x, y + r);
    c.quadraticCurveTo(x, y, x + r, y);
    c.closePath();
  }

  function clip(s, n) {
    s = String(s);
    return s.length > n ? s.slice(0, n - 1) + '…' : s;
  }

  function text(c, s, x, y, size, color, align, bold) {
    c.font = (bold ? 'bold ' : '') + size + 'px system-ui, sans-serif';
    c.fillStyle = color;
    c.textAlign = align || 'left';
    c.textBaseline = 'middle';
    c.fillText(String(s), x, y);
  }

  // Covered / fogged area for an unknown value.
  function fog(c, x, y, w, h, label) {
    c.fillStyle = COL.fog;
    rr(c, x, y, w, h, 2);
    c.fill();
    text(c, label || '?', x + w / 2, y + h / 2, Math.max(4, Math.min(h * 0.6, 11)), '#f2f2f2', 'center', true);
  }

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

  var GRASS = ['#3d4a22', '#4a5a2b', '#2f3b1a', '#566a30'];
  var SOIL_TUFT = ['#4a3a24', '#2e2214', '#57442a'];

  function background(c, w, h) {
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

  function ground(c, x, y, w, h, selected) {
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
    tufts(c, x, y, w, h, 77 + Math.round(w * 3 + h), Math.round(w * h / 90), SOIL_TUFT);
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

  // Stick person with a tunic. (x, y) are the feet. pose: stand | sit | work | stir | fish | bell | guard.
  // Pass t = 0 for a still pose. Returns the hand position, used to attach tools.
  function drawVillager(c, kind, x, y, t, pose) {
    var sp = villagerSprite(kind, pose, t);
    if (sp && atlas.drawH(c, sp.id, sp.f, x, y, VILLAGER_H)) return { hx: x + 7, hy: y - VILLAGER_H * 0.55 };
    var tunic = TUNIC[kind] || TUNIC.idle;
    var sw = t ? Math.sin(t / 200) : 0;
    var hip = pose === 'sit' ? y - 4 : y - 5;
    var sx = x + 2.4, sy = y - 9.5, a = 1.4;
    if (pose === 'work') a = -0.7 + sw * 0.6;
    else if (pose === 'stir') a = -0.9 + sw * 0.35;
    else if (pose === 'fish') a = -1.3;
    else if (pose === 'bell') a = -2.2;
    else if (pose === 'guard') a = -1.1;
    else if (pose === 'sit') a = 1.2;

    c.strokeStyle = COL.outline;
    c.lineWidth = 0.7;
    c.beginPath();
    if (pose === 'sit') {
      c.moveTo(x - 1.2, hip); c.lineTo(x + 2.5, hip); c.lineTo(x + 2.5, y);
    } else {
      c.moveTo(x - 1.2, hip); c.lineTo(x - 1.8, y);
      c.moveTo(x + 1.2, hip); c.lineTo(x + 1.8, y);
    }
    c.stroke();

    c.fillStyle = tunic;
    c.beginPath();
    c.moveTo(x - 2.6, y - 10.5); c.lineTo(x + 2.6, y - 10.5);
    c.lineTo(x + 3, hip); c.lineTo(x - 3, hip);
    c.closePath();
    c.fill();
    c.stroke();

    c.fillStyle = COL.skin;
    c.beginPath();
    c.arc(x, y - 12.6, 2.1, 0, TAU);
    c.fill();
    c.stroke();

    var hx = sx + Math.cos(a) * 5, hy = sy + Math.sin(a) * 5;
    c.beginPath();
    c.moveTo(sx, sy); c.lineTo(hx, hy);
    c.stroke();
    if (pose === 'bell') {
      c.fillStyle = '#e0b84a';
      c.beginPath();
      c.arc(hx, hy - 1.2, 1.5, 0, TAU);
      c.fill();
    }
    if (pose === 'guard') {
      c.strokeStyle = COL.wood;
      c.lineWidth = 0.8;
      c.beginPath();
      c.moveTo(x - 4.5, y); c.lineTo(x - 4.5, y - 18);
      c.stroke();
      c.fillStyle = '#c9ccd4';
      c.beginPath();
      c.moveTo(x - 6, y - 18); c.lineTo(x - 4.5, y - 21); c.lineTo(x - 3, y - 18);
      c.closePath();
      c.fill();
    }
    return { hx: hx, hy: hy };
  }

  // Field plot for one chat step. state: queued | running | passed | null (unknown).
  // o.animate and o.t drive the growth cycle; only a running step grows.
  function drawField(c, x, y, w, h, state, o) {
    o = o || {};
    if (typeof state !== 'string') { fog(c, x, y, w, h, '?'); return; }
    if (A()) {
      var g0 = state === 'passed' ? 1 : (o.animate ? (o.t / 4000) % 1 : 0.5);
      var fid = state === 'queued' ? 'field_bare' : state === 'passed' ? 'field_golden' : (g0 < 0.5 ? 'field_sprout' : 'field_growing');
      if (atlas.rect(c, fid, 0, x, y, w, h)) {
        if (state === 'running') drawVillager(c, 'farmer', x + w - 3, y + h, o.animate ? o.t : 0, o.animate ? 'work' : 'sit');
        return;
      }
    }
    c.fillStyle = COL.soil;
    rr(c, x, y, w, h, 1.5);
    c.fill();
    c.strokeStyle = COL.furrow;
    c.lineWidth = 0.6;
    c.beginPath();
    for (var f = 1; f <= 3; f++) { c.moveTo(x + 2, y + f * h / 4); c.lineTo(x + w - 2, y + f * h / 4); }
    c.stroke();
    if (state === 'queued') return;

    var grow = state === 'passed' ? 1 : (o.animate ? (o.t / 4000) % 1 : 0.5);
    var hgt = 3 + grow * (h - 7);
    var head = state === 'passed' ? COL.cropGold : COL.crop;
    for (var i = 0; i < 4; i++) {
      var sx = x + 4 + i * (w - 8) / 3, top = y + h - 2 - hgt;
      c.fillStyle = COL.stem;
      c.fillRect(sx - 0.5, top, 1, hgt);
      c.fillStyle = head;
      c.beginPath();
      c.arc(sx, top, 1.6, 0, TAU);
      c.fill();
    }
    if (state === 'running') {
      drawVillager(c, 'farmer', x + w - 3, y + h, o.animate ? o.t : 0, o.animate ? 'work' : 'sit');
    }
  }

  // Cookpot for a haiku step (tag hard). (x, y) = base of the pot, state as for fields.
  function drawCookpot(c, x, y, state, o) {
    o = o || {};
    if (typeof state !== 'string') { fog(c, x - 6, y - 16, 14, 16, '?'); return; }
    var on = state === 'running', live = on && o.animate;
    var potId = A() ? { queued: 'cookpot_queued', running: 'cookpot_running', passed: 'cookpot_done' }[state] : null;
    if (potId && atlas.drawH(c, potId, live ? tick(o.t, 3, 170) : 1, x, y + 1, 26)) {
      drawVillager(c, 'cook', x + 15, y, live ? o.t : 0, !o.animate ? 'sit' : (on ? 'stir' : 'stand'));
      return;
    }
    if (on) {
      c.fillStyle = COL.fire;
      c.beginPath();
      c.arc(x, y - 0.8, 1.4 + (live ? Math.sin(o.t / 90) * 0.4 : 0), 0, TAU);
      c.fill();
    }
    c.fillStyle = '#2b2b2b';
    c.strokeStyle = '#555';
    c.lineWidth = 0.6;
    c.beginPath();
    c.ellipse(x, y - 5, 5, 3.6, 0, 0, TAU);
    c.fill();
    c.stroke();
    if (state === 'passed') {
      c.fillStyle = '#c98a3e';
      c.beginPath();
      c.ellipse(x, y - 8.4, 3, 1.2, 0, 0, TAU);
      c.fill();
    }
    if (live) {
      for (var i = 0; i < 3; i++) {
        var p = (o.t / 800 + i / 3) % 1;
        c.fillStyle = 'rgba(230,230,230,' + ((1 - p) * 0.55).toFixed(2) + ')';
        c.beginPath();
        c.arc(x - 2 + i * 2, y - 9 - p * 9, 1.3, 0, TAU);
        c.fill();
      }
    }
    drawVillager(c, 'cook', x + 7, y, live ? o.t : 0, !o.animate ? 'sit' : (on ? 'stir' : 'stand'));
  }

  // Pond for a haiku research/search step: a fisherman casting a line. (x, y) top-left, w x h.
  function drawPond(c, x, y, w, h, state, o) {
    o = o || {};
    if (typeof state !== 'string') { fog(c, x, y, w, h, '?'); return; }
    if (A() && atlas.rect(c, 'pond', tick(o.t, 2, 900), x + w * 0.15, y - h * 0.5, w * 0.85, h * 1.55)) {
      drawVillager(c, 'fisher', x + 2, y + h, o.animate ? o.t : 0, o.animate ? 'fish' : 'sit');
      if (state === 'passed') atlas.drawH(c, 'fish', 0, x + w * 0.62, y + h * 0.75, 6);
      return;
    }
    c.fillStyle = state === 'passed' ? '#3d7396' : COL.water;
    c.strokeStyle = '#1b3b52';
    c.lineWidth = 0.6;
    c.beginPath();
    c.ellipse(x + w * 0.6, y + h * 0.55, w * 0.4, h * 0.42, 0, 0, TAU);
    c.fill();
    c.stroke();
    var hand = drawVillager(c, 'fisher', x + 2, y + h, o.animate ? o.t : 0, o.animate ? 'fish' : 'sit');
    if (state === 'passed') {
      c.fillStyle = '#d9b44a';
      c.beginPath();
      c.ellipse(x + w * 0.7, y + h * 0.6, 2, 1.2, 0, 0, TAU);
      c.fill();
    }
    var bob = state === 'running' && o.animate ? Math.sin(o.t / 300) * 0.8 : 0;
    var bx = x + w * 0.75, by = y + h * 0.45 + bob;
    c.strokeStyle = '#d8d0b8';
    c.lineWidth = 0.4;
    c.beginPath();
    c.moveTo(hand.hx, hand.hy);
    c.lineTo(bx, by);
    c.stroke();
    c.fillStyle = '#d9583a';
    c.beginPath();
    c.arc(bx, by, 0.9, 0, TAU);
    c.fill();
  }

  // Quest board. o: title (string, or null when unknown), idle, nodes [{x,y,state}], edges [[i,j]], animate, t.
  function drawBoard(c, x, y, w, h, o) {
    o = o || {};
    c.fillStyle = COL.wood;
    rr(c, x, y, w, h, 2);
    c.fill();
    c.strokeStyle = COL.woodDark;
    c.lineWidth = 1;
    c.stroke();
    if (typeof o.title !== 'string') { fog(c, x + 3, y + 3, w - 6, h - 6, '?'); return; }
    text(c, clip(o.title, 15), x + 4, y + 6, 6.5, o.idle ? COL.muted : COL.ink, 'left', true);
    var nodes = o.nodes || [], edges = o.edges || [];
    c.strokeStyle = 'rgba(241,228,198,0.55)';
    c.lineWidth = 0.6;
    c.beginPath();
    edges.forEach(function (e) {
      var a = nodes[e[0]], b = nodes[e[1]];
      if (a && b) { c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); }
    });
    c.stroke();
    nodes.forEach(function (n) {
      c.beginPath();
      if (typeof n.state !== 'string') {
        c.strokeStyle = COL.muted;
        c.arc(n.x, n.y, 2.2, 0, TAU);
        c.stroke();
        return;
      }
      c.fillStyle = stateColor(n.state);
      c.arc(n.x, n.y, 2.2, 0, TAU);
      c.fill();
      if (n.state === 'running' && o.animate) {
        c.strokeStyle = stateColor('running');
        c.lineWidth = 0.6;
        c.beginPath();
        c.arc(n.x, n.y, 3.2 + 0.8 * Math.sin(o.t / 250), 0, TAU);
        c.stroke();
      }
    });
  }

  // Scroll icon for one recent run. status null = unknown. sealed = a PR was opened (wax seal).
  function drawScroll(c, x, y, status, sealed) {
    var sid = status && A() ? { ok: 'scroll_ok', failed: 'scroll_failed', capped: 'scroll_capped', skipped: 'scroll_skipped' }[status] : null;
    if (sid && atlas.fit(c, sid, 0, x - 1, y, 12, 11)) {
      if (sealed) atlas.fit(c, 'sealed_letter', 0, x + 5, y + 5, 7, 6);
      return;
    }
    c.fillStyle = COL.paper;
    c.fillRect(x + 1, y + 2, 7, 7);
    c.fillStyle = status ? statusColor(status) : COL.unknown;
    c.fillRect(x, y, 9, 2.2);
    c.fillRect(x, y + 8.8, 9, 2.2);
    if (!status) text(c, '?', x + 4.5, y + 6, 6, '#222', 'center', true);
    if (sealed) {
      c.fillStyle = '#b3262e';
      c.beginPath();
      c.arc(x + 7.5, y + 8, 1.8, 0, TAU);
      c.fill();
    }
  }

  // Mill on the river. o: inUse, cap (numbers or null), angle (wheel rotation).
  // One millstone per cap slot (max 4), lit when in use. Unknown values are covered.
  function drawMill(c, x, y, o) {
    o = o || {};
    var w = 56, h = 44, cap = typeof o.cap === 'number' ? Math.min(4, o.cap) : 0;
    var wx = x + 28, wy = y + h + 16;
    if (A() && typeof o.cap === 'number' && typeof o.inUse === 'number' && atlas.drawH(c, 'mill_wheel', Math.floor((o.angle || 0) / TAU * 4), x + 30, y + 66, 62)) {
      var lh = 10, lamp = atlas.size('mill_lamps_off'), lw = lh * lamp.w / lamp.h, lit0 = Math.min(4, Math.max(0, o.inUse));
      atlas.drawH(c, 'mill_lamps_off', 0, x + 28, y + 3, lh);
      if (lit0 > 0) {  // the lit row, clipped to as many lanterns as there are slots in use
        c.save();
        c.beginPath();
        c.rect(x + 28 - lw / 2, y - lh - 2, lw * lit0 / 4, lh + 6);
        c.clip();
        atlas.drawH(c, 'mill_lamps_on', 0, x + 28, y + 3, lh);
        c.restore();
      }
      return;
    }
    c.strokeStyle = COL.wood;
    c.lineWidth = 1;
    c.beginPath();
    c.moveTo(wx, y + h); c.lineTo(wx, wy - 9);
    c.stroke();
    c.save();
    c.translate(wx, wy);
    c.rotate(o.angle || 0);
    c.strokeStyle = COL.woodDark;
    c.lineWidth = 1.4;
    c.beginPath();
    c.arc(0, 0, 9, 0, TAU);
    c.stroke();
    c.beginPath();
    for (var k = 0; k < 4; k++) { c.moveTo(0, 0); c.lineTo(Math.cos(k * Math.PI / 2) * 9, Math.sin(k * Math.PI / 2) * 9); }
    c.stroke();
    c.restore();

    c.fillStyle = COL.wood;
    rr(c, x, y + 12, w, h - 12, 2);
    c.fill();
    c.strokeStyle = COL.outline;
    c.lineWidth = 0.8;
    c.stroke();
    c.fillStyle = COL.roof;
    c.beginPath();
    c.moveTo(x - 3, y + 13); c.lineTo(x + w + 3, y + 13); c.lineTo(x + w / 2, y);
    c.closePath();
    c.fill();

    if (typeof o.cap !== 'number') { fog(c, x + 4, y + h - 12, w - 8, 10, '?'); return; }
    for (var i = 0; i < cap; i++) {
      var sx = x + 12 + i * 14, sy = y + h - 7;
      var lit = typeof o.inUse === 'number' && i < o.inUse;
      if (lit) {
        c.strokeStyle = 'rgba(240,207,106,0.7)';
        c.lineWidth = 1.2;
        c.beginPath();
        c.arc(sx, sy, 6, 0, TAU);
        c.stroke();
      }
      c.fillStyle = lit ? COL.stoneLit : COL.stone;
      c.beginPath();
      c.arc(sx, sy, 4, 0, TAU);
      c.fill();
    }
    if (typeof o.inUse !== 'number') fog(c, x + 4, y + h - 12, w - 8, 10, '?');
  }

  // Granary bin. fraction 0..1 of the Haiku daily cap still free (null = unknown).
  function drawGranary(c, x, y, w, h, fraction) {
    var gf = typeof fraction === 'number' ? Math.round(Math.max(0, Math.min(1, fraction)) * 4) : 0;
    if (A() && atlas.fit(c, 'granary', gf, x - 2, y - 2, w + 4, h + 4)) {
      if (typeof fraction !== 'number') fog(c, x + 5, y + 18, w - 10, h - 24, '?');
      return;
    }
    c.fillStyle = COL.stone;
    rr(c, x, y + 12, w, h - 12, 3);
    c.fill();
    c.strokeStyle = COL.outline;
    c.lineWidth = 0.8;
    c.stroke();
    c.fillStyle = '#6e5a3a';
    c.beginPath();
    c.moveTo(x - 3, y + 13); c.lineTo(x + w + 3, y + 13); c.lineTo(x + w / 2, y);
    c.closePath();
    c.fill();
    var ix = x + 5, iy = y + 18, iw = w - 10, ih = h - 24;
    if (typeof fraction !== 'number') { fog(c, ix, iy, iw, ih, '?'); return; }
    var gh = ih * Math.max(0, Math.min(1, fraction));
    c.fillStyle = COL.grain;
    c.fillRect(ix, iy + ih - gh, iw, gh);
    c.strokeStyle = COL.outline;
    c.strokeRect(ix, iy, iw, ih);
  }

  // River band. level 0..1 of water (VRAM used / total); null = fogged river.
  function drawRiver(c, x0, x1, y, h, level) {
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
      c.fillRect(x0, top, w, wh);
    } else {
      c.fillStyle = 'rgba(150,175,195,0.38)';      // mist: the level is not known
      c.fillRect(x0, y, w, h);
    }
    c.strokeStyle = known ? 'rgba(235,248,255,0.55)' : 'rgba(235,240,245,0.25)';
    c.lineWidth = 1;
    var r = rng(4242);
    for (var i = 0; i < Math.floor(w / 26); i++) {  // ripples, fixed positions
      var rx = x0 + r() * (w - 18), ry = y + 4 + r() * (h - 8);
      c.beginPath();
      c.moveTo(rx, ry); c.quadraticCurveTo(rx + 4, ry - 2, rx + 8, ry); c.quadraticCurveTo(rx + 12, ry + 2, rx + 16, ry);
      c.stroke();
    }
    c.restore();
    if (!known) {
      var cx = x0 + w / 2, cy = y + h / 2;
      c.fillStyle = 'rgba(40,34,26,0.85)';
      c.beginPath(); c.arc(cx, cy, 9, 0, TAU); c.fill();
      text(c, '?', cx, cy, 11, '#f2f2f2', 'center', true);
    }
  }

  // Decorative props for a village with nothing to show in its lower area. They carry no state.
  function drawProps(c, x, y, w, h) {
    if (!A()) return;
    var base = y + h - 6;
    atlas.drawH(c, 'scarecrow', 1, x + w * 0.22, base, 26);
    atlas.drawH(c, 'sheaf', 1, x + w * 0.50, base + 2, 12);
    atlas.drawH(c, 'sheaf', 1, x + w * 0.58, base - 2, 12);
    atlas.drawH(c, 'watering_can', 1, x + w * 0.78, base + 1, 10);
  }

  // A closed village: darkened box, iron gate and two guards.
  function drawGate(c, w, h) {
    c.fillStyle = 'rgba(12,9,6,0.72)';
    rr(c, 0, 0, w, h, 8);
    c.fill();
    c.strokeStyle = '#8c8c94';
    c.lineWidth = 1.4;
    c.beginPath();
    for (var i = 0; i < 7; i++) { c.moveTo(70 + i * 10, 40); c.lineTo(70 + i * 10, 120); }
    c.moveTo(70, 60); c.lineTo(130, 60); c.moveTo(70, 100); c.lineTo(130, 100);
    c.stroke();
    drawVillager(c, 'guard', 52, 120, 0, 'guard');
    drawVillager(c, 'guard', 148, 120, 0, 'guard');
    text(c, 'closed', w / 2, 26, 10, COL.paper, 'center', true);
  }

  // Whole-world banner for a halted realm: veil, lowered portcullis and a curfew bell.
  function drawCurfew(c, w, h, label) {
    c.fillStyle = 'rgba(10,8,5,0.32)';
    c.fillRect(0, 0, w, h);
    c.fillStyle = 'rgba(40,28,16,0.95)';
    c.fillRect(0, 0, w, 40);
    c.strokeStyle = '#9a9aa2';
    c.lineWidth = 2;
    c.beginPath();
    for (var x = 10; x < w; x += 24) { c.moveTo(x, 0); c.lineTo(x, 40); }
    c.stroke();
    c.fillStyle = '#e0b04a';
    c.beginPath();
    c.arc(w - 26, 20, 6, 0, TAU);
    c.fill();
    c.fillStyle = 'rgba(10,8,5,0.9)';
    c.fillRect(w / 2 - 190, 12, 380, 18);
    text(c, 'REALM HALTED: ' + label, w / 2, 21, 11, COL.paper, 'center', true);
  }

  // Small label banner (used for the maintainer's mode).
  function drawBanner(c, x, y, w, h, label, color) {
    c.fillStyle = color;
    rr(c, x, y, w, h, 1.5);
    c.fill();
    text(c, clip(label, 14), x + w / 2, y + h / 2 + 0.5, 5.6, '#1b140b', 'center', true);
  }

  function drawTavern(c, x, y, w, h) {
    if (A() && atlas.fit(c, 'tavern', 0, x - 2, y - 6, w + 4, h + 6)) return;
    c.fillStyle = '#7a4f2c';
    rr(c, x, y + 10, w, h - 10, 2);
    c.fill();
    c.fillStyle = COL.roof;
    c.beginPath();
    c.moveTo(x - 2, y + 11); c.lineTo(x + w + 2, y + 11); c.lineTo(x + w / 2, y);
    c.closePath();
    c.fill();
    c.fillStyle = '#2a1a0e';
    c.fillRect(x + w / 2 - 4, y + h - 12, 8, 12);
    text(c, 'inn', x + w / 2, y + 20, 6, COL.ink, 'center', true);
  }

  // Hamlet house (repos beyond the ring). Shows its name; selected gets a gold edge.
  function drawHouse(c, x, y, w, h, label, selected) {
    c.fillStyle = '#4a3a26';
    rr(c, x, y, w, h, 4);
    c.fill();
    c.strokeStyle = selected ? COL.gold : COL.groundEdge;
    c.lineWidth = selected ? 2 : 1;
    rr(c, x, y, w, h, 4);
    c.stroke();
    if (!(A() && atlas.fit(c, 'house', houseVariant(label), x + 2, y + 1, 26, h - 2))) {
      c.fillStyle = '#8a6a44';
      c.beginPath();
      c.moveTo(x + 3, y + 15); c.lineTo(x + 14, y + 4); c.lineTo(x + 25, y + 15);
      c.closePath();
      c.fill();
      c.fillRect(x + 6, y + 14, 16, h - 18);
    }
    text(c, clip(label, 11), x + 30, y + h / 2, 7, COL.ink, 'left', true);
  }

  return {
    COL: COL,
    background: background,
    ground: ground,
    road: road,
    text: text,
    clip: clip,
    fog: fog,
    stateColor: stateColor,
    statusColor: statusColor,
    drawVillager: drawVillager,
    drawField: drawField,
    drawCookpot: drawCookpot,
    drawPond: drawPond,
    drawBoard: drawBoard,
    drawScroll: drawScroll,
    drawMill: drawMill,
    drawGranary: drawGranary,
    drawRiver: drawRiver,
    drawProps: drawProps,
    drawGate: drawGate,
    drawCurfew: drawCurfew,
    drawBanner: drawBanner,
    drawTavern: drawTavern,
    drawHouse: drawHouse
  };
})();
