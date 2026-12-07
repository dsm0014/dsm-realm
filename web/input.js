/* input.js - pointer input for the map (specs 04, 13): hit-testing, tooltips, zoom (1x to 4x) and pan.
 * Gestures: Ctrl+wheel and the + / - / Fit buttons; two-finger pinch; one-pointer drag to pan while zoomed;
 * double-click or double-tap zooms in at that point (or back to Fit when already zoomed). Loaded before app.js.
 * Map units are the 1000 x 700 logical units of the map; view() maps them onto the canvas.
 */
var Input = (function () {
  'use strict';

  var MIN = 1, MAX = 4, MAP_W = 1000, MAP_H = 700;
  var z = 1, px = 0, py = 0;               // zoom, and the map point shown at the canvas top-left
  var canvas, stage, tipEl, regionsFn, scaleFn, repaint;
  var ptrs = {}, pinch = null, drag = null, moved = false, lastTap = 0;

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
    return null;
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

  function button(label, title, fn) {
    var b = document.createElement('button');
    b.type = 'button'; b.textContent = label; b.title = title; b.setAttribute('aria-label', title);
    b.addEventListener('click', fn);
    return b;
  }

  // canvas, stage and tip element; regions() returns the current hit regions; scale() the canvas scale; repaint() redraws.
  function attach(c, s, tip, regions, scale, paintFn) {
    canvas = c; stage = s; tipEl = tip; regionsFn = regions; scaleFn = scale; repaint = paintFn;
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

  return { attach: attach, view: view, hideTip: hideTip, zoom: function () { return z; }, fit: fit, zoomAt: zoomAt };
})();
