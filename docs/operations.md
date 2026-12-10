# Operations guide

For the owner. The cluster side (Deployment, ingress, network policy, Flux stage) lives in the dsm-shai repository: its `deploy/realm/README.md` has the exact commands and its spec 17 the design. This page is the order of work and the controls. Commands marked *dsm-shai* run in a checkout of that repository.

Status on 2026-12-10: realm 0.2.1 runs in the namespace `hermes`. Flux deploys it from the `dsm-shai` repository, and the image is pinned by digest. It is never applied by hand. `make demo` (see [`README.md`](../README.md)) still runs the realm against a fake swarm on your machine.

## First rollout (done 2026-12-10)

These were the one-time steps of the first rollout, all done by 2026-12-10 (dsm-shai spec 17). They are kept as a record; a new version follows Releasing a new version below.

1. **Build and load the image.** From this repository: `docker build -t dsm-shai/realm:0.1.0 .`, then `docker save dsm-shai/realm:0.1.0 | sudo k3s ctr images import -`, then read the sha256 digest with `sudo k3s ctr images ls | grep dsm-shai/realm`. Run `make smoke` first to check the image starts and answers. Put the 64-hex-digit digest in dsm-shai `deploy/realm/realm.yaml`; the placeholder there is deliberately invalid so an unpinned image never runs.
2. **Create the token secret.** Generate the value in the shell and write it into `deploy/secrets/realm-token.sops.yaml` with `sops`, as in dsm-shai `deploy/realm/README.md`; commit only ciphertext. Until the secret exists the realm starts and refuses every command with 403.
3. **Add the Prometheus allow rule** for the `realm` ServiceAccount to port 9090, in dsm-shai `deploy/istio/policies/policies.yaml`.
4. **Apply the executor patch** (the `realm-exec` container in the Hermes pod, dsm-shai `deploy/hermes/realm-exec.patch.md`). Hermes restarts: roll this out when `make swarm-status` says `not running`. The executor must be the same file as `realm/executor.py` here (see the three copies in [`specs/17-deployment-and-release.md`](../specs/17-deployment-and-release.md)).
5. **Wire the Flux stage** (`realm.yaml` in `clusters/dsm-shai/kustomization.yaml` in dsm-shai).
6. **Run the live checks** from dsm-shai spec 17 (and one more of ours, which only the cluster can answer: while a repo-work run is in progress, the realm must show that repository as running; it reads the swarm's lock through `/proc/locks`, which depends on the realm pod seeing the same node's kernel locks and the same device for the shared volume. If the village stays idle during a run, that is the cause to look at): *dsm-shai* `make realm-status`, `make realm-test` (health answers 200, a command without the token is refused with 403) and `make realm-logs`.

## Releasing a new version

The realm is never deployed by hand; it is only deployed by Flux from dsm-shai.

1. In this repository, merge the release note `docs/releases/X.Y.Z.md` by pull request, then run:

```sh
git tag -a vX.Y.Z -m "Release X.Y.Z" && git push origin vX.Y.Z
timeout 900 docker build -t dsm-shai/realm:X.Y.Z .
timeout 300 python3 tools/image_smoke.py --tag dsm-shai/realm:X.Y.Z --no-build --hardened
```

2. In `dsm-shai`, run `scripts/load-realm-image.sh X.Y.Z`. It imports the image into k3s under the digest-named entry and prints the image line to use.

```sh
scripts/load-realm-image.sh X.Y.Z
```

3. In `dsm-shai`, open a pull request that sets the image in `deploy/realm/realm.yaml` to `dsm-shai/realm:X.Y.Z@sha256:DIGEST`, merge it, then run:

```sh
flux reconcile source git flux-system && flux reconcile kustomization realm
kubectl -n hermes rollout status deploy/realm && make realm-test
```

**Metrics are scraped (XS, after Release section):** edit `docs/operations.md`: in the bullet that starts "**Metrics:**", replace the sentence "Scraping it is a dsm-shai change that has not been made." with "Prometheus scrapes it through the ServiceMonitor realm in dsm-shai; the series up{job="realm"} is 1 while the scrape works." Change nothing else.

