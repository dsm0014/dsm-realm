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
  var SUPPORTED_VERSION = 1;                         // the snapshot contract version this page understands (SNAPSHOT_VERSION in realm/state.py)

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

  // Why this page cannot draw the snapshot ('' when it can): a version it does not know. No version at all is an older server and is drawn.
  function versionProblem(world) {
    var v = world && world.version;
    if (v === undefined || v === null || v === SUPPORTED_VERSION) return '';
    return 'Version mismatch: this page understands snapshot version ' + SUPPORTED_VERSION + ' and the server sent ' + (typeof v === 'number' ? v : 'something else') + '. Reload the page; if it persists the realm server and page are from different releases.';
  }

  // "snapshot 95 s old" when the snapshot is older than STALE_SECONDS, else ''. nowSec is the current time in seconds.
  function age(world, nowSec) {
    var ts = world && world.ts;
    if (typeof ts !== 'number' || !isFinite(ts) || typeof nowSec !== 'number') return '';
    var s = Math.round(nowSec - ts);
    return s > STALE_SECONDS ? 'snapshot ' + (s >= 120 ? Math.round(s / 60) + ' min' : s + ' s') + ' old' : '';
  }

  // Why commands cannot be sent right now ('' when they can). s: { demo, replay, world, sessionKnown, commandsEnabled, token } (the page's
  // state). The order matters: the first reason that applies is the one shown. A replay always blocks, so a replay never sends a command.
  function block(s) {
    if (s.demo) return 'Demo mode: commands are off.';
    if (s.replay) return 'Replay is not live: close it to send commands.';
    if (executorOffline(s.world)) return 'The executor is offline, so commands would not run.';
    if (!s.sessionKnown) return 'Command session status unknown.';
    if (!s.commandsEnabled) return 'Commands are disabled on this server.';
    if (!s.token) return 'Enter the command token first.';
    return '';
  }

  return { block: block, executorOffline: executorOffline, notes: notes, age: age, versionProblem: versionProblem, STALE_SECONDS: STALE_SECONDS };
})();
// global for the other modules and tests
globalThis.Health = Health;
