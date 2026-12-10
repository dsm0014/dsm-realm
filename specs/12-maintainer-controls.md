# Spec 12 — Maintainer Controls (suspend and resume)

**Status:** DONE (executor, contract, panel and List view text built and tested; the dsm-shai copy is merged (#264); decided 2026-12-06: option C, read-only; `maint-suspend` and `maint-resume` answer with a clear refusal)

## Purpose

Show the repo maintainer's state in the realm, and keep suspending and resuming it where cluster credentials already live: the owner's terminal. The realm never holds a right to change the CronJob.

## Behavior

**Decision.** Suspending a CronJob is a Kubernetes API call. The executor runs in the Hermes pod, whose ServiceAccount every container in the pod shares, including the agent, so granting it the right would grant the agent the same right. The owner chose **option C: no control from the realm** (2026-12-06). Not chosen, and recorded so it is not rediscovered: option A (give the Hermes ServiceAccount the right) is rejected; option B (a separate switch pod with its own ServiceAccount and a Role limited to `get` and `patch` on `cronjobs.batch/repo-maintainer`) stays available if the owner reverses the decision, and would need a new spec.

**What the realm does**
- The details panel and the List view (spec 14) show the maintainer's state read-only: the mode, the last pass and its status, and whether the CronJob is `suspended` or `running` (from the CronJob state the snapshot already reads from Prometheus; unknown is fogged and said in words).
- Under it, one line of text: "To suspend or resume the maintainer, run `make maint-suspend` or `make maint-resume` in dsm-shai." There are no suspend or resume buttons.
- The executor answers `maint-suspend` and `maint-resume` with state `refused` and the message "the realm does not change the maintainer; run make maint-suspend or make maint-resume in dsm-shai", for any client that still sends them. The verbs stay in the contract table as always-refused, so an old browser tab gets a clear answer, not an unknown-verb error.
- `REALM_ALLOW_CRON_SWITCH` is removed from the executor; dsm-shai's manifest may keep setting it to 0, which has no effect.
- `maint-run` (one manual maintainer pass) is unchanged and stays in spec 03.

## Acceptance Criteria

- [x] The executor answers `maint-suspend` and `maint-resume` with state `refused` and the message above, starts nothing and touches no cluster API (`tests/test_executor.py`, `test_maintainer_switches_are_always_refused_with_the_make_commands`).
- [x] No code path in `realm/` or the executor patch calls the Kubernetes API or `kubectl` (`tools/check_repo.py` scans `realm/` for kubectl, `/apis/`, `/api/v1/namespaces`, `kubernetes.default`, `kubernetes.client`, `serviceaccount/token`; the dsm-shai patch was not scanned).
- [x] The panel and the List view show mode, last pass, last status and `suspended` or `running` or "unknown" in words, with the make commands, and no suspend or resume button. Verified 2026-12-09 by `tests/test_maintainer_view.py` (Node, fake DOM: renders `Panel.build` and `Parts.listTable` for a suspended, a running and an unknown maintainer; both views say the mode, "last pass", the last status, `suspended` / `running` / "suspended or running" unknown, name `make maint-suspend` and `make maint-resume`, and contain no button whose text mentions suspend or resume); `tests/test_panel.py` still checks the panel has only the three command buttons. The List view now has the make-commands sentence under the villages table and both views say "last pass".
- [x] The executor change is re-copied into `integration/dsm-shai/deploy/hermes/jobs/realm/executor.py` (done, enforced by `test_dsm_shai_copy_matches_source`); dsm-shai #264 is merged; verified 2026-12-09 with `cmp` that dsm-shai origin/main `deploy/hermes/jobs/realm/executor.py` is byte-identical to `realm/executor.py` here.
- [x] `docs/contract.md` lists the two verbs as always refused, and spec 03's table says the same.
- [x] `REALM_ALLOW_CRON_SWITCH` is gone from `realm/executor.py` and the contract.
