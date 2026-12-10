/* loop.js - the frame loop and the ambient clock (specs 09, 20, 23). No DOM of its own: the document, the frame request and the
 * timers come in as arguments, so a test can run it with fakes. Rules:
 *  - a hidden tab requests no frames (a pending one is cancelled and the ambient timer stops) and comes back with one redraw;
 *  - reduced motion, a still view (a named demo scenario) and a halted realm request no frames at all;
 *  - while something moves (animating()) frames follow the display; otherwise the ambient timer asks for one frame every 125 ms (8 fps).
 * o: { doc, raf(fn), caf(id), every(fn, ms), clear(id), paint(t), redraw(), reduced(), still(), halted(), animating(), ms }  */
export function createLoop(o) {
  var rafId = null, timer = null, ms = o.ms || 125;
  function allowed() { return !o.doc.hidden && !o.reduced() && !o.still(); }
  function schedule() { if (rafId === null && allowed()) rafId = o.raf(frame); }
  function frame(t) {
    rafId = null;
    if (!allowed()) return;
    o.paint(t);
    if (o.animating()) schedule();
  }
  function ambient() { if (allowed() && !o.halted()) schedule(); }
  function startTimer() { if (timer === null && !o.doc.hidden) timer = o.every(ambient, ms); }
  function stopTimer() { if (timer !== null) { o.clear(timer); timer = null; } }
  function onVisibility() {
    if (o.doc.hidden) {
      if (rafId !== null) { o.caf(rafId); rafId = null; }
      stopTimer();
    } else {
      startTimer();
      o.redraw();                                      // one redraw on return; the loop then carries on only if something moves
    }
  }
  return {
    schedule: schedule,
    onVisibility: onVisibility,
    start: function () { o.doc.addEventListener('visibilitychange', onVisibility); startTimer(); },
    pending: function () { return rafId !== null; },
    ticking: function () { return timer !== null; }
  };
}
