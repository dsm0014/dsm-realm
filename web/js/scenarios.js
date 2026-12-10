/* scenarios.js - named, deterministic demo worlds for ?demo=1&scenario=<name> (spec 21). Loaded after demo.js.
 * Fixed timestamps and no random numbers, so two renders of a scenario are identical. Names are generic placeholders.
 */
import { Demo } from './demo.js';
(function (Demo) {
  'use strict';

  var NOW = 1790000000;
  var NAMES = ['idle', 'running', 'halted', 'kill-switch', 'executor-offline', 'unknown', 'many', 'fleet', 'failures', 'long-names', 'living', 'unassigned'];

  function base() { return Demo.sample(NOW); }
  function run(status, i, pr) {
    return { ts: NOW - 3600 * (i + 1), task: 'task-' + (i % 3), run_id: 'r' + i, status: status, reason: status === 'ok' ? '' : status,
             chat_calls: 3, haiku_calls: 1, seconds: 60, dry_run: false, pr_url: pr ? 'https://example.com/pull/' + i : null };
  }
  function village(name, i, mode) {
    return { repo: 'demo/' + name, allowed: true, maintainer: { mode: mode || 'observe', suspended: null, last_ts: NOW - 600, last_status: 'ok', pass_running: false },
             running: null, last: i === 1 ? { task: 'task-1', run_id: 'r1', ts: NOW - 3600, status: 'ok', pr_url: null, did_work: true, steps: [{ id: 's0', title: 'summarise a.md', tag: 'normal', worker: 'chat', state: 'passed', deps: [] }, { id: 's1', title: 'research', tag: 'hard', worker: 'haiku', state: 'queued', deps: ['s0'] }] } : null, recent: [run('ok', i, true), run('ok', i + 1, false)], tasks: [{ name: 'task-0', kind: 'swarm' }] };
  }
  function many(n) {
    var w = base(), modes = ['observe', 'merge', 'merge-and-run'];
    w.repos = [];
    for (var i = 0; i < n; i++) w.repos.push(village('repo-' + (i < 10 ? '0' : '') + i, i, modes[i % 3]));
    w.repos[0].running = base().repos[0].running;
    return w;
  }

  var idle = function () { return BUILD.idle(); };
  var BUILD = {
    idle: function () {
      var w = base();
      w.repos[0].running = null;
      w.repos[0].recent = [run('ok', 0, true), run('failed', 1, false), run('ok', 2, true), run('skipped', 3, false)];
      w.global.local_slots.in_use = 0; w.global.haiku_slots.in_use = 0;
      return w;
    },
    running: base,
    halted: function () { var w = base(); w.global.paused = true; return w; },
    'kill-switch': function () { var w = base(); w.global.kill_switches = ['haiku-disabled']; return w; },
    'executor-offline': function () { var w = base(); w.global.executor = { alive: false, ts: NOW - 600 }; return w; },
    unknown: function () {
      var w = base();
      w.global = { paused: null, kill_switches: [], haiku: { used_today: null, daily_cap: null }, local_slots: { in_use: null, cap: null },
                   haiku_slots: { in_use: null, cap: null }, gpu: { vram_used_mb: null, vram_total_mb: null },
                   source_errors: ['catalog: missing', 'executor: no heartbeat', 'prometheus: unreachable'] };
      w.repos.forEach(function (r) { delete r.running; r.recent = null; r.maintainer = { mode: null, suspended: null, last_ts: null, last_status: null }; });
      return w;
    },
    many: function () { return many(20); },
    fleet: function () { return many(50); },
    failures: function () {
      var w = base();
      w.repos[0].recent = [run('failed', 0, false), run('capped', 1, false), run('skipped', 2, false), run('failed', 3, false), run('ok', 4, true)];
      w.repos[1].maintainer.last_status = 'failed';
      w.commands.recent = [{ id: 'f1', ts: NOW, verb: 'run', repo: 'demo/beta', task: 'catalog-refresh', state: 'refused', message: 'busy' }];
      return w;
    },
    living: function () {                           // a hand-off 30 s ago (and one 10 minutes ago), and a parcel for an open pull request (spec 23)
      var w = idle();
      w.global.handoffs = [{ from: 'demo/beta', to: 'demo/alpha', ts: NOW - 600 }, { from: 'demo/alpha', to: 'demo/beta', ts: NOW - 30 }];
      w.repos[0].pr = { state: 'open', url: 'https://github.com/demo/alpha/pull/7', number: 7, ts: NOW - 3600 };
      w.repos[1].pr = { state: 'merged', url: 'https://github.com/demo/beta/pull/2', number: 2, ts: NOW - 7200 };
      return w;
    },
    unassigned: function () {                       // runs with no repository: listed, never drawn as a village (the server marks it kind: "unassigned")
      var w = idle();
      w.repos.push({ repo: 'unassigned', kind: 'unassigned', allowed: null, maintainer: null, running: null, last: null, tasks: [],
                     recent: [{ ts: NOW - 86400 * 20, task: 'rehearsal-forced-failure', run_id: 'r20', status: 'failed', reason: 'forced failure', chat_calls: 0, haiku_calls: 0, seconds: 5, dry_run: false, pr_url: null }] });
      return w;
    },
    'long-names': function () {
      var w = base(), long = 'a-very-long-repository-name-that-keeps-going-and-going';
      w.repos[0].repo = 'demo/' + long;
      w.repos[0].running.task = 'an-extremely-long-task-name-for-the-quest-board';
      w.repos[0].running.steps.forEach(function (s) { s.title = 'a very long step title that does not fit: ' + s.title; });
      for (var i = 6; i < 18; i++) w.repos[0].running.steps.push({ id: 's' + i, title: 'extra step number ' + i, tag: 'normal', worker: i % 3 ? 'chat' : 'haiku', state: i < 9 ? 'passed' : null, deps: ['s' + (i - 1)] });   // 18 steps: the board draws 12 and counts the rest
      return w;
    }
  };

  Demo.scenarios = NAMES;
  // Read ?scenario= and ?still= from a query string: { world, still, error, q }. No scenario means the animated sample world.
  Demo.fromQuery = function (search) {
    var q = new URLSearchParams(search), name = q.get('scenario'), world = name ? Demo.scenario(name) : null;
    var w = world || Demo.sample(), f = parseFloat(q.get('gpu'));
    if (isFinite(f)) w.global.gpu = { vram_used_mb: Math.round(Math.max(0, Math.min(1, f)) * 16384), vram_total_mb: 16384 };   // ?gpu=0.7 gives the river a level (screenshots)
    return { world: w, still: q.get('still') === '1' || (!!world && q.get('animate') !== '1'),   // ?animate=1 lets a scenario's clock run (perf and motion checks)
                  q: q,
             error: name && !world ? 'Unknown scenario "' + name + '". Known: ' + NAMES.join(', ') + '.' : '' };
  };
  // The world for a scenario name, or null when the name is unknown.
  Demo.scenario = function (name) { return Object.prototype.hasOwnProperty.call(BUILD, name) ? BUILD[name]() : null; };
})(Demo);
