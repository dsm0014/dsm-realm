/* maint.js - is a maintainer pass running for a repo (spec 05)? The snapshot has no separate field: a maint-run command for that repo
 * whose state is "running" is the pass. Pure: a snapshot in, a boolean out; an unreadable snapshot says false (the crier stays quiet). */
export const Maint = (function () {
  'use strict';

  function passRunning(world, repo) {
    var c = world && world.commands, list = c && Array.isArray(c.recent) ? c.recent : [];
    return list.some(function (x) { return !!x && x.verb === 'maint-run' && x.state === 'running' && x.repo === repo; });
  }

  return { passRunning: passRunning };
})();
