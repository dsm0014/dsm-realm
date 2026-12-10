# dsm-realm contract

The realm is a **read-mostly** view of a dsm-shai swarm. Every figure on screen comes from a file or metric; a missing
source is `null` / `"unknown"` and the UI draws it as unknown (a covered well, a fogged field), never as a guess.

## Inputs (read-only mounts in the pod)

| Source | Path (env) | Used for |
|---|---|---|
| swarm audit | `$SWARM_STATE/audit.jsonl` (default `/opt/data/swarm`) | recent outcomes per task; `chat_calls`/`haiku_calls` name the worker of a `repo-work` run's steps when only one was called |
| maintainer audit | `$MAINT_STATE/audit.jsonl` (default `/opt/data/maintainer`) | maintainer `run`/`merge`/`close`/`merge-demotion` events, each with `repo`; merged with the swarm audit by `ts` |
| run dirs | `$SWARM_STATE/runs/<run-id>/plan.json`, `steps/<id>.out` | the quest board: step graph, verified steps |
| kill switches | `$SWARM_STATE/disabled`, `$HAIKU_STATE/disabled`, `$DATA/ESTOP` | portcullis / curfew bell |
| Haiku cap | `$HAIKU_STATE/calls-YYYY-MM-DD`, `$REALM_HAIKU_DAILY_CAP` (default 200) | granary gauge |
| catalog | `$REALM_SPOOL/catalog.json` (written by the executor) | tasks per repo, allowlists, maintainer modes |
| Prometheus (optional) | `$REALM_PROM_URL` | GPU VRAM (mill water level), maintainer CronJob suspend |

A run is **running** only if its dir has `plan.json`, no audit entry carries its `run_id`, and the dir was touched within
`$REALM_RUN_FRESH_SECONDS` (default 3600). Otherwise it is not shown as running.

A `repo-work-<owner>-<repo>` task (the swarm's main workload) writes no `plan.json` while it works, so its repository is **running** when the swarm holds `locks/<task>.lock` (an exclusive `flock`): the realm reads the kernel's `/proc/locks` and matches the lock files' inodes, which takes no lock (a lock taken by the realm could make the swarm's own non-blocking attempt fail). Its `running` object has `run_id` (the newest run directory without an audit entry, or `null` while the swarm is still planning), `started_ts` (when the swarm took the lock) and `steps` that are only the output files so far, each `passed`, with `tag` and `worker` `null` and no `deps`: the plan is not known, so nothing more is claimed. An unreadable `/proc/locks` means not provably running.
A task's repo comes from the catalog (`repo:` in `task.yaml`); a task named `repo-work-<owner>-<repo>` belongs to that repository when it is one of the allowed (`swarm_repos`) ones; audit lines without a repo and an unknown task map to the
pseudo-repo `unassigned`.

The `unassigned` entry is **not a repository**: it only lists runs that belong to none. The server marks it `"kind": "unassigned"` (no other entry has `kind`) and sets `"allowed": null`, since no allowlist applies to it. The page never draws it as a village (no gate, no guards, no closed or refused look), shows it in the List view and the roster as "Runs with no repository" with no allow state, and offers no command or task for it. Clients must test `kind`, not the name.

## World snapshot (`GET /api/world`, and SSE event `world`, same JSON)

