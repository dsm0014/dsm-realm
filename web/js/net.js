/* net.js - network access for the realm page: the snapshot, the command session, the event stream and the polling fallback.
 * No DOM and no shared state: it reports through the hooks given to create().  */
export const Net = (function () {
  'use strict';

  var POLL_MS = 3000;

  // hooks: setWorld(snapshot), setConn('live' | 'polling' | 'disconnected'), session(known, commandsEnabled)
  function create(h) {
    var pollTimer = null;

    function fetchWorld() {
      return fetch('/api/world', { cache: 'no-store' })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(h.setWorld)
        .catch(function () { /* the badge shows the state; the next poll retries */ });
    }

    function fetchSession() {
      return fetch('/api/session', { cache: 'no-store' })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(function (j) { h.session(true, !!j && j.commands_enabled === true); })
        .catch(function () { h.session(false, false); });
    }

    // One poll while the stream is down: the badge says "polling" once a poll gets an answer, and stays "disconnected" while polls fail.
    function pollOnce() {
      return fetch('/api/world', { cache: 'no-store' })
        .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
        .then(function (j) { if (pollTimer !== null) h.setConn('polling'); h.setWorld(j); })
        .catch(function () { if (pollTimer !== null) h.setConn('disconnected'); });
    }

    function startPolling() {
      if (pollTimer === null) pollTimer = setInterval(pollOnce, POLL_MS);
    }
    function stopPolling() {
      if (pollTimer !== null) { clearInterval(pollTimer); pollTimer = null; }
    }

    function connectEvents() {
      if (!window.EventSource) { h.setConn('polling'); startPolling(); pollOnce(); return; }
      var es = new EventSource('/api/events');
      es.addEventListener('world', function (e) {
        try { h.setWorld(JSON.parse(e.data)); } catch (err) { /* ignore a malformed frame */ }
      });
      es.onopen = function () { stopPolling(); h.setConn('live'); };
      es.onerror = function () { h.setConn('disconnected'); startPolling(); };   // the browser retries the stream; onopen then stops the polling
    }

    return { fetchWorld: fetchWorld, fetchSession: fetchSession, connectEvents: connectEvents };
  }

  // POST one command. Resolves to { status, body } for any HTTP answer; rejects only when the request itself fails.
  function postCommand(body, token) {
    return fetch('/api/command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Realm-Token': token || '' },
      body: JSON.stringify(body)
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (j) { return { status: res.status, body: j || {} }; });
    });
  }

  // Past runs (spec 11): read-only. runs(repo) -> { runs: [...] }, detail(id) -> the plan with step finish times. Both reject on a failure.
  function getJson(path) {
    return fetch(path, { cache: 'no-store' }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error((j && j.error) || 'HTTP ' + r.status); return j; });
    });
  }
  var history = {
    runs: function (repo) { return getJson('/api/runs?repo=' + encodeURIComponent(repo)); },
    detail: function (id) { return getJson('/api/runs/' + encodeURIComponent(id)); }
  };

  return { create: create, postCommand: postCommand, history: history };
})();
