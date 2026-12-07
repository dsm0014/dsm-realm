/* atlas.js - sprite atlas loader for dsm-realm. Plain browser JavaScript, no build step, no dependencies.
 *
 * atlas.load(imageUrl, jsonUrl) fetches the packed sprites (tools/pack_atlas.py writes assets/atlas.png and assets/atlas.json,
 * an object mapping each sprite id to {x, y, w, h, frames}; frames sit left to right, each w wide). It returns a Promise that
 * never rejects: on any failure atlas.ready stays false and every draw function returns false without drawing, so the caller
 * falls back to its own procedural drawing and the app works with no art at all.
 *
 * A sprite's anchor is its bottom centre. Every draw function returns true when it drew and false when the sprite is missing.
 */
var atlas = (function () {
  'use strict';
  var index = null, img = null;
  var api = { ready: false };

  function load(imageUrl, jsonUrl) {
    var data = fetch(jsonUrl).then(function (r) {
      if (!r.ok) throw new Error('atlas.json ' + r.status);
      return r.json();
    });
    var image = new Promise(function (resolve, reject) {
      var i = new Image();
      i.onload = function () { resolve(i); };
      i.onerror = function () { reject(new Error('atlas.png')); };
      i.src = imageUrl;
    });
    return Promise.all([data, image]).then(function (v) {
      index = v[0]; img = v[1]; api.ready = true;
      return api;
    }, function () {
      api.ready = false;
      return api;
    });
  }

  function has(id) { return api.ready && Object.prototype.hasOwnProperty.call(index, id); }
  function frames(id) { return has(id) ? index[id].frames : 0; }
  function size(id) { return has(id) ? { w: index[id].w, h: index[id].h } : null; }

  function pick(id, frame) {
    var e = index[id], n = e.frames, f = ((Math.floor(frame || 0) % n) + n) % n;
    return { sx: e.x + f * e.w, sy: e.y, w: e.w, h: e.h };
  }

  function blit(ctx, id, frame, dx, dy, dw, dh) {
    var p = pick(id, frame);
    ctx.save();
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, p.sx, p.sy, p.w, p.h, dx, dy, dw, dh);
    ctx.restore();
    return true;
  }

  // Bottom centre at (x, y); scale multiplies the atlas pixel size.
  function draw(ctx, id, frame, x, y, scale) {
    if (!has(id)) return false;
    var s = scale || 1, e = index[id];
    return blit(ctx, id, frame, x - e.w * s / 2, y - e.h * s, e.w * s, e.h * s);
  }

  // Bottom centre at (x, y), scaled so the sprite is `height` units tall.
  function drawH(ctx, id, frame, x, y, height) {
    if (!has(id)) return false;
    var e = index[id], s = height / e.h;
    return blit(ctx, id, frame, x - e.w * s / 2, y - height, e.w * s, height);
  }

  // Scaled to fit inside the box (bx, by, bw, bh), aspect kept, centred across and sitting on the box's bottom edge.
  function fit(ctx, id, frame, bx, by, bw, bh) {
    if (!has(id)) return false;
    var e = index[id], s = Math.min(bw / e.w, bh / e.h);
    return blit(ctx, id, frame, bx + (bw - e.w * s) / 2, by + bh - e.h * s, e.w * s, e.h * s);
  }

  // Stretched to exactly the box.
  function rect(ctx, id, frame, bx, by, bw, bh) {
    if (!has(id)) return false;
    return blit(ctx, id, frame, bx, by, bw, bh);
  }

  api.load = load; api.has = has; api.frames = frames; api.size = size;
  api.draw = draw; api.drawH = drawH; api.fit = fit; api.rect = rect;
  return api;
})();
// global for the other modules and tests
globalThis.atlas = atlas;