**Why each step matters**

- A plain `docker save` piped to `k3s ctr images import` registers only the tag, so the kubelet cannot resolve the digest and the pod sits in `ImagePullBackOff`. The load script fixes this.
- The Deployment strategy is `Recreate`, so a bad image means downtime until the fix lands. That is why the smoke test runs first and why you watch the rollout status.
- The Service is named `realm`, so Kubernetes would set `REALM_PORT` to a tcp URL. That is why the manifest has `enableServiceLinks false` and the server reads `REALM_LISTEN_PORT`.

## Rollback

*dsm-shai*: `flux suspend kustomization realm`, then `kubectl -n hermes scale deploy/realm --replicas=0`. Flux would put the replica back at its next reconcile, so suspend first. The swarm is unaffected: the realm only reads state and writes command files to its spool. Undo with `kubectl -n hermes scale deploy/realm --replicas=1` and `flux resume kustomization realm`.

## Kill switches

Two different things are called that; they are separate.

- **Switching the realm off** is the rollback above. The swarm keeps running.
- **Stopping the swarm itself** is not done from the realm's files: *dsm-shai* `make swarm-stop` stops a running swarm, `make hermes-pause` blocks new Hermes turns and cron runs, and `make maint-stop` stops maintainer passes. The realm shows these states (a curfew banner and a note naming the reason) but it cannot suspend or resume the maintainer: that is always refused, by design ([`specs/12-maintainer-controls.md`](../specs/12-maintainer-controls.md)); run `make maint-suspend` or `make maint-resume` in dsm-shai.

## Token rotation

1. Generate a new value in the shell with `openssl rand -hex 32`, without printing it or writing it to a file in the repository.
2. Write it into `deploy/secrets/realm-token.sops.yaml` with `sops` (dsm-shai), and commit only the ciphertext.
3. Let Flux apply the Secret, then restart the server: *dsm-shai* `make realm-restart`.
4. Enter the new token in the browser. The page keeps it in memory only, so reloading asks again.
5. Read a token back later with `kubectl -n hermes get secret realm-token -o jsonpath='{.data.token}' | base64 -d`.

Five wrong tokens in a minute lock commands for a minute, even for the right token ([`specs/15-security-and-hardening.md`](../specs/15-security-and-hardening.md)).

## Logs, metrics and health

- **Logs:** the `realm` container (server) and the `realm-exec` container (executor, inside the Hermes pod) write to standard output; *dsm-shai* `make realm-logs` shows the last 100 lines of each. The server writes one JSON record per command and per rejected request (time, event, verb, repo, task, status, outcome, duration); never the token or the request body.
- **Metrics:** `GET /api/metrics` (Prometheus text, no token, no repository names). Prometheus scrapes it through the ServiceMonitor realm in dsm-shai; the series up{job="realm"} is 1 while the scrape works.
- **Health:** `GET /api/health` always answers `{"ok": true}`; `GET /api/health?deep=1` adds whether the spool is writable, the state directories are readable and the catalog is fresh. The field list is in [`docs/contract.md`](contract.md); the design is in [`specs/16-realm-observability.md`](../specs/16-realm-observability.md).
- **On the page:** an "executor offline" badge and a note saying what is fogged and why.

## Tools you run locally

These need Chrome (from WSL, your Windows Chrome) or Docker and are never run by `make test` or by the maintainer:

- `make screenshots` renders demo scenarios to `docs/screenshots/`.
- `make visual` compares them with the committed baselines at three sizes; `make visual-update` replaces the baselines after you have looked at the new images.
- `make layout` checks that nothing scrolls sideways and touch targets are 44 px on narrow screens.
- `make perf` times the map drawing against the budget; `python3 tools/perf_check.py --frames` counts animation frames. `--mode hidden|toggle|ambient` checks a hidden tab (0 frames, one redraw on return), the Motion toggle over reduced motion, and that the 8 fps ambient layer leaves the state pictures equal to the still picture.
- `make smoke` builds the image, starts it and checks it.
