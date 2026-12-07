/* demo.js - built-in sample snapshot for ?demo=1. No network. Repo names are generic placeholders.
 * Demo.step(world) advances one step state per call so the demo animates (see app.js).
 */
var Demo = (function () {
  'use strict';

  var ticks = 0;

  function sample(fixedNow) {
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
            task: 'swarm-example', run_id: 'demo-run-2', started_ts: now - 300,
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
          { id: 'demo-2', verb: 'run', repo: 'demo/beta', task: 'catalog-refresh', state: 'refused', message: 'busy' }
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

  return { sample: sample, step: step };
})();
