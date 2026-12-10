# Spec 16 — Observability of the Realm Itself

**Status:** DONE (built and tested 2026-12-06: the header badge, the fog note, the snapshot age, `/api/metrics`, JSON log records and `?deep=1`; re-checked 2026-12-09: the panel and List view wording is done; verified live 2026-12-10: Prometheus in the cluster scrapes the realm through the ServiceMonitor `realm` that Flux owns from dsm-shai `deploy/realm`, with `up{job="realm"} == 1` and the `realm_*` series present, so the scrape and the mesh rule are in place)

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
- [x] `source_errors` and the elements they fog are listed in words in the panel and the List view (`#health-note` sits under the header, above both the map and the List view, filled from `Health.notes`, tested; the snapshot age shows beside "as of" when over 30 s).
- [x] `GET /api/metrics` serves the listed series with no repository names and no token (`test_metrics_text_has_the_series_and_no_repository_names_or_token`, `test_metrics_and_deep_health_routes`; unknown verbs are counted under `verb="other"`, never as a label).
- [x] Command and error log lines carry the listed fields and never the token or body (JSON records on standard output: `ts`, `event`, `verb`, `repo`, `task`, `status`, `outcome`, `duration_ms`; `test_command_log_record_...` and `test_rejected_posts_are_logged_as_error_records_without_the_body`; static-file access logs are off).
- [x] `?deep=1` reports the spool, state directories and catalog freshness without changing the plain route (`test_deep_health_reports_each_check_and_catalog_freshness`, `test_metrics_and_deep_health_routes`; the spool check writes and removes a probe file, since the server mounts the spool read-write).
- [x] Prometheus scrapes the realm in the cluster (2026-12-10, through a port-forward to `kube-prometheus-stack-prometheus`): `up{job="realm"}` is 1, and `realm_up` (1), `realm_executor_alive` (1), `realm_world_build_seconds`, `realm_sse_clients`, `realm_source_errors` and `realm_commands_total` all exist. The ServiceMonitor `realm` and the AuthorizationPolicy `realm-metrics-from-prometheus` are rendered by dsm-shai `deploy/realm` and applied by Flux (the ServiceMonitor carries the `kustomize.toolkit.fluxcd.io/name: realm` label).
