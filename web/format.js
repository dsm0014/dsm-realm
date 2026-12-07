/* format.js - small pure helpers shared by the browser modules (no DOM state, no canvas). Loaded first. */
var Fmt = (function () {
  'use strict';

  var STEP_STATES = ['queued', 'running', 'passed'];

  function txt(v) { return v === null || v === undefined || v === '' ? 'unknown' : String(v); }
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function shortName(name) { var s = txt(name); var i = s.lastIndexOf('/'); return i >= 0 ? s.slice(i + 1) : s; }
  function when(ts) { return num(ts) === null ? 'unknown' : new Date(ts * 1000).toLocaleString(); }
  function stateOf(s) { return s && typeof s.state === 'string' ? s.state : null; }

  // Element helper: text is always set with textContent, never innerHTML.
  function el(tag, attrs, kids) {
    var n = document.createElement(tag), k;
    for (k in (attrs || {})) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) continue;
      if (k === 'text') n.textContent = String(v);
      else if (k === 'className') n.className = v;
      else if (k.indexOf('on') === 0) n.addEventListener(k.slice(2), v);
      else n.setAttribute(k, v === true ? '' : String(v));
    }
    (kids || []).forEach(function (c) {
      if (c === null || c === undefined || c === false) return;
      n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    });
    return n;
  }


  // Text from the swarm as plain text: control characters removed (an escape sequence or newline cannot reshape a tooltip or a
  // row), and at most max characters, with an ellipsis. Markup is not interpreted anywhere (the DOM helper uses textContent and
  // the canvas draws text), so angle brackets stay as they are.
  function clean(v, max) {
    var t = txt(v).replace(/[\u0000-\u001f\u007f-\u009f]+/g, ' ').replace(/ {2,}/g, ' ').trim();
    return max && t.length > max ? t.slice(0, max - 1) + '\u2026' : t;
  }

  return { clean: clean, txt: txt, num: num, shortName: shortName, when: when, stateOf: stateOf, el: el, STEP_STATES: STEP_STATES };
})();
// global for the other modules and tests
globalThis.Fmt = Fmt;
