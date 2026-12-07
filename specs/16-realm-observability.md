# Spec 16 — Observability of the Realm Itself

**Status:** IN PROGRESS (the header badge, the disabled buttons, the fog note and the snapshot age are built 2026-12-06 in `web/health.js`; open: the panel and List view wording, `/api/metrics`, JSON logs, `?deep=1`)

## Purpose

The realm shows the swarm's health; it must also show its own, and say plainly why a thing is fogged. A console that quietly shows stale or missing data is worse than none.

## Behavior

**What exists**
- `GET /api/health` answers `{"ok": true}` and depends on nothing else.
- The executor publishes `heartbeat.json` every tick; the snapshot reports `global.executor` (`alive`, `ts`), alive when the heartbeat is under 30 seconds old.
- The snapshot reports `global.source_errors`, one short string per unreadable source (for example `prometheus: unreachable`).

**To add**
- **Show it.** The header shows a text badge "executor offline" when the heartbeat is stale and disables the command buttons with that reason (spec 14). The details panel and the List view show `source_errors` in words and say which elements are fogged because of each ("river fogged: prometheus unreachable"). The panel states how old the snapshot is when it is more than 30 seconds old.
- **Metrics.** `GET /api/metrics` serves Prometheus text with no labels from user input: `realm_up`, `realm_world_build_seconds`, `realm_sse_clients`, `realm_commands_total{verb,outcome}`, `realm_executor_alive`, `realm_source_errors`. It needs no token and exposes no repository names. Scraping it is dsm-shai's change (a ServiceMonitor and a mesh rule, spec 17).
- **Logs.** One JSON line per command and per error to standard output: time, event, verb, repo, task, outcome, duration. No token, no request body, no file contents. Access logs for static files are off.
- **Self-check.** `GET /api/health?deep=1` also reports whether the spool is writable, the state directories are readable and the catalog is fresh (under 60 seconds), each as `ok` or an error string, without changing the status code of the plain health route (probes use the plain route).

## Acceptance Criteria

- [x] `GET /api/health` answers 200 `{"ok": true}` (`test_world_and_session` and the route in `realm/server.py`).
- [x] The snapshot carries the executor heartbeat state and `source_errors` (`test_prometheus_down_is_unknown_not_error`).
- [x] The header badge "executor offline" and the disabled buttons appear when the heartbeat is stale (the decision is `Health.executorOffline`, tested in `tests/test_health.py`; the badge render was checked by screenshot of the `executor-offline` scenario, not by a DOM test; the buttons' reason text comes from `globalBlock`, also not unit-tested).
- [ ] `source_errors` and the elements they fog are listed in words in the panel and the List view (done: a note under the header, `Health.notes`, tested, and the snapshot age when over 30 s; open: the panel and the List view, which does not exist yet).
- [ ] `GET /api/metrics` serves the listed series with no repository names and no token (server test).
- [ ] Command and error log lines carry the listed fields and never the token or body (server test).
- [ ] `?deep=1` reports the spool, state directories and catalog freshness without changing the plain route.
