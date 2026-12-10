# Spec 05 — Visual Vocabulary (what each thing means)

**Status:** DONE (every mapping is drawn and tested)

## Purpose

Fix the meaning of every picture element once, so art, tooltips, accessibility text and tests use the same table. Nothing is drawn that is not in this table, and nothing in the swarm that matters is missing from it.

## Behavior

| Element | Means | States and how they show | Sprite ids (spec 06) |
|---|---|---|---|
| Village | one repository | idle, running, closed (not allowed), selected (gold edge) | `house` (hamlets), `tavern` |
| Quest board | the running plan of that village | empty "no quest"; steps as nodes joined by dependency lines; node state queued, running (ring, pulses), passed; unknown fogged | `board`, `note_queued`, `note_running`, `note_passed` |
| Field | a local (`chat`) step | queued bare, running growing with a farmer working, passed golden | `field_bare`, `field_sprout`, `field_growing`, `field_golden`, `farmer_*` |
| Cauldron and cook | a Haiku (`hard`) merge or judge step | queued cold, running boiling with the cook stirring, passed with a bowl | `cookpot_*`, `cook_*` |
| Pond and fisherman | a Haiku research or search step | queued sitting, running reeling with the bobber moving, passed with a fish | `pond`, `fisher_*`, `bobber_*`, `fish` |
| Mill | the local model: slots in use out of the cap and the GPU | wheel turns while any slot is in use; lanterns lit per slot in use; unknown fogged | `mill_wheel`, `mill_lamps_off`, `mill_lamps_on` |
| River | GPU memory used out of total | level from low to high; unknown fogged and labelled "?" | `river_*`, `gauge_*` |
| Granary | Haiku daily cap still free | five fill levels from empty to full; unknown fogged | `granary` |
| Tavern and resting villagers | idle: nothing running for that repo, or the realm halted | villagers sit and drink; asleep when halted | `tavern`, `rester_*` |
| Town crier and banner | the maintainer: its mode and last pass | banner label is the mode (`observe`, `merge`, `merge-and-run`); colour is the last status; the crier rings when a pass is running | `crier_*`, `banner_*`, `emblem_*` |
| Scroll | one recent run | colour and stamp: ok (check), failed (cross), capped (hourglass), skipped (dash); a sealed letter beside it when the run opened a PR | `scroll_*`, `sealed_letter` |
| Gate and portcullis | a repo that is not allowed (never the `unassigned` runs entry, which is not a repo) | closed gate with the portcullis down | `gate_open`, `gate_closed` |
| Curfew bell and dimmed map | the realm is halted: paused or a kill switch is set | bell rings, map dims, the reasons are listed in words | `bell`, `bell_waves` |
| Guard | a repo that is not allowed (with the gate row) | two guards stand at the closed gate | `guard_*` |
| Executor offline | the executor's heartbeat is older than 30 s | not a picture element: a text badge "executor offline" in the header, and every command button disabled with that reason | none |
| Fog and "?" | the value is unknown | translucent mist over the element with a "?" | `fog`, `question_mark` |
| Effects | events: a step passes, a run fails, a bell rings, a village is selected, a step runs | sparkle, failure puff, chimney smoke, waves, ring, glow | `sparkle`, `fail_puff`, `smoke`, `bell_waves`, `select_ring`, `run_glow` |

**Rules**
- Colour is never the only carrier of meaning: every state also has a shape, a stamp or a word (spec 14).
- An element for an unknown value is fogged; it is never drawn in its "idle" or "ok" form.
- The vocabulary does not grow without a row here; a new row names its snapshot field and its tooltip.

## Acceptance Criteria

- [x] Field, cauldron, pond, scroll, mill, granary, tavern, crier, banner, board, portcullis and the fogged river are drawn from the snapshot (screenshots 2026-12-06, `docs/screenshots/`).
- [x] Unknown values are fogged with a "?" and are never drawn as ok or idle (`test_unknown_when_nothing_published` for the data; the fog drawing in `web/art.js`).
- [x] Every row has a tooltip that states the meaning and state in words; a test checks that each hit region of a full snapshot has non-empty text. (`tests/test_map_page.py`: river, mill, granary, quest board, steps, maintainer, crier, gate, guards, open gate, curfew and scrolls all have tips in words; every region of ten snapshots is non-empty.)
- [x] The river shows a level from the snapshot's GPU memory and is fogged when it is unknown. (`test_the_river_shows_a_level_and_is_fogged_when_unknown`: 6000 of 24000 MB gives "25%" in caption and tip; unknown gives "GPU memory: unknown" and a fogged tip.)
- [x] The curfew bell and the dimmed map show when paused or a kill switch is set, and list the reasons in words. (`test_the_curfew_shows_when_paused_or_a_kill_switch_is_set_with_reasons`: nothing when calm; "REALM HALTED: paused" and "REALM HALTED: no-haiku, maint-off" with a tooltip listing the same.)
- [x] A closed village shows two guards at its gate (screenshot 2026-12-06, `docs/screenshots/demo-full.png`).
- [x] A dead executor shows the "executor offline" badge and disables commands. (The UI reads `global.executor` through `Health.executorOffline`; `test_a_dead_executor_shows_the_offline_badge_and_a_live_one_hides_it` and the buttons test with a dead executor.)
- [x] The crier rings only while a maintainer pass is running, and the banner colour follows the last status. (A pass is running when the server reports its lock held, `maintainer.pass_running` from `$MAINT_STATE/locks/<slug>.lock` via `/proc/locks` (`realm/state.py`, so scheduled passes count), or when a `maint-run` command is running; `web/js/maint.js`. null (unreadable lock) neither rings nor claims idle: the tooltip says unknown. Tests: `tests/test_locks.py` `MaintainerPassLocks` with a `/proc/locks` fixture and `test_the_crier_rings_only_while_a_pass_runs_and_the_banner_follows_the_last_status`. Before, the crier always rang.)
- [x] A test fails when a sprite id in this table is missing from `art/manifest.json`. (`tests/test_vocabulary.py` parses this table and checks each id, `*` names matching at least one.)
