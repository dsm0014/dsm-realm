# Operations

## Rollout order

1. Build and load the image with `make image`.
2. Create the realm-token secret with sops.
3. Add the Prometheus allow rule for the realm ServiceAccount.
4. Apply the executor patch.
5. Wire the Flux stage.
6. Run the live checks of dsm-shai spec 17.

## Rollback

Run `flux suspend kustomization realm` first. Then scale the realm Deployment in namespace `hermes` to 0 replicas. The swarm is unaffected by this rollback.

## Kill switch

The kill switch is the rollback above: suspend the `realm` kustomization, then scale the realm Deployment in namespace `hermes` to 0 replicas. A dedicated kill-switch procedure is not defined in this page.

## Token rotation

1. Generate a value with `openssl rand -hex 32`.
2. Write it into the sops-encrypted secret.
3. Commit only the ciphertext.
4. Let Flux apply it.
5. Restart the realm Deployment.
6. Enter the new token in the browser.

## Logs

The logs are written to standard output of the `realm` and `realm-exec` containers.

## Screenshots

Refresh the screenshots with `make screenshots` once that target exists.
