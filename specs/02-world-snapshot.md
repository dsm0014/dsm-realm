# Spec 02 — World Snapshot (read side)

**Status:** DONE

## Purpose

Define the one JSON document the picture is drawn from, where each field comes from, and how missing data is reported. The authoritative field list is `docs/contract.md`; this spec fixes the rules behind it.

## Behavior

**Sources (all read-only)**
- The swarm audit (`$SWARM_STATE/audit.jsonl`), run directories (`runs/<id>/plan.json`, `steps/<id>.out`), the kill-switch files (`$SWARM_STATE/disabled`, `$HAIKU_STATE/disabled`, `$DATA/ESTOP`), the Haiku call counter (`$HAIKU_STATE/calls-YYYY-MM-DD`, cap `REALM_HAIKU_DAILY_CAP`), the executor's `catalog.json` and `heartbeat.json`, and optionally Prometheus (`REALM_PROM_URL`) for GPU memory and the maintainer CronJob state.
- Torn or invalid audit lines are skipped, never fatal.

**Snapshot** (`GET /api/world`, and SSE event `world`)
- `global`: `paused`, `kill_switches`, `haiku` (`used_today`, `daily_cap`), `local_slots`, `haiku_slots`, `gpu`, `executor` (`alive`, `ts`), `source_errors`.
- `repos[]`, one per repository in the catalog, plus the pseudo-repo `unassigned` for runs that cannot be attributed: `repo`, `allowed`, `maintainer`, `running`, `recent`, `tasks`. The `unassigned` entry is not a repository: it carries `"kind": "unassigned"` and `"allowed": null` (no allowlist applies), and no other entry has `kind`.
- `commands.recent`: the latest commands and their results, oldest first.
- `repos[].recent` is ordered oldest first, newest last.

**Inference rules**
- A run is **running** only when its directory has `plan.json`, no audit entry carries its run id, and the directory was touched within `REALM_RUN_FRESH_SECONDS` (default 3600).
- A step is `passed` when `steps/<id>.out` exists; `running` when all its dependencies passed, up to the slot caps (2 local, `SWARM_HAIKU_PARALLEL` for Haiku); otherwise `queued`. The swarm does not publish live step state, so this is an inference and the UI says so in its tooltips.
- `worker` is `haiku` when the step's `tag` is `hard`, else `chat`.
- `running: null` means idle; an absent `running` key means unknown.
- The executor is dead when its heartbeat is older than 30 seconds.

**Transport**
- `GET /api/events` sends the snapshot as an SSE `world` event on connect and whenever it changes, with a keep-alive comment every 15 seconds. The UI falls back to polling `GET /api/world` when SSE fails.
- `GET /api/health` reports that the server is up and never depends on any source.
- The snapshot is serialisable JSON with no NaN or infinity.

## Acceptance Criteria

- [x] Nothing published yields unknown fields, not zeros (`test_unknown_when_nothing_published`).
- [x] The catalog builds one village per repo (`test_catalog_builds_villages_per_repo`).
- [x] Recent runs map to repos and are ordered newest last (`test_recent_maps_task_to_repo_and_orders_newest_last`).
- [x] Running runs, step inference and the slot caps (`test_running_run_and_slot_caps`, `test_cap_never_exceeded_with_many_ready_steps`).
- [x] Finished, stale and plan-less runs are not shown as running (`test_finished_stale_and_planless_runs_are_not_running`).
- [x] Unattributable runs go to `unassigned` (`test_unattributable_run_goes_to_unassigned`), marked `kind: "unassigned"` with `allowed: null` (`test_unassigned_is_marked_as_not_a_repository`).
- [x] Kill switches and the pause flag are reported (`test_kill_switches`).
- [x] The Haiku gauge reads the counter and a missing file is zero used (`test_haiku_gauge_and_missing_file_is_zero`).
- [x] An unreachable Prometheus is unknown plus an entry in `source_errors`, not an error (`test_prometheus_down_is_unknown_not_error`).
- [x] Torn and invalid audit lines are skipped (`test_torn_and_bad_audit_lines_are_skipped`).
- [x] The snapshot serialises to JSON (`test_snapshot_is_json_serialisable`).
- [x] The first SSE event is the world (`test_sse_first_event_is_world`).

**Tracked elsewhere:** the contract-versus-snapshot test is in spec 18, the 50-repository build time in spec 20, and the snapshot `version` field in spec 17.
