/* stations.js - the working stations: fields, cookpot, pond, quest board, mill, granary. */
import { art, TAU, COL, M, A, tick, stateColor, rr, clip, text, fog } from './core.js';
import { atlas } from '../atlas.js';
import { drawVillager } from './villagers.js';

// Field plot for one chat step. state: queued | running | passed | null (unknown).
// o.animate and o.t drive the growth cycle; only a running step grows.
function drawField(c, x, y, w, h, state, o) {
  o = o || {};
  if (typeof state !== 'string') { fog(c, x, y, w, h, '?'); return; }
  if (A()) {
    var g0 = state === 'passed' ? 1 : (o.animate ? (o.t / 4000) % 1 : 0.5);
    var fid = state === 'queued' ? 'field_bare' : state === 'passed' ? 'field_golden' : (g0 < 0.5 ? 'field_sprout' : 'field_growing');
    if (atlas.rect(c, fid, 0, x, y, w, h)) {
      if (state === 'running' || o.working) drawVillager(c, 'farmer', x + w - 12, y + h, o.animate ? o.t : 0, o.animate ? 'work' : 'sit');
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
  if (state === 'running' || o.working) {
    drawVillager(c, 'farmer', x + w - 12, y + h, o.animate ? o.t : 0, o.animate ? 'work' : 'sit');
  }
}

// Cookpot for a haiku step (tag hard). (x, y) = base of the pot, state as for fields.
function drawCookpot(c, x, y, state, o) {
  o = o || {};
  if (typeof state !== 'string') { fog(c, x - 6, y - 16, 14, 16, '?'); return; }
  var on = state === 'running' || !!o.working, live = on && o.animate;   // working: a finished task's cook carries on (village.js)
  var potId = A() ? { queued: 'cookpot_queued', running: 'cookpot_running', passed: 'cookpot_done' }[state] : null;
  if (potId && atlas.drawH(c, potId, live ? tick(o.t, 3, 170) : 1, x, y + 1, M.cookpot)) {
    drawVillager(c, 'cook', x + 9, y, live ? o.t : 0, !o.animate ? 'sit' : (on ? 'stir' : 'stand'));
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
    drawVillager(c, 'fisher', x + 12, y + h, o.animate ? o.t : 0, o.animate ? 'fish' : 'sit');
    if (state === 'passed') atlas.drawH(c, 'fish', 0, x + w * 0.62, y + h * 0.75, M.fish);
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
  if (o.idle && !o.ghost && typeof o.title === 'string' && A() && atlas.has('board')) {   // nothing posted: the empty notice board stands alone
    atlas.drawH(c, 'board', 1, x + h * 0.5, y + h, h);
    text(c, clip(o.title, 15), x + h + 4, y + h / 2, 7, COL.muted, 'left', true);
    return;
  }
  c.fillStyle = COL.wood;
  rr(c, x, y, w, h, 2);
  c.fill();
  c.strokeStyle = COL.woodDark;
  c.lineWidth = 1;
  c.stroke();
  if (typeof o.title !== 'string') { fog(c, x + 3, y + 3, w - 6, h - 6, '?'); return; }
  text(c, clip(o.title, 15), x + 4, y + 6, 6.5, o.idle ? COL.muted : COL.ink, 'left', true);
  var nodes = o.nodes || [], edges = o.edges || [];
  if (o.ghost) {                                   // a dry-run plan: half opacity, and it says so (spec 10)
    text(c, 'plan only, nothing has run', x + 4, y + h - 5, 5, COL.muted, 'left');
    c.save();
    c.globalAlpha = 0.5;
  }
  c.strokeStyle = 'rgba(241,228,198,0.55)';
  c.lineWidth = 0.6;
  c.beginPath();
  edges.forEach(function (e) {
    var a = nodes[e[0]], b = nodes[e[1]];
    if (a && b) { c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); }
  });
  c.stroke();
  if (o.ghost) c.restore();
  if (o.more > 0) text(c, '+' + o.more + ' more', x + w - 3, y + h - 5, 6, COL.muted, 'right');
  nodes.forEach(function (n) {
    c.beginPath();
    if (typeof n.state !== 'string') {
      c.strokeStyle = COL.muted;
      c.arc(n.x, n.y, 2.2, 0, TAU);
      c.stroke();
      return;
    }
    var note = A() ? { queued: 'note_queued', running: 'note_running', passed: 'note_passed' }[n.state] : null;
    if (note && atlas.drawH(c, note, 0, n.x, n.y + 4, M.note)) {            // a note pinned at its node; the ring below still marks a running one
      if (n.state === 'running') {                                     // run_glow pulses under a running note; a still draw shows it steady
        c.save();
        c.globalAlpha = o.animate ? 0.65 + 0.35 * Math.sin(o.t / 250) : 0.8;
        atlas.drawH(c, 'run_glow', 0, n.x, n.y + 6.5, M.runGlow);
        c.restore();
      }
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

// The mill wheel's angle (radians) at clock t: it turns only while a local slot is in use; t = 0 is the still wheel.
function wheelAngle(t, inUse) { return t && inUse > 0 ? t / 600 : 0; }

// Mill on the river. o: inUse, cap (numbers or null), angle (wheel rotation).
// One millstone per cap slot (max 4), lit when in use. Unknown values are covered.
function drawMill(c, x, y, o) {
  o = o || {};
  var w = 56, h = 44, cap = typeof o.cap === 'number' ? Math.min(4, o.cap) : 0;
  var wx = x + 28, wy = y + h + 16;
  var known = typeof o.cap === 'number' && typeof o.inUse === 'number';
  if (A() && atlas.drawH(c, 'mill_wheel', known ? Math.floor((o.angle || 0) / TAU * 4) : 0, x + 30, y + 66, M.millWheel)) {
    var lh = M.millLamps, lamp = atlas.size('mill_lamps_off'), lw = lh * lamp.w / lamp.h, lit0 = known ? Math.min(4, Math.max(0, o.inUse)) : 0;
    if (!known) fog(c, x + 8, y + 22, 40, 14, '?');             // the slot count is not known: still wheel, lamps off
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


art.drawField = drawField;
art.drawCookpot = drawCookpot;
art.drawPond = drawPond;
art.drawBoard = drawBoard;
art.drawMill = drawMill;
art.wheelAngle = wheelAngle;
art.drawGranary = drawGranary;
export { drawField, drawCookpot, drawPond, drawBoard, drawMill, drawGranary };
