/* ground.js - the scenery of spec 08: grass or stone tiles under each village, dirt tiles along the roads, water tiles in the river,
 * and the decoration and landmarks on the map. Adds floor, water, drawScenery and a tiled road to `art`; each falls back (returns false,
 * or draws the old procedural picture) when the scenery atlas is missing or art.scenery.on is false (?scenery=0, spec 08).
 * Decoration is behind every status element, a little dimmed, and has no tooltip, no hit region and no state: nothing here registers one.
 */
import { art } from './core.js';
import { atlas } from '../atlas.js';
import { SceneryLayout } from '../scenery-layout.js';

(function (art) {
  'use strict';

  var TILE_W = 25, TILE_H = 22.1, ROAD_TILE = 12, INSET = 4;   // INSET: atlas pixels cut from every tile edge (the tile's dark outline)
  function on(id) { return art.scenery.on && atlas.ready && atlas.has(id); }

  // A tile at (x, y) size w x h, mirrored left to right when flip is set.
  function tile(c, id, x, y, w, h, flip) {
    if (!flip) return atlas.tile(c, id, INSET, x, y, w, h);
    c.save();
    c.translate(x + w, y);
    c.scale(-1, 1);
    atlas.tile(c, id, INSET, 0, 0, w, h);
    c.restore();
    return true;
  }

  // The floor of a village panel: grass tiles (stone when the village is closed), muted so the status sprites stay the brightest thing.
  // Drawn once into a bitmap per village and copied. Returns false when it did not draw, so the caller draws the procedural soil.
  function floor(c, x, y, w, h, repo, closed) {
    var id = closed ? 'tile_stone_1' : 'tile_grass_1';
    if (!on(id)) return false;
    var cols = Math.ceil(w / TILE_W), rows = Math.ceil(h / TILE_H), fl = SceneryLayout.flips(repo, cols * rows);
    function paint(g) {
      for (var j = 0; j < rows; j++) for (var i = 0; i < cols; i++) tile(g, id, i * TILE_W - 0.4, j * TILE_H - 0.4, TILE_W + 0.8, TILE_H + 0.8, fl[j * cols + i]);
      g.fillStyle = closed ? 'rgba(14,10,8,0.62)' : 'rgba(20,15,6,0.6)';
      g.fillRect(0, 0, w, h);
    }
    var cv = art.bitmap('floor|' + repo + '|' + id + '|' + w + 'x' + h, w, h, c, paint);
    if (cv) c.drawImage(cv, x, y, w, h);
    else { c.save(); c.translate(x, y); paint(c); c.restore(); }
    return true;
  }

  // The river's water: tiles across the bed, drawn from the bottom up to the level wh (the caller has clipped to the bed).
  // The tiles are copied from a bitmap of the whole band. Returns false when it did not draw.
  function water(c, x0, y, w, h, wh) {
    if (!on('tile_water_1') || !on('tile_water_2')) return false;
    var cols = Math.ceil(w / 28), fl = SceneryLayout.flips('river', cols);
    function paint(g) {
      for (var i = 0; i < cols; i++) tile(g, i % 2 ? 'tile_water_2' : 'tile_water_1', i * (w / cols), 0, w / cols + 0.6, h, fl[i]);
      g.fillStyle = 'rgba(8,24,48,0.34)';                 // keeps the caption readable
      g.fillRect(0, 0, w, h);
    }
    var cv = art.bitmap('water|' + w + 'x' + h, w, h, c, paint);
    if (cv) c.drawImage(cv, 0, cv.height * (1 - wh / h), cv.width, cv.height * wh / h, x0, y + h - wh, w, wh);
    else { c.save(); c.beginPath(); c.rect(x0, y + h - wh, w, wh); c.clip(); c.translate(x0, y); paint(c); c.restore(); }
    c.fillStyle = 'rgba(190,230,255,0.85)';               // the surface line: the level reads against the dark bed
    c.fillRect(x0, y + h - wh, w, 1);
    return true;
  }

  // A road: the procedural road, or dirt tiles laid along it. The tiles are only a texture; the road carries no state.
  var plainRoad = art.road;
  function road(c, x1, y1, x2, y2) {
    if (!on('tile_dirt_1')) return plainRoad.apply(null, arguments);
    c.save();
    c.lineCap = 'round';
    c.strokeStyle = 'rgba(30,22,12,0.55)';
    c.lineWidth = ROAD_TILE + 1.5;
    c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke();
    var len = Math.hypot(x2 - x1, y2 - y1), n = Math.max(1, Math.floor(len / 7)), h = ROAD_TILE * 54 / 61;
    var fl = SceneryLayout.flips('road' + Math.round(x1 + y1 * 7), n + 1);
    for (var i = 0; i <= n; i++) tile(c, 'tile_dirt_1', x1 + (x2 - x1) * i / n - ROAD_TILE / 2, y1 + (y2 - y1) * i / n - h / 2, ROAD_TILE, h, fl[i]);
    c.restore();
  }

  // The decoration and the two landmarks, behind everything else. lay is Layout.layoutMap's result, map is Metrics.MAP.
  var cache = { sig: '', items: [] };
  function decor(c, lay, map, sig) {
    if (sig !== cache.sig) cache = { sig: sig, items: SceneryLayout.place(lay, map) };
    c.save();
    c.globalAlpha = 0.86;
    cache.items.forEach(function (it) { atlas.drawH(c, it.id, 0, it.x, it.y, it.h); });
    c.restore();
  }

  // The roads to the mill and the granary (and the hamlet lane), then the decoration. With the scenery on, the whole static layer is drawn
  // once into a bitmap and copied (spec 20); zoomed in past 2.5 device pixels per unit it is drawn directly, so it stays crisp.
  var layer = { key: '', k: 0, cv: null };
  function paintGround(c, lay, map, on, sig) {
    var mx = map.mill.x + map.mill.w / 2, my = map.mill.y + map.mill.h / 2, gx = map.granary.x + map.granary.w / 2;
    lay.ring.forEach(function (v) { art.road(c, v.cx, v.cy, mx, my); art.road(c, v.cx, v.cy, gx, my); });
    if (lay.laneY !== null) {                    // hamlets share one lane with a single trunk to the mill and granary
      art.road(c, 40, lay.laneY, 960, lay.laneY);
      art.road(c, 500, lay.laneY, mx, my);
      art.road(c, 500, lay.laneY, gx, my);
    }
    if (on) decor(c, lay, map, sig);
  }
  function drawMapGround(c, lay, map) {
    var on = art.scenery.on && atlas.ready;
    var sig = lay.ring.map(function (v) { return v.rep.repo + '|' + v.rep.allowed + '|' + v.x + '|' + v.y + '|' + v.s; }).join(';') + '#' + lay.hamlets.length + '#' + lay.laneY;
    var key = sig + '#' + on + (on ? atlas.has('tile_dirt_1') + '' + atlas.has('tree_oak') : '');
    var m = typeof document !== 'undefined' && typeof c.getTransform === 'function' ? c.getTransform() : null, k = m ? Math.max(1, Math.round(Math.hypot(m.a, m.b) * 2) / 2) : 0;
    if (!on || !k || k > 2.5) { paintGround(c, lay, map, on, sig); return; }
    if (layer.key !== key || layer.k !== k) {
      var cv = document.createElement('canvas'), g = cv.getContext('2d');
      cv.width = Math.ceil(map.w * k); cv.height = Math.ceil(map.h * k);
      g.scale(cv.width / map.w, cv.height / map.h);
      paintGround(g, lay, map, on, sig);
      layer = { key: key, k: k, cv: cv };
    }
    c.drawImage(layer.cv, 0, 0, map.w, map.h);
  }

  art.floor = floor;
  art.water = water;
  art.road = road;
  art.drawMapGround = drawMapGround;
  art.drawScenery = function (c, lay, map) { if (art.scenery.on && atlas.ready) decor(c, lay, map, lay.ring.map(function (v) { return v.rep.repo + '|' + v.rep.allowed + '|' + v.x + '|' + v.y + '|' + v.s; }).join(';')); };
})(art);
