/* Heartbeat (spec 23): header text for the time since the picture last changed. A timer, not frames. */
var Heartbeat = (function () {
  function ago(ms) {
    var s = Math.max(0, Math.floor((ms || 0) / 1000));
    if (s < 60) return s + ' s';
    var m = Math.floor(s / 60);
    if (m < 60) return m + ' min ' + (s % 60) + ' s';
    return Math.floor(m / 60) + ' h ' + (m % 60) + ' min';
  }
  function start(el, changedAt, now) {
    var clock = now || Date.now;
    function tick() {
      var c = changedAt();
      el.textContent = c == null ? 'waiting for the first snapshot' : 'unchanged for ' + ago(clock() - c);
    }
    tick();
    return setInterval(tick, 1000);
  }
  return { ago: ago, start: start };
})();
globalThis.Heartbeat = Heartbeat;
