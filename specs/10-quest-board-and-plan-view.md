# Spec 10 — Quest Board and Plan View

**Status:** TODO (the board draws the running plan procedurally today; sprites, layout rules and the dry-run plan view are open)

## Purpose

Make the quest board the place where the owner sees what a village is doing: the steps of the running plan, their dependencies and states, and, after a `plan` command, the plan that a dry run would execute.

## Behavior

**Running plan**
- The board draws the village's `running.steps` as notes (spec 07), laid out in layers by dependency depth: steps with no dependencies in the first column, a step one column to the right of its deepest dependency. Rows within a column keep the order of the plan. At most 12 steps are drawn; a plan with more shows the first 12 and a "+N" note.
- Dependency lines join a note to each dependency. A `running` step is drawn with a ring, a `passed` step with a seal, a `queued` step plain.
- A title shows the task name; "no quest" when `running` is `null`; fog and "?" when the key is absent.
- Tooltips give the step title (truncated to 80 characters), its tag, its worker (`chat` or `haiku`), its state and the words "inferred from the run directory".

**Plan from a dry run**
- When a `plan` command is done, the details panel offers "Show plan on the board". The executor's result for `plan` carries the plan: `plan.steps`, each with `id`, `title` (at most 80 characters), `tag` and `deps`, at most 12 steps, and the task name. The server passes it through in `commands.recent`.
- The plan is drawn as ghosted notes (half opacity) with the label "plan only, nothing has run", on the board of that command's repository. It disappears when a run starts for that repository, when the owner dismisses it, or after 10 minutes.
- A plan never turns a step `passed` or `running`; ghosted notes have no state.

**Limits**
- Titles come from the swarm and are drawn as text only, never as markup. Control characters are stripped.

## Acceptance Criteria

- [ ] The layout puts every step right of all its dependencies and keeps plan order within a column (a pure function with unit tests under Node).
- [ ] More than 12 steps draw 12 plus a "+N" note.
- [ ] Unknown `running` draws fog and "?"; `null` draws "no quest".
- [ ] Tooltips carry title, tag, worker, state and "inferred".
- [ ] The executor's `plan` result carries `plan.steps` within the limits (executor test), and the snapshot passes it through (state test).
- [ ] The executor change is re-copied into `integration/dsm-shai/deploy/hermes/jobs/realm/executor.py` (enforced by `test_dsm_shai_copy_matches_source`), and a pull request in dsm-shai updates its own copy (spec 17).
- [ ] The ghosted plan shows after a `plan` command, clears on run start, dismissal and after 10 minutes, and never shows a state.
- [ ] A title containing markup or control characters is drawn as plain text.
