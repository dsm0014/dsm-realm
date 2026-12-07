# Spec 03 — Command Path (write side)

**Status:** DONE

## Purpose

Let the owner start, plan and stop swarm work from the picture, with every safeguard enforced by something other than the browser. The browser can only drop a command file in a spool; a separate executor decides whether to act. Depends on dsm-shai specs 13 (swarm verbs), 14 and 16 (repo work and maintainer).

## Behavior

**Server side** (`POST /api/command`)
- Header `X-Realm-Token` must match `REALM_TOKEN` (constant-time comparison). With no token configured, every command is refused with 403 and nothing is written.
- The `Origin` header must match the `Host` header (same-origin only).
- Body at most 2048 bytes, a JSON object with `verb`, and `repo`, `task`, `confirm` as the verb needs. Shape errors are 400. At most 20 commands a minute (429).
- The server writes one file, `commands/<id>.json`, and answers 202 with `{id, state}`. It never executes anything.

**Verbs** (the only vocabulary)

| verb | needs | spends Haiku | executor action |
|---|---|---|---|
| `plan` | repo, task | no | `swarm.py <task.yaml> --dry-run` |
| `run` | repo, task, `confirm: true` | yes | `swarm.py <task.yaml>` in the background |
| `stop` | none | no | SIGTERM the swarm processes the executor tracks |
| `maint-run` | repo, `confirm: true` | yes | `maintain.py --manual --repo <repo>` |
| `maint-suspend`, `maint-resume` | none | no | always refused with a message naming `make maint-suspend` and `make maint-resume` (spec 12) |
| `pause`, `resume` | none | no | `hermes pause`, `hermes resume` |

**Executor** (`realm/executor.py`, container `realm-exec` in the Hermes pod; polls the spool about once a second)
- Validates in this order and stops at the first failure: verb in the table; id pattern; age at most `REALM_COMMAND_TTL` (default 120 s); `task` is a catalog task whose `repo` equals the command's repo; the repo is in `SWARM_ALLOWED_REPOS` (and `MAINT_ALLOWED_REPOS` for `maint-run`); names match `^[A-Za-z0-9._/-]{1,100}$`; spending verbs carry `confirm: true`; the command id has no result yet.
- An empty or missing allowlist refuses everything.
- Every child process is started with an argument list and a known script path, never a shell string.
- **One swarm at a time** across all repos: `run` is refused `busy` while a realm-started swarm is alive, a fresh run directory has no audit entry, or a `swarm.py` process is visible. `plan` is a dry run and does not count.
- Writes `results/<id>.json` (`state`, `message`, `ts`), plus `catalog.json` and `heartbeat.json` on every tick, and prunes old results. A malformed command file never raises.

**Picture side**
- Commands are enabled only after the owner enters the token (kept in memory, never stored). Spending verbs ask for confirmation first. Buttons are disabled when the world state needed to act is unknown (spec 04).

## Acceptance Criteria

- [x] The server's verb table matches the executor's (`test_verbs_match_executor`).
- [x] No token configured, or a wrong token: 403 and no file (`test_disabled_without_token`, `test_bad_token`).
- [x] A command writes one spool file and nothing else (`test_writes_spool_file_only`).
- [x] Shape errors are 400 (`test_shape_errors`); the rate limit is enforced (`test_rate_limit`); POST needs the token and a same origin (`test_post_requires_token_and_same_origin`).
- [x] A good `plan` and `run` are accepted (`test_good_plan_and_run`) and `plan` is a dry run (`test_plan_is_dry_run`).
- [x] The refusal table: unknown verb, unlisted repo, task of another repo, bad names, stale, missing confirm (`test_refusals`); an empty allowlist fails closed (`test_empty_allowlist_fails_closed`); a refused command starts nothing (`test_refused_command_starts_nothing`).
- [x] Global verbs need no repo (`test_global_verbs_need_no_repo`); `maint-run` arguments (`test_maint_run_args`).
- [x] Children use an argument list and a known path (`test_run_uses_argv_list_and_known_path`).
- [x] A second `run` is `busy`, including when a run directory has no audit entry; `plan` is allowed while busy (`test_second_run_is_busy`, `test_busy_when_run_dir_has_no_audit_entry`, `test_plan_allowed_while_busy`).
- [x] `stop`, `pause` and `resume` act as specified (`test_stop_signals_tracked_children`, `test_pause_resume_call_hermes`).
- [x] Garbage in the spool does not raise (`test_garbage_does_not_raise`); a tick processes each command once and publishes the catalog and heartbeat (`test_tick_processes_spool_once_and_publishes`, `test_tick_refuses_id_mismatch`, `test_reap_updates_result`, `test_catalog_has_modes_and_tasks`).

**Tracked elsewhere:** the live checks in the cluster (`plan` through the browser, `run` without confirm refused, a second `run` busy, `pause`) are dsm-shai spec 17's; whether two concurrent swarms share the 2-slot local cap is a task in dsm-shai's task list, and the one-at-a-time rule stays until it is answered. `maint-suspend` and `maint-resume` are spec 12.
