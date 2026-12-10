/* demo.js - built-in sample snapshot for ?demo=1. No network. Repo names are generic placeholders.
 * Demo.step(world) advances one step state per call so the demo animates (see app.js).
 */
export const Demo = (function () {
  'use strict';

  var ticks = 0;

  // The sample world. The animated one (no fixed time) also shows a hand-off and an open pull request (spec 23); the scenarios add them on purpose.
  function sample(fixedNow) {
    var w = build(fixedNow), now = w.ts;
    w.global.handoffs = [];
    w.repos.forEach(function (r) { r.pr = null; });
    if (!fixedNow) { w.global.handoffs = [{ from: 'demo/alpha', to: 'demo/beta', ts: now - 20 }]; w.repos[0].pr = { state: 'open', url: 'https://github.com/demo/alpha/pull/7', number: 7, ts: now - 3600 }; }
    return w;
  }
  function build(fixedNow) {
    var now = fixedNow || Math.floor(Date.now() / 1000);
    return {
      version: 1,
      ts: now,
      global: {
        paused: false,
        kill_switches: [],
        haiku: { used_today: 137, daily_cap: 200 },
        local_slots: { in_use: 1, cap: 2 },
        haiku_slots: { in_use: 1, cap: 2 },
        gpu: { vram_used_mb: null, vram_total_mb: null },   // unknown: the river is fogged
        source_errors: ['prometheus: unreachable']
      },
      repos: [
        {
          repo: 'demo/alpha',
          allowed: true,
          maintainer: { mode: 'merge-and-run', suspended: null, last_ts: now - 600, last_status: 'ok' },
          running: {
            task: 'swarm-example', run_id: 'demo-run-2', started_ts: now - 300, dry_run: false,
            steps: [
              { id: 's0', title: 'summarise a.md', tag: 'normal', worker: 'chat', state: 'passed', deps: [] },
              { id: 's1', title: 'summarise b.md', tag: 'normal', worker: 'chat', state: 'passed', deps: [] },
              { id: 's2', title: 'index the docs', tag: 'normal', worker: 'chat', state: 'running', deps: ['s0'] },
              { id: 's3', title: 'draft changelog', tag: 'normal', worker: 'chat', state: null, deps: ['s1'] },
              { id: 's4', title: 'search prior art for parsers', tag: 'hard', worker: 'haiku', state: 'running', deps: [] },
              { id: 's5', title: 'resolve merge conflicts', tag: 'hard', worker: 'haiku', state: 'queued', deps: ['s2', 's4'] }
            ]
          },
          recent: [
            { ts: now - 3600, task: 'swarm-example', run_id: 'demo-run-1', status: 'ok', reason: '', chat_calls: 7, haiku_calls: 2, seconds: 120, dry_run: false, pr_url: 'https://example.com/pull/1' },
            { ts: now - 7200, task: 'nightly-lint', run_id: 'demo-run-0', status: 'failed', reason: 'tests red', chat_calls: 3, haiku_calls: 0, seconds: 44, dry_run: false, pr_url: null },
            { ts: now - 9000, task: 'swarm-example', run_id: 'demo-run-x', status: 'capped', reason: 'daily cap', chat_calls: 0, haiku_calls: 0, seconds: 1, dry_run: true, pr_url: null }
          ],
          tasks: [{ name: 'swarm-example', kind: 'swarm' }, { name: 'nightly-lint', kind: 'swarm' }]
        },
        {
          repo: 'demo/beta',
          allowed: true,
          maintainer: { mode: 'observe', suspended: true, last_ts: now - 5000, last_status: 'capped' },
          running: null,
          recent: [
            { ts: now - 20000, task: 'catalog-refresh', run_id: 'r9', status: 'skipped', reason: 'no changes', chat_calls: 0, haiku_calls: 0, seconds: 2, dry_run: false, pr_url: null },
            { ts: now - 40000, task: 'catalog-refresh', run_id: 'r8', status: 'ok', reason: '', chat_calls: 4, haiku_calls: 1, seconds: 61, dry_run: false, pr_url: null }
          ],
          tasks: [{ name: 'catalog-refresh', kind: 'swarm' }]
        },
        {
          repo: 'demo/locked',
          allowed: false,
          maintainer: { mode: 'observe', suspended: null, last_ts: null, last_status: null },
          running: null,
          recent: null,
          tasks: []
        }
      ],
      commands: {
        recent: [
          { id: 'demo-1', verb: 'plan', repo: 'demo/alpha', task: 'swarm-example', state: 'done', message: 'dry run wrote a plan' },
          { id: 'demo-2', verb: 'run', repo: 'demo/beta', task: 'catalog-refresh', state: 'refused', message: 'busy' },
          { id: 'demo-3', verb: 'plan', repo: 'demo/beta', task: 'catalog-refresh', state: 'done', message: 'finished ok',
            plan: { task: 'catalog-refresh', steps: [{ id: 'f1', title: 'fetch the catalog', tag: 'normal', deps: [] }, { id: 'f2', title: 'diff against last run', tag: 'normal', deps: ['f1'] },
                                                   { id: 'f3', title: 'write the digest', tag: 'hard', deps: ['f2'] }, { id: 'f4', title: 'update the index', tag: 'normal', deps: ['f2'] }] } }
        ]
      }
    };
  }

  // Advance the sample run by one change: finish a running step, else start a ready one, else restart the cycle.
  function step(prev) {
    var w = JSON.parse(JSON.stringify(prev));
    ticks += 1;
    w.ts = Math.floor(Date.now() / 1000);
    var run = w.repos[0].running;
    if (!run) return w;
    var steps = run.steps, passed = {};
    steps.forEach(function (s) { if (s.state === 'passed') passed[s.id] = true; });
    var running = steps.filter(function (s) { return s.state === 'running'; });
    if (running.length) {
      running[0].state = 'passed';
    } else {
      var ready = steps.filter(function (s) {
        return s.state === 'queued' && s.deps.every(function (d) { return passed[d]; });
      });
      if (ready.length) {
        ready[0].state = 'running';
        w.global.haiku.used_today = Math.min(w.global.haiku.daily_cap, w.global.haiku.used_today + 1);
      } else {
        steps.forEach(function (s) {
          if (s.id === 's0' || s.id === 's1') s.state = 'passed';
          else if (s.id === 's2' || s.id === 's4') s.state = 'running';
          else if (s.id === 's5') s.state = 'queued';
        });
      }
    }
    w.global.local_slots.in_use = steps.filter(function (s) { return s.worker === 'chat' && s.state === 'running'; }).length;
    w.global.haiku_slots.in_use = steps.filter(function (s) { return s.worker === 'haiku' && s.state === 'running'; }).length;
    return w;
  }

  // Sample history for the replay view in demo mode (fixed times; only demo/alpha has any). Same shapes as /api/runs.
  var T0 = 1790000000 - 7200;
  var HIST_STEPS = [['s0', 'summarise a.md', [], 40, 'chat'], ['s1', 'summarise b.md', [], 55, 'chat'], ['s2', 'index the docs', ['s0'], 110, 'chat'],
                    ['s3', 'draft changelog', ['s1'], 150, 'chat'], ['s4', 'search prior art for parsers', [], 90, 'haiku'], ['s5', 'resolve merge conflicts', ['s2', 's4'], 240, 'haiku']];
  var history = {
    runs: function (repo) {
      var rows = repo !== 'demo/alpha' ? [] : [
        { run_id: 'demo-hist-2', task: 'swarm-example', status: 'ok', reason: '', ts: T0 + 3000, seconds: 240, chat_calls: 7, haiku_calls: 2, dry_run: false, pr_url: 'https://example.com/pull/1', has_detail: true },
        { run_id: 'demo-hist-3', task: 'repo-work-demo-alpha', status: 'failed', reason: 'tests failed', ts: T0 + 2000, seconds: 36, chat_calls: 0, haiku_calls: 3, dry_run: false, pr_url: null, has_detail: true },
        { run_id: 'demo-hist-1', task: 'nightly-lint', status: 'failed', reason: 'tests red', ts: T0 + 1000, seconds: 44, chat_calls: 3, haiku_calls: 0, dry_run: false, pr_url: null, has_detail: false }];
      return Promise.resolve({ repo: repo, runs: rows });
    },
    detail: function (id) {
      if (id === 'demo-hist-3') {                           // a repo-work run: no plan kept, the steps are its output files
        return Promise.resolve({ run_id: id, has_detail: true, plan_known: false, start: T0 + 1964, end: T0 + 2000, audit: { task: 'repo-work-demo-alpha', status: 'failed', dry_run: false },
          steps: [{ id: 's1', title: 's1', tag: null, worker: null, deps: [], finished_ts: T0 + 1993 }, { id: 's2', title: 's2', tag: null, worker: null, deps: [], finished_ts: T0 + 1994 }] });
      }
      if (id !== 'demo-hist-2') return Promise.reject(new Error('no such run'));
      return Promise.resolve({ run_id: id, has_detail: true, start: T0 + 2760, end: T0 + 3000, audit: { task: 'swarm-example', status: 'ok', dry_run: false },
        steps: HIST_STEPS.map(function (s) { return { id: s[0], title: s[1], tag: s[4] === 'haiku' ? 'hard' : 'normal', worker: s[4], deps: s[2], finished_ts: T0 + 2760 + s[3] }; }) });
    }
  };

  return { sample: sample, step: step, history: history };
})();
