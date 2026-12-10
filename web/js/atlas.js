/* atlas.js - sprite atlas loader for dsm-realm. Plain browser JavaScript, no build step, no dependencies.
 *
 * atlas.load(imageUrl, jsonUrl) fetches the packed sprites (tools/pack_atlas.py writes assets/atlas.png and assets/atlas.json,
 * an object mapping each sprite id to {x, y, w, h, frames}; frames sit left to right, each w wide). It returns a Promise that
 * never rejects: on any failure atlas.ready stays false and every draw function returns false without drawing, so the caller
 * falls back to its own procedural drawing and the app works with no art at all.
 *
 * A sprite's anchor is its bottom centre. Every draw function returns true when it drew and false when the sprite is missing.
 */
export const atlas = (function () {
  'use strict';
  var sources = [];   // one { index, img } per atlas that loaded (the sprites, then the scenery); an id resolves to the first that has it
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
      sources.push({ index: v[0], img: v[1] }); api.ready = true;
      return api;
    }, function () {
      return api;   // this atlas is missing: its sprites stay false and draw procedurally
    });
  }

  function src(id) {
    for (var i = 0; i < sources.length; i++) if (Object.prototype.hasOwnProperty.call(sources[i].index, id)) return sources[i];
    return null;
  }
  function has(id) { return src(id) !== null; }
  function frames(id) { var s = src(id); return s ? s.index[id].frames : 0; }
  function size(id) { var s = src(id); return s ? { w: s.index[id].w, h: s.index[id].h } : null; }

  function pick(id, frame) {
    var s = src(id), e = s.index[id], n = e.frames, f = ((Math.floor(frame || 0) % n) + n) % n;
    return { sx: e.x + f * e.w, sy: e.y, w: e.w, h: e.h, img: s.img };
  }

  function blit(ctx, id, frame, dx, dy, dw, dh, inset) {
    var p = pick(id, frame), n = inset || 0;
    if (n) { p.sx += n; p.sy += n; p.w -= 2 * n; p.h -= 2 * n; }
    ctx.save();
    // Pixel art is smoothed only when it is drawn smaller than its source (device pixels per atlas pixel below 1); an integer or
    // enlarging draw stays crisp (spec 20). Without a transform (a test stub) the scale is the draw's own.
    var m = typeof ctx.getTransform === 'function' ? ctx.getTransform() : null, k = (dw / p.w) * (m ? Math.hypot(m.a, m.b) : 1);
    ctx.imageSmoothingEnabled = k < 0.999;
    if (ctx.imageSmoothingEnabled) ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(p.img, p.sx, p.sy, p.w, p.h, dx, dy, dw, dh);
    ctx.restore();
    return true;
  }

  // Bottom centre at (x, y); scale multiplies the atlas pixel size.
  function draw(ctx, id, frame, x, y, scale) {
    if (!has(id)) return false;
    var s = scale || 1, e = src(id).index[id];
    return blit(ctx, id, frame, x - e.w * s / 2, y - e.h * s, e.w * s, e.h * s);
  }

  // Bottom centre at (x, y), scaled so the sprite is `height` units tall.
  function drawH(ctx, id, frame, x, y, height) {
    if (!has(id)) return false;
    var e = src(id).index[id], s = height / e.h;
    return blit(ctx, id, frame, x - e.w * s / 2, y - height, e.w * s, height);
  }

  // Scaled to fit inside the box (bx, by, bw, bh), aspect kept, centred across and sitting on the box's bottom edge.
  function fit(ctx, id, frame, bx, by, bw, bh) {
    if (!has(id)) return false;
    var e = src(id).index[id], s = Math.min(bw / e.w, bh / e.h);
    return blit(ctx, id, frame, bx + (bw - e.w * s) / 2, by + bh - e.h * s, e.w * s, e.h * s);
  }

  // Stretched to exactly the box.
  function rect(ctx, id, frame, bx, by, bw, bh) {
    if (!has(id)) return false;
    return blit(ctx, id, frame, bx, by, bw, bh);
  }

  // Stretched to the box from the sprite's inner part, `inset` atlas pixels in from every edge (ground tiles: drops the dark outline).
  function tile(ctx, id, inset, bx, by, bw, bh) {
    if (!has(id)) return false;
    return blit(ctx, id, 0, bx, by, bw, bh, inset);
  }

  api.tile = tile;
  api.load = load; api.has = has; api.frames = frames; api.size = size;
  api.draw = draw; api.drawH = drawH; api.fit = fit; api.rect = rect;
  return api;
})();
