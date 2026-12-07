/* health.js - the realm's own health in words (spec 16): executor heartbeat, why things are fogged, how old the snapshot is.
 * Pure: a snapshot in, strings and booleans out. Loaded before app.js. */
var Health = (function () {
  'use strict';

  // What a failing source means on screen. The key is the part of a source error before the colon.
  var EFFECT = {
    'catalog': 'villages, tasks and maintainer modes are unknown',
    'audit': 'recent runs are unknown',
    'prometheus': 'the river, the mill gauges and the maintainer switch state are fogged',
    'executor': 'commands will not run',
    'haiku calls': 'the granary is fogged'
  };
  var STALE_SECONDS = 30;

  function global(world) { return (world && world.global) || {}; }

  // True only when the snapshot says the executor is not alive; a snapshot with no executor field says nothing.
  function executorOffline(world) {
    var e = global(world).executor;
    return !!e && typeof e === 'object' && e.alive === false;
  }

  // One sentence per source error: "prometheus (unreachable): the river ... are fogged".
  function notes(world) {
    var errs = global(world).source_errors;
    if (!Array.isArray(errs)) return [];
    return errs.filter(function (e) { return typeof e === 'string' && e; }).map(function (e) {
      var i = e.indexOf(':'), name = i >= 0 ? e.slice(0, i).trim() : e.trim(), detail = i >= 0 ? e.slice(i + 1).trim() : '';
      return name + (detail ? ' (' + detail + ')' : '') + ': ' + (EFFECT[name] || 'the affected part is fogged');
    });
  }

  // "snapshot 95 s old" when the snapshot is older than STALE_SECONDS, else ''. nowSec is the current time in seconds.
  function age(world, nowSec) {
    var ts = world && world.ts;
    if (typeof ts !== 'number' || !isFinite(ts) || typeof nowSec !== 'number') return '';
    var s = Math.round(nowSec - ts);
    return s > STALE_SECONDS ? 'snapshot ' + (s >= 120 ? Math.round(s / 60) + ' min' : s + ' s') + ' old' : '';
  }

  return { executorOffline: executorOffline, notes: notes, age: age, STALE_SECONDS: STALE_SECONDS };
})();
