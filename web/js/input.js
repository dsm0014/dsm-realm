/* input.js - pointer input for the map (specs 04, 13): hit-testing, tooltips, zoom (1x to 4x) and pan.
 * Gestures: Ctrl+wheel and the + / - / Fit buttons; two-finger pinch; one-pointer drag to pan while zoomed;
 * Keyboard: arrows move between regions, Shift + arrows pan the zoomed map, Enter selects, Escape clears, + - 0 zoom.
 * double-click or double-tap zooms in at that point (or back to Fit when already zoomed). 
 * Map units are the 1000 x 700 logical units of the map; view() maps them onto the canvas.
 */
export const Input = (function () {
  'use strict';

  var MIN = 1, MAX = 4, MAP_W = 1000, MAP_H = 700;
  var z = 1, px = 0, py = 0;               // zoom, and the map point shown at the canvas top-left
  var canvas, stage, tipEl, regionsFn, scaleFn, repaint;
  var ptrs = {}, pinch = null, drag = null, moved = false, lastTap = 0;
  var focusTip = null, hasFocus = false, hooks = {};   // keyboard focus: the tooltip text identifies the focused region across repaints

  function clamp() {
    z = Math.max(MIN, Math.min(MAX, z));
    px = Math.max(0, Math.min(MAP_W - MAP_W / z, px));
    py = Math.max(0, Math.min(MAP_H - MAP_H / z, py));
  }
  function setTouchAction() { canvas.style.touchAction = z > 1 ? 'none' : 'pan-y'; }
  // Zoom to nz keeping the map point under (mx, my) fixed on screen.
  function zoomAt(nz, mx, my) {
    var fx = (mx - px) * z, fy = (my - py) * z;   // screen offset of the point, in map units * zoom
    z = Math.max(MIN, Math.min(MAX, nz));
    px = mx - fx / z; py = my - fy / z;
    clamp(); setTouchAction(); repaint();
  }
  function fit() { z = 1; px = 0; py = 0; setTouchAction(); repaint(); }

  // Set the canvas transform for the current zoom and pan.
  function view(ctx, dpr, scale) {
    var k = dpr * scale * z;
    ctx.setTransform(k, 0, 0, k, -px * k, -py * k);
  }
  function toMap(e) {
    var r = canvas.getBoundingClientRect(), s = scaleFn() * z;
    return { x: px + (e.clientX - r.left) / s, y: py + (e.clientY - r.top) / s };
  }
  function hitAt(p) {
    var regions = regionsFn();
    for (var i = regions.length - 1; i >= 0; i--) {
      var r = regions[i];
      if (p.x >= r.x && p.x <= r.x + r.w && p.y >= r.y && p.y <= r.y + r.h) return r;
    }
    // Nothing exactly under the pointer: a small clickable region still answers within 44 CSS pixels (spec 13), padded evenly, nearest centre
    // first, so a thumb can hit a scroll or a field. Exact hits above always win.
    var k = scaleFn() * z, best = null, bestD = Infinity;
    for (var j = 0; j < regions.length; j++) {
      var q = regions[j];
      if (!q.click) continue;
      var padX = Math.max(0, (44 / k - q.w) / 2), padY = Math.max(0, (44 / k - q.h) / 2);
      if (p.x >= q.x - padX && p.x <= q.x + q.w + padX && p.y >= q.y - padY && p.y <= q.y + q.h + padY) {
        var d = Math.hypot(p.x - (q.x + q.w / 2), p.y - (q.y + q.h / 2));
        if (d <= bestD) { best = q; bestD = d; }                     // ties go to the later (upper) region
      }
    }
    return best;
  }

  function showTip(e, text) {
    var box = stage.getBoundingClientRect();
    tipEl.textContent = text;
    tipEl.hidden = false;
    var x = e.clientX - box.left + 14, y = e.clientY - box.top + 14;
    tipEl.style.left = Math.max(4, Math.min(x, box.width - tipEl.offsetWidth - 4)) + 'px';
    tipEl.style.top = Math.max(4, Math.min(y, box.height - tipEl.offsetHeight - 4)) + 'px';
  }
  function hideTip() { tipEl.hidden = true; }

  function dist() { var a = Object.keys(ptrs).map(function (k) { return ptrs[k]; }); return Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y); }
  function mid() { var a = Object.keys(ptrs).map(function (k) { return ptrs[k]; }); return { clientX: (a[0].x + a[1].x) / 2, clientY: (a[0].y + a[1].y) / 2 }; }

  function onDown(e) {
    ptrs[e.pointerId] = { x: e.clientX, y: e.clientY };
    moved = false;
    var n = Object.keys(ptrs).length;
    if (n === 2) { pinch = { d: dist(), z: z }; drag = null; }
    else if (n === 1 && z > 1) drag = { x: e.clientX, y: e.clientY, px: px, py: py };
    if (n === 1 && e.pointerType === 'touch') {            // double tap
      var now = Date.now();
      if (now - lastTap < 320) { zoomAt(z > 1 ? 1 : 2.5, toMap(e).x, toMap(e).y); moved = true; }
      lastTap = now;
    }
  }
  function onMove(e) {
    if (ptrs[e.pointerId]) {
      ptrs[e.pointerId] = { x: e.clientX, y: e.clientY };
      if (pinch && Object.keys(ptrs).length === 2) {
        var m = toMap(mid());
        zoomAt(pinch.z * dist() / pinch.d, m.x, m.y);
        moved = true;
        return;
      }
      if (drag) {
        var dx = e.clientX - drag.x, dy = e.clientY - drag.y, s = scaleFn() * z;
        if (Math.abs(dx) + Math.abs(dy) > 6) moved = true;
        if (moved) { px = drag.px - dx / s; py = drag.py - dy / s; clamp(); repaint(); }
        return;
      }
    }
    var r = hitAt(toMap(e));
    canvas.style.cursor = r && r.click ? 'pointer' : 'default';
    if (r && r.tip) showTip(e, r.tip); else hideTip();
  }
  function onUp(e) {
    delete ptrs[e.pointerId];
    if (Object.keys(ptrs).length < 2) pinch = null;
    if (!Object.keys(ptrs).length) drag = null;
  }
  function onClick(e) {
    if (moved) { moved = false; e.stopImmediatePropagation(); return; }   // the end of a drag or pinch is not a click
    var r = hitAt(toMap(e));
    if (r && r.click) r.click();
  }

  // ---- keyboard: arrows move between focusable regions (villages, hamlets, stations), Enter selects, Escape clears
  function focusables() { return regionsFn().filter(function (r) { return r.focus; }); }
  function focusedRegion() {
    if (focusTip === null) return null;
    var l = focusables();
    for (var i = 0; i < l.length; i++) if (l[i].tip === focusTip) return l[i];
    return null;
  }
  function centre(r) { return { x: r.x + r.w / 2, y: r.y + r.h / 2 }; }
  function setFocus(r) {
    focusTip = r.tip;
    var c = centre(r);                                // when zoomed, bring the region into view
    if (z > 1 && (c.x < px || c.x > px + MAP_W / z || c.y < py || c.y > py + MAP_H / z)) { px = c.x - MAP_W / z / 2; py = c.y - MAP_H / z / 2; clamp(); }
    if (hooks.announce) hooks.announce(r.tip);
    repaint();
  }
  function moveFocus(dx, dy) {
    var list = focusables(), cur = focusedRegion(), best = null, score = Infinity;
    if (!list.length) return;
    if (!cur) {                                       // first focus: top-left in reading order
      list.sort(function (a, b) { return a.y - b.y || a.x - b.x; });
      return setFocus(list[0]);
    }
    var c = centre(cur);
    list.forEach(function (r) {
      var p = centre(r), vx = p.x - c.x, vy = p.y - c.y, along = dx ? vx * dx : vy * dy;
      if (r === cur || along <= 0) return;
      var s = along + 2 * (dx ? Math.abs(vy) : Math.abs(vx));
      if (s < score) { best = r; score = s; }
    });
    if (best) setFocus(best);
  }
  // Shift + arrow pans the zoomed map by an eighth of the view (nothing to pan at Fit); plain arrows move the focus.
  function panBy(dx, dy) {
    if (z <= 1) return;
    px += dx * MAP_W / z / 8; py += dy * MAP_H / z / 8;
    clamp(); repaint();
  }
  function onKey(e) {
    var k = e.key, arrows = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if (arrows[k] && e.shiftKey) { e.preventDefault(); panBy(arrows[k][0], arrows[k][1]); }
    else if (arrows[k]) { e.preventDefault(); moveFocus(arrows[k][0], arrows[k][1]); }
    else if (k === 'Enter' || k === ' ') { var r = focusedRegion(); if (r && r.click) { e.preventDefault(); r.click(); } }
    else if (k === 'Escape') { focusTip = null; if (hooks.escape) hooks.escape(); repaint(); }
    else if (k === '+' || k === '=') zoomAt(z * 1.5, px + MAP_W / z / 2, py + MAP_H / z / 2);
    else if (k === '-') zoomAt(z / 1.5, px + MAP_W / z / 2, py + MAP_H / z / 2);
    else if (k === '0') fit();
  }
  // The focus ring, drawn by the painter in map units after everything else.
  function drawFocus(ctx) {
    var r = hasFocus ? focusedRegion() : null;
    if (!r) return;
    ctx.save();
    ctx.strokeStyle = '#ffd266';
    ctx.lineWidth = 3;
    ctx.strokeRect(r.x - 3, r.y - 3, r.w + 6, r.h + 6);
    ctx.restore();
  }

  function button(label, title, fn) {
    var b = document.createElement('button');
    b.type = 'button'; b.textContent = label; b.title = title; b.setAttribute('aria-label', title);
    b.addEventListener('click', fn);
    return b;
  }

  // canvas, stage and tip element; regions() returns the current hit regions; scale() the canvas scale; repaint() redraws.
  // hooks: { escape(), announce(text) }
  function attach(c, s, tip, regions, scale, paintFn, h) {
    canvas = c; stage = s; tipEl = tip; regionsFn = regions; scaleFn = scale; repaint = paintFn; hooks = h || {};
    canvas.setAttribute('tabindex', '0');
    canvas.addEventListener('keydown', onKey);
    canvas.addEventListener('focus', function () {
      hasFocus = true;
      if (focusTip === null && typeof canvas.matches === 'function' && canvas.matches(':focus-visible')) moveFocus(0, 0);   // keyboard focus lands on the first village
      repaint();
    });
    canvas.addEventListener('blur', function () { hasFocus = false; repaint(); });
    setTouchAction();
    canvas.addEventListener('pointerdown', onDown);
    canvas.addEventListener('pointermove', onMove);
    canvas.addEventListener('pointerup', onUp);
    canvas.addEventListener('pointercancel', onUp);
    canvas.addEventListener('pointerleave', function (e) { hideTip(); if (!ptrs[e.pointerId]) return; onUp(e); });
    canvas.addEventListener('click', onClick);
    canvas.addEventListener('dblclick', function (e) { if (e.pointerType !== 'touch') { var m = toMap(e); zoomAt(z > 1 ? 1 : 2.5, m.x, m.y); } });
    canvas.addEventListener('wheel', function (e) {
      if (!e.ctrlKey && !e.metaKey) return;                // a plain wheel still scrolls the page
      e.preventDefault();
      var m = toMap(e);
      zoomAt(z * (e.deltaY < 0 ? 1.2 : 1 / 1.2), m.x, m.y);
    }, { passive: false });
    var bar = document.createElement('div');
    bar.className = 'zoombar';
    bar.appendChild(button('+', 'Zoom in', function () { zoomAt(z * 1.5, px + MAP_W / z / 2, py + MAP_H / z / 2); }));
    bar.appendChild(button('−', 'Zoom out', function () { zoomAt(z / 1.5, px + MAP_W / z / 2, py + MAP_H / z / 2); }));
    bar.appendChild(button('Fit', 'Show the whole map', fit));
    stage.appendChild(bar);
  }

  // The reduced-motion preference: its value now; onChange(value) is called when it changes.
  function reducedMotion(onChange) {
    var m = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
    if (m && m.addEventListener) m.addEventListener('change', function (e) { onChange(e.matches); });
    return !!(m && m.matches);
  }

  // Show the focus ring on the first village without a key press (screenshots: ?focus=1).
  function showFocus() { hasFocus = true; moveFocus(0, 0); }

  return { reducedMotion: reducedMotion, showFocus: showFocus, attach: attach, view: view, drawFocus: drawFocus, hideTip: hideTip, zoom: function () { return z; }, pan: function () { return { x: px, y: py }; }, fit: fit, zoomAt: zoomAt };
})();
