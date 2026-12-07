# Operations

This page covers rollout, rollback, the kill switch, token rotation, logs, and screenshots for the owner.

## Rollout order

1. Build and load the image with `make image`.
2. Create the realm-token secret with sops.
3. Add the Prometheus allow rule for the realm ServiceAccount.
4. Apply the executor patch.
5. Wire the Flux stage.
6. Run the live checks of dsm-shai spec 17.

## Rollback

1. Run `flux suspend kustomization realm`.
2. Scale the realm Deployment in namespace `hermes` to 0 replicas.

The swarm is unaffected by this rollback.

## Kill switch

The kill switch is separate from rollback; rollback does not invoke it. Its definition and procedure are in spec 15. The steps are to be taken from spec 15.

## Token rotation

1. Generate a value with `openssl rand -hex 32`.
2. Write it into the sops-encrypted secret.
3. Commit only the ciphertext, never the plaintext.
4. Let Flux apply the secret.
5. Restart the realm Deployment.
6. Enter the new token in the browser.

## Logs

The logs are in the `realm` and `realm-exec` containers and are written to standard output.

## Screenshots

Refresh the screenshots with `make screenshots`. This target is only available once it exists.
