/* tooltips.js - tooltip text for the map, in words (spec 04). Pure: strings in, strings out. Loaded after format.js. */
var Tips = (function () {
  'use strict';

  var txt = Fmt.txt, when = Fmt.when, stateOf = Fmt.stateOf;

  function village(rep) {
    var run = rep.running;
    var access = rep.allowed === false ? 'refused (not in the allowlist)' : rep.allowed === true ? 'allowed' : 'allowed: unknown';
    var work = run === undefined ? 'run state unknown' : run === null ? 'idle' : 'running ' + txt(run.task);
    return rep.repo + ' · ' + access + ' · ' + work;
  }
  function step(s) {
    return txt(s.id) + ' · ' + txt(s.title) + ' · tag ' + txt(s.tag) + ' · worker ' + txt(s.worker) + ' · state ' + txt(stateOf(s));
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


  return { village: village, step: step, board: board, maintainer: maintainer, recent: recent };
})();
