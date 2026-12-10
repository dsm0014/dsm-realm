/* announce.js - what the polite live region says when the snapshot changes (spec 14): a run starting or finishing with its
 * status, the realm halting or resuming, the executor going offline or back, a command's result. diff() is pure; create()
 * rate-limits (at most one announcement a second) and drops identical consecutive ones.  */
export const Announce = (function () {
  'use strict';

  function short(name) { var i = String(name).lastIndexOf('/'); return i >= 0 ? String(name).slice(i + 1) : String(name); }
  function glob(w) { return (w && w.global) || {}; }
  function halted(w) { var g = glob(w); return g.paused === true || (Array.isArray(g.kill_switches) && g.kill_switches.length > 0); }
  function repoMap(w) {
    var m = {};
    (w && Array.isArray(w.repos) ? w.repos : []).forEach(function (r) { if (r && typeof r.repo === 'string') m[r.repo] = r; });
    return m;
  }

  // Messages for what changed between two snapshots (previous first). Unknown (undefined) is never announced as a change.
  function diff(prev, next) {
    var out = [];
    if (!prev || !next) return out;
    var a = repoMap(prev), b = repoMap(next);
    Object.keys(b).forEach(function (name) {
      var p = a[name], n = b[name];
      if (!p) return;
      if (p.running === null && n.running && typeof n.running === 'object') {
        out.push(short(name) + ': run started' + (n.running.task ? ' (' + n.running.task + ')' : ''));
      } else if (p.running && typeof p.running === 'object' && n.running === null) {
        var last = Array.isArray(n.recent) && n.recent.length ? n.recent[n.recent.length - 1] : null;
        out.push(short(name) + ': run finished, status ' + (last && last.status ? last.status : 'unknown'));
      }
    });
    var seen = {};
    ((glob(prev).handoffs) || []).forEach(function (h) { seen[JSON.stringify(h)] = true; });
    ((glob(next).handoffs) || []).forEach(function (h) { if (h && !seen[JSON.stringify(h)]) out.push('Hand-off from ' + short(h.from) + ' to ' + short(h.to)); });
    if (!halted(prev) && halted(next)) {
      var g = glob(next), why = (g.paused === true ? ['paused'] : []).concat(Array.isArray(g.kill_switches) ? g.kill_switches : []);
      out.push('Realm halted: ' + why.join(', '));
    } else if (halted(prev) && !halted(next)) {
      out.push('Realm resumed');
    }
    var pe = glob(prev).executor, ne = glob(next).executor;
    if (pe && ne && pe.alive === true && ne.alive === false) out.push('Executor went offline');
    if (pe && ne && pe.alive === false && ne.alive === true) out.push('Executor is back');
    var pc = {};
    ((prev.commands && prev.commands.recent) || []).forEach(function (c) { if (c && c.id) pc[c.id] = c.state; });
    ((next.commands && next.commands.recent) || []).forEach(function (c) {
      if (!c || !c.id || pc[c.id] === c.state) return;
      if (c.state === 'done' || c.state === 'refused' || c.state === 'failed') {
        out.push('Command ' + c.verb + ' ' + c.state + (c.message ? ': ' + c.message : ''));
      }
    });
    return out;
  }

  // say(text) speaks; now() is the clock in ms; timer(fn, ms) schedules. Returns { push(list) }.
  function create(say, now, timer) {
    var queue = [], lastAt = -Infinity, lastText = null, pending = false;
    function pump() {
      pending = false;
      if (!queue.length) return;
      var wait = lastAt + 1000 - now();
      if (wait > 0) { pending = true; timer(pump, wait); return; }
      lastText = queue.shift();
      lastAt = now();
      say(lastText);
      if (queue.length && !pending) { pending = true; timer(pump, 1000); }
    }
    return {
      push: function (list) {
        list.forEach(function (t) {
          var tail = queue.length ? queue[queue.length - 1] : lastText;
          if (t !== tail) queue.push(t);              // identical consecutive announcements are dropped
        });
        if (!pending) pump();
      }
    };
  }

  return { diff: diff, create: create };
})();
