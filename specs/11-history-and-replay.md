# Spec 11 — History and Replay

**Status:** TODO

## Purpose

Let the owner look back: pick a past run and watch its village as it was, step by step, from what the swarm left on disk. History is read-only and never changes the live view.

## Behavior

**Server (read-only)**
- `GET /api/runs?repo=<owner/name>` lists the repository's recent runs from the audit, newest first, at most 50: `run_id`, `task`, `status`, `reason`, `ts`, `seconds`, `chat_calls`, `haiku_calls`, `pr_url`, and `has_detail` (true when the run directory still exists).
- `GET /api/runs/<run_id>` returns the run's plan (`steps` with `id`, `title`, `tag`, `deps`, `worker`) and, for each step, the time it finished (the modification time of `steps/<id>.out`, or `null` when missing), plus the run's start and end. A run whose directory was pruned returns the audit entry only, with `has_detail: false`.
- Run ids must match `^[A-Za-z0-9._-]{1,100}$` and resolve under `$SWARM_STATE/runs`; anything else is 400. Nothing outside the run directory is ever read, and output files are never returned, only their times.

**Picture**
- The details panel lists past runs. Selecting one opens a scrubber: a slider from start to end with a tick per finished step. Dragging it redraws that village from the replayed state (steps `passed` before the time, the next ready steps `running`, the rest `queued`), under a banner "replay, not live".
- The live view of other villages keeps updating. Closing the replay restores the live state. Replay never sends a command.
- A run with no detail shows its audit entry and "no detail kept".

## Acceptance Criteria

- [ ] `/api/runs` lists at most 50 runs for the repo, newest first, with `has_detail` (server test with a fixture spool).
- [ ] `/api/runs/<id>` returns the plan and step times, and the audit entry alone when the directory is gone.
- [ ] A traversal, an overlong or a malformed id is refused with 400 and reads nothing outside the runs directory (test with `../` and absolute paths).
- [ ] The scrubber reproduces the step states at a time from the step times (pure function, unit tested under Node).
- [ ] Replay shows the "replay, not live" banner, never sends a command and leaves other villages live.
