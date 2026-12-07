# Spec 11 — History and Replay

**Status:** IN PROGRESS (built and tested 2026-12-06: the two endpoints, the replay function, the Past runs list, the scrubber and the banner; open: replay against a real swarm's run directories, which has not been tried, and a test that a replay sends no command)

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

- [x] `/api/runs` lists at most 50 runs for the repo, newest first, with `has_detail` (server test with a fixture spool: `tests/test_history.py`; maintainer events and runs of other repositories are not listed).
- [x] `/api/runs/<id>` returns the plan and step times, and the audit entry alone when the directory is gone (`tests/test_history.py`; output files are never read: the test plants a secret in one and checks it is absent).
- [x] A traversal, an overlong or a malformed id is refused with 400 and reads nothing outside the runs directory (test with `..`, `../x`, `a/b`, `/etc/passwd`, 101 characters, spaces, NUL, an encoded `%2e%2e` over HTTP; a symlink out of the runs directory is not followed).
- [x] The scrubber reproduces the step states at a time from the step times (`Replay.runningAt`, `tests/test_replay.py`: states at the moments around each finish, clamping before the start and after the end, a step with no finish time, junk input).
- [ ] Replay shows the "replay, not live" banner, never sends a command and leaves other villages live. Done in part: the banner and the other villages staying live are visible in `docs/screenshots/replay.png` and the visual baselines; while a replay is open every command is blocked with a reason (`globalBlock`); not tested: that block, and the whole flow against a real run directory.
