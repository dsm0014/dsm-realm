/* maint.js - is a maintainer pass running for a repo (spec 05)? The snapshot has no separate field: a maint-run command for that repo
 * whose state is "running" is the pass. Pure: a snapshot in, a boolean out; an unreadable snapshot says false (the crier stays quiet). */
export const Maint = (function () {
  'use strict';

  function passRunning(world, repo) {
    var c = world && world.commands, list = c && Array.isArray(c.recent) ? c.recent : [];
    return list.some(function (x) { return !!x && x.verb === 'maint-run' && x.state === 'running' && x.repo === repo; });
  }

  // Is this village's pass running? true: the server reports the pass lock held (maintainer.pass_running, which sees scheduled passes too),
  // or a maint-run command is running (rep.pass_running, set by world.js). false: the lock is readable and free. null: unknown, so the
  // crier neither rings nor claims idle.
  function of(rep) {
    var mt = rep && rep.maintainer && typeof rep.maintainer === 'object' ? rep.maintainer : {};
    if (rep && rep.pass_running === true || mt.pass_running === true) return true;
    return mt.pass_running === false ? false : null;
  }

  return { passRunning: passRunning, of: of };
})();
