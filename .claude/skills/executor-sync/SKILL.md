---
name: executor-sync
description: Keep the three copies of realm/executor.py identical after any executor change (the repo copy, the integration copy, and the one in dsm-shai). Use whenever realm/executor.py is edited, or specs 10 or 12 are implemented.
---

# Executor sync

`realm/executor.py` exists in three places that must stay identical:

1. `realm/executor.py` (source of truth).
2. `integration/dsm-shai/deploy/hermes/jobs/realm/executor.py` (a test in `tests/test_executor.py` enforces equality).
3. `deploy/hermes/jobs/realm/executor.py` in `dsm0014/dsm-shai`, updated by a reviewed PR there.

## Steps

1. Edit `realm/executor.py`, then `cp realm/executor.py integration/dsm-shai/deploy/hermes/jobs/realm/executor.py`.
2. Run `make test`; commit and open the realm PR.
3. In dsm-shai, on a branch, copy the same file to `deploy/hermes/jobs/realm/executor.py`, run `make test`, open the PR. After it merges, reconcile Flux and restart the Hermes pod (`kubectl -n hermes rollout restart deploy/hermes`; the executor restarts with it).
4. The executor fails closed and runs processes only with argument lists built from validated names; keep that when changing it.