```json
{
  "version": 1,
  "ts": 1790000000,
  "global": {
    "paused": false,
    "kill_switches": ["haiku-disabled"],
    "haiku": {"used_today": 9, "daily_cap": 200},
    "local_slots": {"in_use": 1, "cap": 2},
    "haiku_slots": {"in_use": 0, "cap": 2},
    "gpu": {"vram_used_mb": null, "vram_total_mb": null},
    "executor": {"alive": true, "ts": 1790000000},
    "source_errors": ["prometheus: unreachable"],
    "handoffs": [{"from": "owner/a", "to": "owner/b", "ts": 1790000000}]
  },
  "repos": [{
    "repo": "dsm0014/dsm-shai",
    "allowed": true,
    "kind": "unassigned",
    "maintainer": {"mode": "merge-and-run", "suspended": null, "last_ts": 1790000000, "last_status": "ok", "pass_running": false},
    "running": {"task": "swarm-example", "run_id": "...", "started_ts": 1790000000, "dry_run": false,
                "steps": [{"id": "s0", "title": "summarise a.md", "tag": "normal", "worker": "chat",
                           "state": "queued|running|passed", "deps": []}]},
    "recent": [{"ts": 1, "task": "swarm-example", "run_id": "...", "status": "ok|failed|capped|skipped",
                "reason": "", "chat_calls": 7, "haiku_calls": 2, "seconds": 120, "dry_run": false, "pr_url": null}],
    "last": {"task": "swarm-example", "run_id": "...", "ts": 1790000000, "status": "ok", "pr_url": null, "did_work": true,
             "steps": [{"id": "s0", "title": "summarise a.md", "tag": "normal", "worker": "chat", "state": "passed|queued", "deps": []}]},
    "pr": {"state": "open|merged|closed|null", "url": "https://github.com/owner/repo/pull/7", "number": 7, "ts": 1790000000},
    "tasks": [{"name": "swarm-example", "kind": "swarm"}]
  }],
  "commands": {"recent": [{"id": "...", "ts": 1790000000, "verb": "run", "repo": "...", "task": "...", "state": "queued|running|done|refused|failed", "message": "",
                "plan": {"task": "swarm-example", "steps": [{"id": "f1", "title": "edit docs/a.md", "tag": "normal", "deps": []}]}}]}
}
```
Step `state` is **inferred** (the swarm does not publish live step state): `passed` if `steps/<id>.out` exists; `running` if all
dependencies passed, up to the slot caps per worker (2 local, `SWARM_HAIKU_PARALLEL` Haiku); otherwise `queued`.
`worker` = `haiku` when `tag == "hard"`, else `chat`. The run's task comes from the run-id convention `<task>-[plan-]<timestamp>`
(set by the executor), else `null` and the run shows under `unassigned`.
`last` is set only while nothing runs (`running` is null): the repo's newest task run, which the village keeps showing. `did_work` is false for a dry run or a run with no finished step and no PR; the village then rests at the tavern.

`repos[].pr` is the newest pull request a run of that repository opened (`null` when none is known), read from the audit alone: a run entry with an `https` pull request URL is `open` until the audit holds a later `merge` or `close` record with that number (`merged`, `closed`); a URL that is not a well-formed pull request link gives `state: null`, `url: null` (unknown, never `open`). The audit does not see a PR closed by hand, so `open` means "no merge or close recorded". `global.handoffs` lists the audit records `{"event": "handoff", "from": repo, "to": repo, "ts": seconds}` between two known repositories (at most 20, oldest first); the swarm has to write them, and without any the list is empty and no lane mark is drawn. The page shows a lane mark only for one younger than 2 minutes (spec 23).

`version` is the snapshot contract version (`SNAPSHOT_VERSION` in `realm/state.py`). A change that removes or renames a field raises it. The page draws a snapshot with no `version` (an older server) or with the version it knows, and refuses any other number with a visible "version mismatch" message instead of drawing something it may misread.

`commands.recent[].plan` is present only on a finished `plan` command (a dry run): the plan the swarm wrote, cut to at most 12 steps with an id, a title of at most 80 plain characters, a tag and the ids it depends on. The executor cuts it, and the server cuts it again; instructions and file contents are never passed on.

`repos[].recent` and `commands.recent` are ordered **oldest first, newest last**. `running: null` means idle; an absent `running` key means unknown (fog).
`global.executor` = `{"alive": bool, "ts": heartbeat}`; the executor publishes a heartbeat every tick and the server marks it dead after 30 s.

## HTTP API (`realm/server.py`, stdlib)

