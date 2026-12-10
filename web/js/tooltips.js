/* tooltips.js - tooltip text for the map, in words (spec 04). Pure: strings in, strings out.  */
import { Fmt } from './format.js';
export const Tips = (function () {
  'use strict';

  var txt = Fmt.txt, clean = Fmt.clean, when = Fmt.when, stateOf = Fmt.stateOf;

  function village(rep) {
    var run = rep.running;
    if (rep.kind === 'unassigned') return 'Runs not tied to a repository: not a village, so no allowlist state' + (run ? ' · running ' + txt(run.task) : '');
    var access = rep.allowed === false ? 'refused (not in the allowlist)' : rep.allowed === true ? 'allowed' : 'allowed: unknown';
    var work = run === undefined ? 'run state unknown' : run === null ? 'idle' : 'running ' + txt(run.task);
    return rep.repo + ' · ' + access + ' · ' + work;
  }
  function step(s) {
    return clean(s.id, 40) + ' · ' + clean(s.title, 80) + ' · tag ' + clean(s.tag, 20) + ' · worker ' + clean(s.worker, 20) + ' · state ' + txt(stateOf(s)) + ' (inferred from the run directory)';
  }
  function planStep(s) {
    return clean(s.id, 40) + ' · ' + clean(s.title, 80) + ' · tag ' + clean(s.tag, 20) + ' · planned only, nothing has run';
  }
  function board(run) {
    if (run === undefined) return 'Quest board: run state unknown';
    if (run === null) return 'Quest board: no quest, villagers are idle';
    return 'Quest: ' + txt(run.task) + ' · run ' + txt(run.run_id) + ' · started ' + when(run.started_ts);
  }
  function maintainer(mt) {
    return 'Maintainer: mode ' + txt(mt.mode) + ' · suspended ' + txt(mt.suspended) + ' · last ' + txt(mt.last_status) + ' at ' + when(mt.last_ts);
  }
  function recent(r) {
    if (!r || typeof r !== 'object') return 'Run: unknown';
    return when(r.ts) + ' · ' + txt(r.task) + ' · ' + txt(r.status) + (r.reason ? ' (' + r.reason + ')' : '') +
      ' · chat ' + txt(r.chat_calls) + ', haiku ' + txt(r.haiku_calls) +
      (r.dry_run === true ? ' · dry run' : '') + (r.pr_url ? ' · has PR' : '');
  }
  // The shared stations and the curfew, each with its meaning and its state in words (spec 05). Unknown says so.
  function river(used, total) {
    return used === null || total === null || total <= 0 ? 'River (GPU memory): level unknown, fogged'
      : 'River (GPU memory): ' + Math.round(used / total * 100) + '% full, ' + used + ' of ' + total + ' MB used';
  }
  function mill(inUse, cap) {
    return 'Mill (local model slots): ' + (inUse === null || cap === null ? 'unknown, fogged' : inUse + ' of ' + cap + ' millstones in use' + (inUse > 0 ? ', the wheel turns' : ', idle'));
  }
  function granary(used, cap, left) {
    return 'Granary (Haiku daily cap): ' + (used === null || cap === null ? 'unknown, fogged' : used + ' of ' + cap + ' calls used, ' + left + ' left');
  }
  function curfew(why) {
    return 'Curfew bell: the realm is halted (' + why.join(', ') + '); villagers rest and nothing runs';
  }
  function hamlet(repo, open) {
    return 'Hamlet house: ' + repo + ' (' + (open ? 'open: click to close' : 'click to open its village') + ')';
  }
  // The age of the data a tip describes: "data 12 s old" from the snapshot time, or "sample data" in the demo.
  function ageNote(world, nowSec, demo) {
    var ts = world && world.ts;
    if (demo) return ' · sample data (demo)';
    if (typeof ts !== 'number' || !isFinite(ts) || typeof nowSec !== 'number') return ' · data age unknown';
    var s = Math.max(0, Math.round(nowSec - ts));
    return ' · data ' + (s >= 120 ? Math.round(s / 60) + ' min' : s + ' s') + ' old';
  }

  function parcel(p) { return 'Parcel: pull request ' + clean(p.url, 120) + ' · open, inferred (the audit records no merge or close) · click to open it in a new tab'; }

  return { parcel: parcel, river: river, mill: mill, granary: granary, curfew: curfew, hamlet: hamlet, ageNote: ageNote, village: village, planStep: planStep, step: step, board: board, maintainer: maintainer, recent: recent };
})();
