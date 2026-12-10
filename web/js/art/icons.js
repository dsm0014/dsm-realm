/* icons.js - scrolls, emblems, banners, the castle gate, the curfew veil, the tavern and the hamlet house. */
import { art, TAU, COL, M, A, tick, statusColor, rr, clip, text } from './core.js';
import { atlas } from '../atlas.js';
import { Metrics } from '../metrics.js';
import { drawVillager } from './villagers.js';

function houseVariant(label) {
  var h = 0, str = String(label || '');
  for (var i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) % 9973;
  return h % 3;
}

const EMBLEM = { observe: 'emblem_observe', merge: 'emblem_merge', 'merge-and-run': 'emblem_merge_run' };
// The maintainer's mode as a shield beside the crier. No fallback: the banner's plaque already says the mode in words.
function drawEmblem(c, x, y, mode) {
  if (A() && EMBLEM.hasOwnProperty(mode)) atlas.drawH(c, EMBLEM[mode], 0, x, y, M.emblem);
}

// Scroll icon for one recent run. status null = unknown. sealed = a PR was opened (wax seal).
function drawScroll(c, x, y, status, sealed) {
  var sid = status && A() ? { ok: 'scroll_ok', failed: 'scroll_failed', capped: 'scroll_capped', skipped: 'scroll_skipped' }[status] : null;
  if (sid && atlas.fit(c, sid, 0, x - 1, y, Metrics.BOX.scroll.w, Metrics.BOX.scroll.h)) {
    if (sealed) atlas.fit(c, 'sealed_letter', 0, x + 5, y + 5, Metrics.BOX.seal.w, Metrics.BOX.seal.h);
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

function drawGate(c, w, h) {
  c.fillStyle = 'rgba(12,9,6,0.72)';
  rr(c, 0, 0, w, h, 8);
  c.fill();
  if (A() && atlas.drawH(c, 'gate_closed', 0, w / 2, 112, M.gate)) {     // the castle gate, with the two guards in front
    drawVillager(c, 'guard', 52, 124, 0, 'guard');
    drawVillager(c, 'guard', 148, 124, 0, 'guard');
    text(c, 'closed', w / 2, 20, 10, COL.paper, 'center', true);
    return;
  }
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
  if (!(A() && atlas.drawH(c, 'bell', 0, w - 26, 38, M.bell))) {          // the curfew bell, or a plain gold disc without the atlas
    c.fillStyle = '#e0b04a';
    c.beginPath();
    c.arc(w - 26, 20, 6, 0, TAU);
    c.fill();
  }
  c.fillStyle = 'rgba(10,8,5,0.9)';
  c.fillRect(w / 2 - 190, 12, 380, 18);
  text(c, 'REALM HALTED: ' + label, w / 2, 21, 11, COL.paper, 'center', true);
}

// Small label banner (used for the maintainer's mode).
const BANNER = { ok: 'banner_ok', failed: 'banner_failed', capped: 'banner_capped', skipped: 'banner_skipped' };
// The maintainer's banner: the sprite for its last status, with a small plaque carrying the mode text (the sprites carry no text).
// An unknown status draws the plain coloured label (a sprite never draws for an unknown value).
function drawBanner(c, x, y, w, h, label, color, status) {
  var id = A() && BANNER.hasOwnProperty(status) ? BANNER[status] : null;
  if (id && atlas.drawH(c, id, 0, x + w / 2, y + 9, M.banner)) {
    c.fillStyle = 'rgba(27,20,11,0.85)';
    rr(c, x, y + 10, w, 7, 1.5);
    c.fill();
    text(c, clip(label, 14), x + w / 2, y + 13.7, 5.2, COL.paper, 'center', true);
    return;
  }
  c.fillStyle = color;
  rr(c, x, y, w, h, 1.5);
  c.fill();
  text(c, clip(label, 14), x + w / 2, y + h / 2 + 0.5, 5.6, '#1b140b', 'center', true);
}

function drawTavern(c, x, y, w, h, t) {
  if (A() && atlas.fit(c, 'tavern', 0, x - 2, y - 6, w + 4, h + 6)) {
    atlas.drawH(c, 'smoke', tick(t, 4, 450), x + w * 0.74, y + 9, M.smoke);    // a chimney on the roof: ambient, no state, still when t is 0
    return;
  }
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
  if (!(A() && atlas.fit(c, 'house', houseVariant(label), x + 2, y + 1, Metrics.BOX.houseSprite.w, h - 2))) {
    c.fillStyle = '#8a6a44';
    c.beginPath();
    c.moveTo(x + 3, y + 15); c.lineTo(x + 14, y + 4); c.lineTo(x + 25, y + 15);
    c.closePath();
    c.fill();
    c.fillRect(x + 6, y + 14, 16, h - 18);
  }
  text(c, clip(label, 11), x + 30, y + h / 2, 7, COL.ink, 'left', true);
}

art.drawEmblem = drawEmblem;
art.drawScroll = drawScroll;
art.drawGate = drawGate;
art.drawCurfew = drawCurfew;
art.drawBanner = drawBanner;
art.drawTavern = drawTavern;
art.drawHouse = drawHouse;
export { drawEmblem, drawScroll, drawGate, drawCurfew, drawBanner, drawTavern, drawHouse };
