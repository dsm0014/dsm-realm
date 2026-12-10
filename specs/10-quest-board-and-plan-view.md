# Spec 10 — Quest Board and Plan View

**Status:** DONE (built 2026-12-06: the running board with layout rules, the 12-note cap, per-note tooltips and plain-text titles, and the dry-run plan view: the executor's `plan` result, the snapshot pass-through, the ghosted notes and the panel button; the dsm-shai copy of the executor is merged (#264); note sprites are done in spec 07; a plan from a real dry run was seen live on 2026-12-10: the realm's `plan` on `swarm-example` in the cluster finished `ok`, the executor attached a 7-step plan to the snapshot, and the page drew it ghosted)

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

- [x] The layout puts every step right of all its dependencies and keeps plan order within a column (`Layout.boardGraph`, `tests/test_board_layout.py`: a diamond, ids that look numeric, a step listed before its dependencies, cycles, duplicate and missing ids, junk input; a cycle is the one case where a step cannot be right of all of them).
- [x] More than 12 steps draw 12 plus a "+N" note (`boardGraph` returns `more`; the board prints "+N more"; seen in the `long-names` scenario with 18 steps; dependencies on steps beyond the cap are ignored).
- [x] Unknown `running` draws fog and "?"; `null` draws "no quest" (the `unknown` and `idle` scenarios, committed screenshots and the visual baselines).
- [x] Tooltips carry title, tag, worker, state and "inferred" (`Tips.step`, tested; each note has its own 6-unit hit region in `web/village.js`, which is not covered by a test, and is small until the map is zoomed).
- [x] The executor's `plan` result carries `plan.steps` within the limits (executor test), and the snapshot passes it through (state test). The executor reads the plan.json the swarm writes for a dry run (`runs/<id>/plan.json`, checked in `dsm-shai/deploy/hermes/jobs/swarm/swarm.py`, not through a real dry run), keeps 12 steps of id, title (80 plain characters), tag and deps, and never passes instructions or inputs on; the server cuts it again; a run id or link that leaves the runs directory is never read (`tests/test_executor.py`, `tests/test_state.py`).
- [x] The executor change is re-copied into `integration/dsm-shai/deploy/hermes/jobs/realm/executor.py` (done, enforced by `test_dsm_shai_copy_matches_source`), and a pull request in dsm-shai updates its own copy (spec 17): dsm-shai #264 is merged; verified 2026-12-09 with `cmp` that dsm-shai origin/main `deploy/hermes/jobs/realm/executor.py` is byte-identical to `realm/executor.py` here.
- [x] The ghosted plan shows after a `plan` command, clears on run start, dismissal and after 10 minutes, and never shows a state (`web/planview.js`, `tests/test_planview.py`: newest finished plan of that repository, no state on any step, ended by a run starting, by age (a timer renders at ten minutes) and by another repository; the panel button, `tests/test_panel.py`; `?plan=demo/beta` and the visual baseline show it; not run through a real changing snapshot in tests; live 2026-12-10, see the next criterion).
- [x] A title containing markup or control characters is drawn as plain text (`Fmt.clean`: control characters become spaces, 80 characters at most; markup is never interpreted because the DOM helper uses `textContent` and the canvas draws text; tested for tooltips, and the panel's step list still shows the raw title through `textContent`).
- [x] A plan from a real dry run shows in the snapshot and on the page (2026-12-10, the cluster's realm 0.2.0): `POST /api/command` `plan` for `dsm0014/dsm-shai` / `swarm-example` was accepted (202), the executor finished it `ok` ("finished ok") and `GET /api/world` carried `commands.recent[].plan` with 7 steps; the Haiku counter stayed at 59 before and after. A headless Windows Chrome page on the real server (through `kubectl port-forward svc/realm`, selecting `dsm0014/dsm-shai` and pressing "Show plan on the board") drew the ghosted plan in that village with the caption "plan only, nothing has run" and no step state; screenshots `/tmp/claude-1000/live/live-plan-final.png` and `live-plan-final-zoom.png` (not committed). The live page has no `?plan=` parameter (those are demo-mode only), so the page was driven by a script injected through a local proxy.
