/* core.js - the shared drawing helpers for the art modules: palette, state colours, rounded rectangles, text, fog, animation tick.
 * Every art module registers its draw functions on the one `art` object exported here, so callers keep calling art.drawX.
 * Unknown values are drawn with fog() and a "?" so nothing unknown is drawn as if it were known. Angles are in radians.
 */
import { atlas } from '../atlas.js';
import { Metrics } from '../metrics.js';

const TAU = Math.PI * 2;
const COL = {
  bg: '#17120c', ink: '#f1e4c6', muted: '#aa9873', gold: '#e0b04a',
  ground: '#3b2e1e', groundEdge: '#1b140b', soil: '#5a3d24', furrow: '#402a18',
  stem: '#7aa04a', crop: '#7aa04a', cropGold: '#e0b84a', skin: '#e7c6a0', outline: '#24180c',
  wood: '#6b4e2e', woodDark: '#4a331d', roof: '#7a2e24', stone: '#8a8070', stoneLit: '#f0cf6a',
  water: '#2f6f94', bed: '#2a2118', grain: '#d8b45a', fire: '#e8702a',
  fog: 'rgba(150,150,160,0.6)', road: 'rgba(200,170,110,0.45)', paper: '#e9dcc0', unknown: '#5a5a5a'
};
const STATE = { queued: '#6d6255', running: '#58a6d8', passed: '#7fb069' };
const STATUS = { ok: '#7fb069', failed: '#c8553d', capped: '#e0a030', skipped: '#8a8a8a' };

// ---- sprites: assets/atlas.png through atlas.js. Every draw function tries its sprite first and keeps its procedural drawing
// as the fallback, so a missing atlas or a missing sprite changes nothing else.
const M = Metrics.H;                                // sprite heights (web/metrics.js)
function A() { return atlas.ready ? atlas : null; }
function tick(t, n, ms) { return t ? Math.floor(t / ms) % n : 0; }  // animation frame from the clock; t = 0 or unset is the still frame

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
  var qh = Math.max(7, Math.min(h * 0.85, M.questionMax));
  if ((label || '?') === '?' && A() && atlas.drawH(c, 'question_mark', 0, x + w / 2, y + h / 2 + qh / 2, qh)) return;    // the stone question mark
  text(c, label || '?', x + w / 2, y + h / 2, Math.max(4, Math.min(h * 0.6, 11)), '#f2f2f2', 'center', true);
}


const art = { scenery: { on: true }, COL: COL, rr: rr, tick: tick, text: text, clip: clip, fog: fog, stateColor: stateColor, statusColor: statusColor };
export { art, TAU, COL, STATE, STATUS, M, A, tick, stateColor, statusColor, rr, clip, text, fog };
