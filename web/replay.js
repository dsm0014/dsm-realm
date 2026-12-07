/* replay.js - the state of a past run at a moment (spec 11). Pure: the run's plan with each step's finish time in, step states
 * out. A step is `passed` once its finish time is reached, `running` when every dependency has passed and it has not, `queued`
 * otherwise (the same inference the live view makes from the run directory). Loaded before app.js. */
var Replay = (function () {
  'use strict';

  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }

  // detail: { start, end, steps: [{ id, title, tag, worker, deps, finished_ts }] }. The time is clamped into [start, end].
  function clamp(detail, t) {
    var a = num(detail && detail.start), b = num(detail && detail.end), x = num(t);
    if (a === null) a = 0;
    if (b === null || b < a) b = a;
    return x === null ? a : Math.max(a, Math.min(b, x));
  }

  // The village's `running` object as the live view would have it at time t, or null when the run has no detail.
  function runningAt(detail, t, task) {
    if (!detail || !Array.isArray(detail.steps) || !detail.steps.length) return null;
    var at = clamp(detail, t), done = {};
    detail.steps.forEach(function (s) { if (num(s.finished_ts) !== null && s.finished_ts <= at) done[s.id] = true; });
    var steps = detail.steps.map(function (s) {
      var deps = Array.isArray(s.deps) ? s.deps : [];
      var state = done[s.id] ? 'passed' : deps.every(function (d) { return done[d]; }) ? 'running' : 'queued';
      return { id: s.id, title: s.title, tag: s.tag, worker: s.worker, state: state, deps: deps };
    });
    return { task: task || (detail.audit && detail.audit.task) || null, run_id: detail.run_id, started_ts: num(detail.start), steps: steps, dry_run: !!(detail.audit && detail.audit.dry_run) };
  }

  // The moments worth a tick on the scrubber: each step's finish time, sorted and without repeats.
  function ticks(detail) {
    var seen = {}, out = [];
    ((detail && detail.steps) || []).forEach(function (s) {
      var t = num(s.finished_ts);
      if (t !== null && !seen[t]) { seen[t] = true; out.push(t); }
    });
    return out.sort(function (a, b) { return a - b; });
  }

  return { runningAt: runningAt, ticks: ticks, clamp: clamp };
})();
// global for the other modules and tests
globalThis.Replay = Replay;
