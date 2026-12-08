/* Heartbeat (spec 23): time since the last change, as header text. */
var Heartbeat = (function () {
  function ago(ms) {
    var s = Math.max(0, Math.floor((ms || 0) / 1000));
    if (s < 60) return s + ' s';
    var m = Math.floor(s / 60);
    if (m < 60) return m + ' min ' + (s % 60) + ' s';
    return Math.floor(m / 60) + ' h ' + (m % 60) + ' min';
  }
  // frozen(): true in a still scenario; the badge then hides.
  function start(el, changedAt, now, frozen) {
    var clock = now || Date.now;
    function tick() {
      var c = changedAt();
      el.hidden = !!(frozen && frozen());
      el.textContent = c == null ? 'waiting for the first snapshot' : 'unchanged for ' + ago(clock() - c);
    }
    tick();
    return setInterval(tick, 1000);
  }
  return { ago: ago, start: start };
})();
globalThis.Heartbeat = Heartbeat;
