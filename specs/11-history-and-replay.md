# Spec 11 — History and Replay

**Status:** DONE (built and tested 2026-12-06 and 2026-12-07: the two endpoints, the replay function, the Past runs list, the scrubber and the banner; tried on 2026-12-07 against the real audit log and run directories of the Hermes pod, which changed two things (below); seen in a browser against the real server in the cluster on 2026-12-10)

## Purpose

Let the owner look back: pick a past run and watch its village as it was, step by step, from what the swarm left on disk. History is read-only and never changes the live view.

## Behavior

**Server (read-only)**
- `GET /api/runs?repo=<owner/name>` lists the repository's recent runs from the audit, newest first, at most 50: `run_id`, `task`, `status`, `reason`, `ts`, `seconds`, `chat_calls`, `haiku_calls`, `pr_url`, and `has_detail` (true when the run directory still exists).
- `GET /api/runs/<run_id>` returns the run's plan (`steps` with `id`, `title`, `tag`, `deps`, `worker`) and, for each step, the time it finished (the modification time of `steps/<id>.out`, or `null` when missing), plus the run's start and end. A run whose directory was pruned returns the audit entry only, with `has_detail: false`.
- Run ids must match `^[A-Za-z0-9._-]{1,100}$` and resolve under `$SWARM_STATE/runs`; anything else is 400. Nothing outside the run directory is ever read, and output files are never returned, only their times.

**What a real run looks like** (found 2026-12-07 by reading the swarm's actual audit log and run directories in the pod, 488 of 497 recent entries): the swarm's main workload, `repo_work`, writes an audit entry with `task: repo-work-<owner>-<repo>` and **no** `repo` field, and its run directory (named by timestamp) holds `steps/<id>.out` files and **no** `plan.json`. Therefore: (1) a `repo-work-<owner>-<repo>` task belongs to that repository, found through the allowed repositories (owner and repo names can both contain hyphens, so the name alone cannot be split; before this, all of them showed under `unassigned`); (2) when there is no `plan.json`, a run has detail if it has at least one `.out` file, its steps are those files (oldest first, id from the file name, finish time from the modification time), its start is the audit time minus its `seconds`, and `plan_known` is `false`: tags, workers and dependencies are unknown and the page says so, and a step's worker is not claimed.

**Picture**
- The details panel lists past runs. Selecting one opens a scrubber: a slider from start to end with a tick per finished step. Dragging it redraws that village from the replayed state (steps `passed` before the time, the next ready steps `running`, the rest `queued`), under a banner "replay, not live".
- The live view of other villages keeps updating. Closing the replay restores the live state. Replay never sends a command.
- A run with no detail shows its audit entry and "no detail kept".

## Acceptance Criteria

- [x] `/api/runs` lists at most 50 runs for the repo, newest first, with `has_detail` (server test with a fixture spool: `tests/test_history.py`; maintainer events and runs of other repositories are not listed).
- [x] `/api/runs/<id>` returns the plan and step times, and the audit entry alone when the directory is gone (`tests/test_history.py`; output files are never read: the test plants a secret in one and checks it is absent).
- [x] A traversal, an overlong or a malformed id is refused with 400 and reads nothing outside the runs directory (test with `..`, `../x`, `a/b`, `/etc/passwd`, 101 characters, spaces, NUL, an encoded `%2e%2e` over HTTP; a symlink out of the runs directory is not followed).
- [x] The scrubber reproduces the step states at a time from the step times (`Replay.runningAt`, `tests/test_replay.py`: states at the moments around each finish, clamping before the start and after the end, a step with no finish time, junk input).
- [x] Replay shows the "replay, not live" banner, never sends a command and leaves other villages live. Verified 2026-12-09: `tests/test_replay_blocks.py` (Node: `Health.block` refuses with the replay reason although a token, a known session and enabled commands would otherwise allow one; `World.repos` shows the past run only on the replayed village, the others and the snapshot itself stay live); and `tools/walk_check.py` (`make a11y`, real headless Chrome, the page made to look live with a token): the banner "Replay, not live ... The other villages are live." is shown, Pause, Stop, Run and Maintainer pass are disabled with the replay reason, calling the Pause and Stop handlers anyway makes no request and sets the notice "Replay is not live", the other villages' snapshot data is unchanged, and closing the replay lifts the block. Also seen in `docs/screenshots/replay.png` and the visual baselines.
- [x] A replay is seen in a browser against the real server in the cluster (2026-12-10: realm 0.2.0 in namespace `hermes`; `GET /api/runs?repo=dsm0014/dsm-shai` listed the real run `swarm-example-20261210T043428` with `has_detail: true`; a headless Windows Chrome page on that server pressed "Replay" for it and set the scrubber halfway: the banner read "Replay, not live: dsm0014/dsm-shai, run swarm-example-20261210T043428, at 10:34:47 PM. The other villages are live.", the village showed the run's seven steps as passed, running and queued by their finish times, and the other villages stayed live; screenshot `/tmp/claude-1000/live/live-replay-final.png`, not committed. The live page has no `?replay=` parameter (demo only), so a script injected through a local proxy pressed the button).
