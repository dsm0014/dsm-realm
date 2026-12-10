/* world.js - helpers over the snapshot: the repos to draw (with a replay or ghost plan applied), halted, haiku left, busy.
 * Pure: the page state comes in as an argument, nothing is read from the DOM. */
import { Fmt } from './format.js';
import { PlanView } from './planview.js';
import { Replay } from './replay.js';
import { Maint } from './maint.js';

export function halted(g) { return !!g && (g.paused === true || (Array.isArray(g.kill_switches) && g.kill_switches.length > 0)); }
export function glob(world) { return (world && world.global) || {}; }
export function repos(state) {
  var list = state.world && Array.isArray(state.world.repos)
    ? state.world.repos.filter(function (r) { return r && typeof r.repo === 'string'; }).map(function (r) {
      return Maint.passRunning(state.world, r.repo) ? Object.assign({}, r, { pass_running: true }) : r;      // the crier rings only then (spec 05)
    })
    : [];
  var rp = state.replay, pv = state.plan;                 // a replayed village shows the past run; a planned one its ghosted plan; the others stay live
  if (pv && !list.some(function (r) { return PlanView.active(pv, r, Date.now()); })) pv = state.plan = null;
  return rp || pv ? list.map(function (r) {
    return rp && r.repo === rp.repo ? Object.assign({}, r, { running: Replay.runningAt(rp.detail, rp.t) }) : pv && r.repo === pv.repo ? Object.assign({}, r, { ghost: pv.plan }) : r;
  }) : list;
}
// The pseudo-repo of runs that belong to no repository (server marks it kind: "unassigned"): never a village on the map.
export function isUnassigned(rep) { return !!rep && rep.kind === 'unassigned'; }
export function mapRepos(state) { return repos(state).filter(function (r) { return !isUnassigned(r); }); }
export function findRepo(state, name) {
  var list = repos(state);
  for (var i = 0; i < list.length; i++) if (list[i].repo === name) return list[i];
  return null;
}
// running: null = idle, an object = running, undefined = unknown (treated as busy, to be safe).
export function anyBusy(state) { return repos(state).some(function (r) { return r.running !== null; }); }
export function haikuLeft(world) {
  var h = glob(world).haiku || {}, used = Fmt.num(h.used_today), cap = Fmt.num(h.daily_cap);
  return used === null || cap === null ? null : Math.max(0, cap - used);
}
export function statusWord(rep) {
  if (isUnassigned(rep)) return 'runs, no repository';
  if (rep.allowed === false) return 'refused';
  if (rep.running === undefined) return 'unknown';
  return rep.running === null ? 'idle' : 'running';
}
