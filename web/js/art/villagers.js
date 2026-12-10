/* villagers.js - the stick-figure villagers (farmer, cook, fisher, crier, guard, rester). */
import { art, TAU, COL, M, A, tick } from './core.js';
import { atlas } from '../atlas.js';

const TUNIC = { farmer: '#9a7437', cook: '#b5483a', fisher: '#3f6e8f', crier: '#7a4fa0', idle: '#6f7a5a', guard: '#4f5a66' };
const VILLAGER_H = M.villager;
function villagerSprite(kind, pose, t) {
  if (!A()) return null;
  if (kind === 'farmer') return pose === 'work' ? { id: 'farmer_work', f: tick(t, 4, 140) } : { id: 'farmer_idle', f: tick(t, 2, 500) };
  if (kind === 'cook') return pose === 'stir' ? { id: 'cook_stir', f: tick(t, 4, 130) } : { id: 'cook_idle', f: tick(t, 2, 500) };
  if (kind === 'fisher') return pose === 'fish' ? { id: 'fisher_reel', f: tick(t, 2, 450) } : { id: 'fisher_sit', f: tick(t, 2, 600) };
  if (kind === 'crier') return pose === 'bell' ? { id: 'crier_ring', f: t ? tick(t, 4, 160) : 2 } : { id: 'crier_idle', f: tick(t, 2, 500) };
  if (kind === 'guard') return { id: 'guard_stand', f: tick(t, 2, 700) };
  return pose === 'sit' ? { id: 'rester_sit', f: tick(t, 2, 700) } : { id: 'rester_drink', f: tick(t, 2, 900) };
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

art.drawVillager = drawVillager;
export { drawVillager };
