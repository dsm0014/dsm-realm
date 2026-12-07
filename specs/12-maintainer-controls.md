# Spec 12 — Maintainer Controls (suspend and resume)

**Status:** BLOCKED (needs the owner's decision on credentials; today `maint-suspend` and `maint-resume` answer "not implemented")

## Purpose

Let the owner suspend and resume the repo maintainer's CronJob from the realm, without putting cluster credentials anywhere an agent or the browser can reach them. Today the same effect is `make maint-suspend` and `make maint-resume` at the owner's terminal.

## Behavior

**Why this needs a decision.** Suspending a CronJob is a Kubernetes API call (`patch` on `cronjobs.batch/repo-maintainer` in `hermes`). The executor runs in the Hermes pod, whose ServiceAccount is shared by every container in it, including the agent. Granting that account the right to patch a CronJob would give the agent the same right.

**Options**
- **A. Give the Hermes ServiceAccount the right.** Rejected: it widens the agent's powers for a convenience.
- **B. A separate switch pod (recommended).** A small Deployment `realm-switch` in `hermes` with its own ServiceAccount and a Role limited to `get` and `patch` on the one CronJob (`resourceNames: ["repo-maintainer"]`). It reads the same spool, accepts only `maint-suspend` and `maint-resume`, applies the executor's validation rules (spec 03), patches `spec.suspend` through the API with the standard library, and writes the result. The realm server and the executor stay credential-free.
- **C. No control from the realm.** The two verbs stay refused and the details panel shows the maintainer's state read-only with the make command to use. This is the default until B is chosen.

**If B is chosen**
- The verbs keep the contract in spec 03; `REALM_ALLOW_CRON_SWITCH` is replaced by the existence of the switch pod (the executor still refuses these two verbs, and the switch pod handles them).
- The panel shows "suspended" or "running" from the CronJob state the realm already reads (Prometheus), and the buttons are disabled when that state is unknown.
- Every suspend and resume is written to the audit entry the executor writes for commands.
- Fail closed: no token, a wrong resource name, or any API error leaves the CronJob as it is and reports `failed`.

## Acceptance Criteria

- [ ] The owner chooses B or C and the choice is recorded here (a line in this spec and the task list).
- [ ] (B) The switch pod's Role grants only `get` and `patch` on `cronjobs.batch/repo-maintainer` in `hermes`; a test of the manifest rejects any wider rule.
- [ ] (B) Only `maint-suspend` and `maint-resume` are handled; every other verb in the spool is ignored by it (offline test with a fake API).
- [ ] (B) A suspend then a resume leaves the CronJob as it started (offline test with a fake API), and an API error changes nothing and reports `failed`.
- [ ] (B) The Hermes pod's ServiceAccount has no new rights (a manifest check).
- [ ] (C) The panel shows the maintainer state read-only with the make command, and the verbs are refused with that message.
