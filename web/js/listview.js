/* listview.js - the realm as text (spec 14): one row per village, one row per shared station, a one-sentence summary and the
 * page title. Pure: a snapshot in, strings out; every missing value is spelled "unknown".  */
import { Fmt } from './format.js';
import { Living } from './living.js';
export const ListView = (function () {
  'use strict';

  var txt = Fmt.txt, num = Fmt.num, when = Fmt.when, stateOf = Fmt.stateOf;

  function globalOf(w) { return (w && w.global) || {}; }
  function repoList(w) { return w && Array.isArray(w.repos) ? w.repos.filter(function (r) { return r && typeof r.repo === 'string'; }) : []; }
  function halted(g) { return g.paused === true || (Array.isArray(g.kill_switches) && g.kill_switches.length > 0); }

  function stateWord(rep) {
    if (rep.kind === 'unassigned') return 'not a repository (runs not tied to one)';
    if (rep.allowed === false) return 'closed (refused)';
    if (rep.running === undefined) return 'unknown';
    return rep.running === null ? 'idle' : 'running';
  }

  function stepSummary(rep) {
    var run = rep.running;
    if (run === undefined) return 'unknown';
    if (run === null) return 'none';
    var steps = run && Array.isArray(run.steps) ? run.steps : [], count = { passed: 0, running: 0, queued: 0, unknown: 0 };
    steps.forEach(function (s) { var k = stateOf(s); count[count.hasOwnProperty(k) ? k : 'unknown']++; });
    return steps.length + ' steps (inferred): ' + count.passed + ' passed, ' + count.running + ' running, ' + count.queued + ' queued' +
      (count.unknown ? ', ' + count.unknown + ' unknown' : '');
  }

  function lastRun(rep) {
    var r = rep.recent;
    if (r === undefined || r === null) return 'unknown';
    if (!Array.isArray(r) || !r.length) return 'no runs yet';
    var x = r[r.length - 1] || {};
    return txt(x.status) + (x.reason ? ' (' + x.reason + ')' : '') + ' · ' + txt(x.task) + ' · ' + when(x.ts);
  }

  function maintainer(rep) {
    if (rep.kind === 'unassigned') return 'not applicable';
    var m = rep.maintainer || {};
    return 'mode ' + txt(m.mode) + ' · ' + (m.suspended === true ? 'suspended' : m.suspended === false ? 'running' : 'suspended or running unknown') +
      ' · last pass ' + txt(m.last_status) + ' at ' + when(m.last_ts);
  }

  function slots(s) {
    s = s || {};
    return num(s.in_use) === null || num(s.cap) === null ? 'unknown' : s.in_use + ' of ' + s.cap + ' in use';
  }

  function villages(w) {
    return repoList(w).map(function (rep) {
      var run = rep.running;
      return { repo: rep.repo, label: rep.kind === 'unassigned' ? 'Runs with no repository' : rep.repo, state: stateWord(rep), task: run === undefined ? 'unknown' : run === null ? 'none' : txt(run.task),
               steps: stepSummary(rep), last: lastRun(rep), maintainer: maintainer(rep) };
    });
  }

  function handoffText(w) {
    var l = Living.handoffs(w, num(w && w.ts) === null ? 0 : w.ts);
    return l.length ? l.map(function (h) { return h.from + ' to ' + h.to; }).join('; ') : 'none';
  }

  function stations(w) {
    var g = globalOf(w), h = g.haiku || {}, gpu = g.gpu || {}, ex = g.executor;
    var used = num(h.used_today), cap = num(h.daily_cap), vu = num(gpu.vram_used_mb), vt = num(gpu.vram_total_mb);
    return [
      ['Realm', g.paused === true ? 'paused' : g.paused === false ? (halted(g) ? 'halted by a kill switch' : 'running') : 'unknown'],
      ['Kill switches', Array.isArray(g.kill_switches) ? (g.kill_switches.length ? g.kill_switches.join(', ') : 'none') : 'unknown'],
      ['Executor', ex && typeof ex === 'object' ? (ex.alive === true ? 'alive' : ex.alive === false ? 'offline' : 'unknown') : 'unknown'],
      ['Mill (local model slots)', slots(g.local_slots)],
      ['Haiku slots', slots(g.haiku_slots)],
      ['Granary (Haiku calls today)', used === null || cap === null ? 'unknown' : used + ' used of ' + cap + ', ' + Math.max(0, cap - used) + ' left'],
      ['River (GPU memory)', vu === null || vt === null ? 'unknown' : vu + ' of ' + vt + ' MB used'],
      ['Hand-offs (last 2 minutes)', handoffText(w)]
    ].map(function (p) { return { label: p[0], value: p[1] }; });
  }

  function model(w) { return { villages: villages(w), stations: stations(w) }; }

  // One sentence for the canvas label.
  function sentence(w) {
    if (!w) return 'Map of the kingdom: waiting for the realm.';
    var all = villages(w), v = all.filter(function (x) { return x.label === x.repo; }), n = {};
    v.forEach(function (x) { var k = x.state.split(' ')[0]; n[k] = (n[k] || 0) + 1; });
    var parts = ['running', 'idle', 'closed', 'unknown'].filter(function (k) { return n[k]; }).map(function (k) { return n[k] + ' ' + k; });
    var g = globalOf(w), st = stations(w);
    return 'Map of the kingdom: ' + v.length + ' villages' + (parts.length ? ' (' + parts.join(', ') + ')' : '') + (all.length > v.length ? ', and runs not tied to a repository (List view only)' : '') + '. Realm ' + st[0].value +
      '. Haiku calls: ' + st[5].value + '. Use the village list or the List view for keyboard access.' +
      (st[7].value === 'none' ? '' : ' Hand-off in the last 2 minutes: ' + st[7].value + '.');
  }

  function title(w) {
    if (!w) return 'dsm-realm';
    var running = villages(w).filter(function (v) { return v.state === 'running'; }).length;
    return 'dsm-realm: ' + (halted(globalOf(w)) ? 'halted' : running ? running + ' running' : 'idle');
  }

  return { model: model, sentence: sentence, title: title };
})();