- `GET /` static UI from `web/`
- `GET /api/world` snapshot; `GET /api/events` SSE (`event: world`, sends on change, keep-alive comment every 15 s; at most `$REALM_SSE_MAX` streams, default 20, then 503 and the page polls)
- `GET /api/health` (always `{"ok": true}`); `GET /api/health?deep=1` adds `checks` (`spool`, `state`, `haiku_state`, `catalog`: `ok` or a reason) and still answers 200
- `GET /api/runs?repo=<owner/name>` (read-only, no token): the repository's recent runs from the audit, newest first, at most 50, each with `run_id`, `task`, `status`, `reason`, `ts`, `seconds`, `chat_calls`, `haiku_calls`, `dry_run`, `pr_url` and `has_detail` (the run directory still exists); 400 for a malformed repo.
- `GET /api/runs/<run_id>` (read-only, no token): the run's plan (`steps` with `id`, `title`, `tag`, `worker`, `deps`, `finished_ts` = the modification time of `steps/<id>.out` or `null`), `start`, `end` and the audit entry; with `has_detail: false` and the audit entry alone when the directory was pruned. A run with no `plan.json` (a `repo-work` run, which keeps only `steps/<id>.out`) has detail when at least one `.out` exists: `plan_known: false`, steps from the output files (oldest first, `title` = `id`, `tag`, `worker` null, no `deps`), `start` = the audit time minus its `seconds`. A run id must match `^[A-Za-z0-9._-]{1,100}$` (else 400) and resolve inside the runs directory (a link that leaves it is not followed, 404); step output is never returned, only its time.
- `GET /api/metrics` Prometheus text, no token, no repository names: `realm_up`, `realm_world_build_seconds`, `realm_sse_clients`, `realm_executor_alive`, `realm_source_errors`, `realm_commands_total{verb,outcome}`
- `POST /api/command` body `{"verb","repo","task"?,"confirm"?}` header `X-Realm-Token: <token>`; returns `{"id","state"}` (202)
  or `{"error"}` (400/403/409/429; 429 also while commands are locked for a minute after 5 wrong tokens). Every call logs one JSON record on standard output (`ts`, `event`, `verb`, `repo`, `task`, `status`, `outcome`, `duration_ms`; never the token or body); rejected bodies log an `error` record. Writes one JSON file into the spool; the **server never executes anything**.
- Token: `$REALM_TOKEN` (required for commands; if unset commands are refused 403). `GET /api/session` returns
  `{"commands_enabled": bool}`; the UI asks for the token once and keeps it in memory only.

## Commands (verbs; the only vocabulary the executor accepts)

| verb | needs | spends Haiku | executor action (same scripts as `make swarm-*`) |
|---|---|---|---|
| `plan` | repo, task | no | `swarm.py <task.yaml> --dry-run` |
| `run` | repo, task, `confirm:true` | yes | `swarm.py <task.yaml>` in the background, one at a time (see below) |
| `stop` | none | no | SIGTERM `swarm.py` |
| `maint-run` | repo, `confirm:true` | yes | `maintain.py --manual --repo <repo>` |
| `maint-suspend` / `maint-resume` | none | no | **always refused** (spec 12, option C): "the realm does not change the maintainer; run make maint-suspend or make maint-resume in dsm-shai". The realm holds no Kubernetes rights. |
| `pause` / `resume` | none | no | `hermes pause` / `hermes resume` |

Executor rules (fail closed): verb in the table; `task` must be a catalog task whose `repo` equals the command's repo;
the repo must be in `SWARM_ALLOWED_REPOS` (and `MAINT_ALLOWED_REPOS` for `maint-run`); names match `^[A-Za-z0-9._/-]{1,100}$`;
commands older than `$REALM_COMMAND_TTL` (default 120 s) are refused as stale; spending verbs need `confirm:true`;
**only one swarm run at a time across all repos** (the local 2-slot cap is enforced per scheduler process, so the realm does
not start a second concurrent swarm; refused with `busy`); a command id is processed once.

## Spool (`$REALM_SPOOL`, default `/opt/data/realm`)

`commands/<id>.json` (written by the server), `results/<id>.json` (written by the executor: `state`, `message`, `ts`),
`catalog.json` (written by the executor every tick). The server mounts only this directory read-write; everything else is read-only.
