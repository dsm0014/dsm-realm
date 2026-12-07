# Operations Guide

## Rollout order

1. Build and load the image with `make image`.
2. Create the `realm-token` secret using `sops`.
3. Add the Prometheus allow rule for the `realm` ServiceAccount.
4. Apply the executor patch.
5. Wire the Flux stage.
6. Run the live checks of [dsm-shai spec 17](dsm-shai-spec-17.md). Ensure compliance with [dsm-shai spec 15](dsm-shai-spec-15.md).

## Rollback

Run `flux suspend kustomization realm`, then scale the `realm` Deployment in namespace `hermes` to 0 replicas. The swarm remains unaffected.

## Kill switch

Use the same procedure as rollback: suspend the `realm` kustomization, then scale the `realm` Deployment in namespace `hermes` to 0 replicas.

## Token rotation

1. Generate a new token value with `openssl rand -hex 32`.
2. Write the new value into the `sops`-encrypted secret.
3. Commit only the ciphertext, never the plaintext.
4. Let Flux apply the updated secret.
5. Restart the `realm` Deployment.
6. Enter the new token in the browser.

## Logs

The `realm` and `realm-exec` containers write their logs to standard output.

## Screenshots

Refresh them with `make screenshots` once the target exists.
