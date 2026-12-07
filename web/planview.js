/* planview.js - the dry-run plan on the quest board (spec 10). Pure. A finished `plan` command carries the plan the swarm wrote
 * (commands.recent[].plan); the owner may show it ghosted on that repository's board. It is only a picture of intent: it never
 * has a state, it disappears when a run starts for that repository, when it is dismissed and after ten minutes. Loaded before app.js. */
var PlanView = (function () {
  'use strict';

  var TTL = 600000;                                  // ten minutes, in milliseconds

  // The newest finished plan command for a repository that carries a plan with at least one step, or null.
  function latest(world, repo) {
    var rows = world && world.commands && Array.isArray(world.commands.recent) ? world.commands.recent : [];
    for (var i = rows.length - 1; i >= 0; i--) {
      var c = rows[i];
      if (c && c.verb === 'plan' && c.state === 'done' && c.repo === repo && c.plan && Array.isArray(c.plan.steps) && c.plan.steps.length) return c;
    }
    return null;
  }

  // Board steps for a plan: no state at all, so nothing can look passed or running.
  function steps(plan) {
    return ((plan && plan.steps) || []).map(function (s) {
      return { id: s.id, title: s.title, tag: s.tag, worker: s.tag === 'hard' ? 'haiku' : 'chat', deps: s.deps || [], state: null };
    });
  }

  // Is a shown plan { repo, plan, at } still to be drawn, given the repository as the snapshot has it and the time in ms? A run in progress
  // (running is an object) ends it; so does age. A repository that is gone ends it too.
  function active(shown, repo, now) {
    if (!shown || !repo || shown.repo !== repo.repo) return false;
    if (now - shown.at >= TTL) return false;
    return !(repo.running && typeof repo.running === 'object');
  }

  return { latest: latest, steps: steps, active: active, TTL: TTL };
})();
// global for the other modules and tests
globalThis.PlanView = PlanView;
