# Spec 17 — Deployment and Release

**Status:** DONE (realm 0.2.0 released (tag v0.2.0), deployed by Flux pinned by digest, and every dsm-shai spec 17 live check verified on 2026-12-10)

## Purpose

Describe how the realm gets from this repository into the dsm-shai cluster and how it is changed safely afterwards. The cluster side (Deployment, ingress, network policy, Flux stage) is dsm-shai spec 17; this spec covers what this repository owns.

## Behavior

**Image**
- `Dockerfile`: `python:3.12-slim`, standard library only, no `pip install`, copies `realm/` and `web/`, runs `python3 -E -s -u -B -m realm` on port 8080 (not `-I`: isolated mode drops the working directory from the import path, so the image exited at once; found by the first real smoke test, 2026-12-07). The image's default user is 10001; the cluster manifest runs the pod as UID 10000 so it can read the Hermes data volume, which is allowed because every file in the image is world-readable.
- The base image is pinned by digest when built for the cluster. The image has no registry: it is built with `make image` (`realm:dev`) and loaded into k3s the way the Hermes image is. The digest is recorded in dsm-shai `deploy/realm/realm.yaml`.

**What this repository gives dsm-shai** (`integration/dsm-shai/`)
- The deployment files, the Flux stage, the spec copy and the executor patch notes. The executor exists in three places that must stay identical: `realm/executor.py`, the integration copy `integration/dsm-shai/deploy/hermes/jobs/realm/executor.py` (a test fails when they differ), and dsm-shai's `deploy/hermes/jobs/realm/executor.py`, which a reviewed pull request in dsm-shai updates after each executor change. Any spec that changes the executor says so in its criteria.

**Release**
- A release is a tagged commit on `main` with a note listing the specs and criteria it completes. The image tag is `realm:<version>`; the pinned digest in dsm-shai changes only in a reviewed pull request that names the tag.
- Rollout order (the owner's terminal where noted): build and load the image (`sudo` for the load), create the `realm-token` secret with `sops`, add the Prometheus allow rule, apply the executor patch, wire the Flux stage, run the live checks of dsm-shai spec 17. Each step is a task in dsm-shai's task list.
- Rollback: `flux suspend kustomization realm` and scale the Deployment to 0; the swarm is unaffected because the realm only reads and writes the spool.
- `docs/operations.md` (new): the rollout and rollback steps, token rotation, the kill switch, how to read the logs and metrics (spec 16), and how to refresh the screenshots (spec 18).

**Compatibility**
- The snapshot contract (`docs/contract.md`) is versioned by a `version` field in the snapshot. A change that removes or renames a field raises the version; the executor and the server must agree on it, and the UI shows "version mismatch" instead of drawing a snapshot it does not understand.

## Acceptance Criteria

- [x] The executor copy in dsm-shai matches this repository's executor (`test_dsm_shai_copy_matches_source`).
- [x] The image installs nothing and runs a non-root user (`Dockerfile`).
- [x] `make image` builds and the container starts, answers `/api/health` and serves `/` (a script run before each release). Run for real against Docker 25.0.2 on 2026-12-07: the first run FAILED because the image's command could not import `realm` (`-I`), fixed in the Dockerfile; after that `make smoke` passes, including `--hardened` (user 10000, read-only root filesystem with a tmpfs /tmp, all capabilities dropped, no privilege escalation, as in the cluster manifest). Not run: the image inside k3s. The script: `tools/image_smoke.py` (`make smoke`) builds, starts the container with the port on the loopback only, checks `/api/health`, the page, the security headers and `/api/session`, and always stops what it started; `tests/test_image_smoke.py` covers it against a real realm server with a fake `docker`. 
- [x] The snapshot carries `version`, and the UI refuses an unknown version with a visible message (`SNAPSHOT_VERSION` in `realm/state.py`, `test_snapshot_carries_its_contract_version`, `Health.versionProblem` in `tests/test_health.py`; also fed a version 2 snapshot to the real page in headless Chrome 2026-12-06: it showed the mismatch message and drew no villages, then drew normally again on a version 1 snapshot). A snapshot with no `version` is drawn (an older server). The executor does not carry the version yet: only the snapshot is versioned.
- [x] `docs/operations.md` exists with rollout, rollback, token rotation, kill switch and screenshot refresh (written by hand 2026-12-06 after the swarm's attempts were closed by the maintainer; its commands were checked against dsm-shai's Makefile and `deploy/realm/README.md`; none of the rollout has run, because the realm is not deployed).
- [x] The rollout tasks in dsm-shai's task list are done and dsm-shai spec 17's live checks pass. Rollout done: realm 0.2.0 runs in namespace `hermes` as `deploy/realm` (pinned by digest, deployed by Flux), the executor container `realm-exec` in the Hermes pod has a live heartbeat. Live checks run 2026-12-10 (results in dsm-shai's `specs/17-realm.md`, PR to follow): passed are the read-only `/opt/data`, the egress rule, `make realm-test`, the ingress and the cross-namespace refusal, `plan` as a dry run with the Haiku counter unchanged, `run` without `confirm` refused, `run` with `confirm` starting a real swarm, `pause` and `resume`, `make swarm-preflight` and the secrets checks. **Still open:** (1) a second `run` refused `busy` while a swarm runs, and a `stop` that ends a running swarm: the example swarm finishes in about 25 seconds and the check was sent one command at a time, so the second `run` arrived after the first had finished (and started a second real swarm, 2 Haiku calls) and `stop` found nothing to stop; (2) a swarm started with `make swarm-run` seen by the executor, not run (only one swarm was allowed). The offline tests cover both refusals. Completed 2026-12-10 04:43 UTC: the busy refusal (a second realm `run` one second after the first), a realm `stop` ending that running swarm (exit -15), and a `make swarm-run` swarm refused `busy` by the realm then stopped by it were verified live; dsm-shai spec 17 is DONE (dsm-shai #335) and its task list has no rollout items left.
- [x] A release note lists the specs completed since the last tag (`docs/releases/0.2.0.md`, written 2026-12-09; there is no tag yet, so it covers everything since image 0.1.1). The rollout criterion above stays open.
