/* living.js - the pictures of spec 23: ambient decoration (birds, fireflies, drifting smoke), the lane mark and the parcel.
 * Ambient motion is decoration only: it is drawn first, behind every village and station, with no text, no tooltip and no hit
 * region, and it never depends on the snapshot. t = 0 (still, reduced motion, a halted realm) draws none of it. */
import { art, TAU, COL } from './core.js';
import { ambientFrame } from '../life.js';

var BIRDS = [[0, 26, 11], [1, 668, 8], [2, 40, 14]];                 // seed, base y, speed (map units a second)
var FLIES = [[60, 60], [940, 90], [70, 640], [930, 620], [500, 18], [500, 684], [24, 340], [976, 380]];
var WISPS = [[18, 690], [982, 690]];

function ambient(c, t, w, h) {
  if (!t) return;
  var s = t / 1000;
  c.save();
  BIRDS.forEach(function (b) {
    var x = ((s * b[2] + b[0] * 380) % (w + 80)) - 40, y = b[1] + Math.sin(s * 0.7 + b[0]) * 6, up = ambientFrame(s * 2 + b[0] * 0.3, 'bird', 'breathe');
    c.strokeStyle = 'rgba(30,22,12,0.75)';
    c.lineWidth = 1.2;
    c.beginPath();
    c.moveTo(x - 5, y - (up ? 3 : 0)); c.lineTo(x, y); c.lineTo(x + 5, y - (up ? 3 : 0));
    c.stroke();
  });
  FLIES.forEach(function (f, i) {
    if (!ambientFrame(s, 'fly' + i, 'flicker')) return;
    c.fillStyle = 'rgba(240,220,120,0.8)';
    c.beginPath();
    c.arc(f[0] + Math.sin(s * 0.9 + i) * 5, f[1] + Math.cos(s * 0.6 + i) * 4, 1.6, 0, TAU);
    c.fill();
  });
  WISPS.forEach(function (p, i) {
    var f = ambientFrame(s, 'wisp' + i, 'smoke');
    for (var k = 0; k < 3; k++) {
      var rise = (f + k * 1.3) % 4;
      c.fillStyle = 'rgba(200,200,200,' + (0.28 - rise * 0.06).toFixed(2) + ')';
      c.beginPath();
      c.arc(p[0] + Math.sin(rise + k) * 3, p[1] - rise * 6, 2 + rise * 0.7, 0, TAU);
      c.fill();
    }
  });
  c.restore();
}

// The mark on a lane: a small gold diamond with a halo. It is state (a hand-off in the audit), so it is drawn still, not hidden, when motion is off.
function laneMark(c, x, y) {
  c.save();
  c.fillStyle = 'rgba(240,207,106,0.3)';
  c.beginPath(); c.arc(x, y, 7, 0, TAU); c.fill();
  c.fillStyle = COL.gold;
  c.strokeStyle = COL.outline;
  c.lineWidth = 0.8;
  c.beginPath(); c.moveTo(x, y - 4); c.lineTo(x + 4, y); c.lineTo(x, y + 4); c.lineTo(x - 4, y); c.closePath();
  c.fill(); c.stroke();
  c.restore();
}

// A parcel: a wrapped box tied with a cord (x, y top left; village-local units).
function parcel(c, x, y, w, h) {
  c.fillStyle = '#b98a54';
  c.strokeStyle = COL.outline;
  c.lineWidth = 0.7;
  c.fillRect(x, y, w, h); c.strokeRect(x, y, w, h);
  c.strokeStyle = '#7a2e24';
  c.beginPath(); c.moveTo(x + w / 2, y); c.lineTo(x + w / 2, y + h); c.moveTo(x, y + h / 2); c.lineTo(x + w, y + h / 2); c.stroke();
}

art.drawAmbient = ambient;
art.drawLaneMark = laneMark;
art.drawParcel = parcel;
export { ambient, laneMark, parcel };
