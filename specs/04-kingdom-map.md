# Spec 04 — Kingdom Map (layout, interaction, panels)

**Status:** DONE (every criterion verified by 2026-12-10; the village area is filled by the spec 08 ground and the props, reviewed in the 1400x900 running and many renders)

## Purpose

Specify the map screen: where villages and shared stations sit, what can be selected, what each panel shows and how the screen reacts to the world snapshot. What each picture element means is spec 05; how it is drawn is specs 06 to 11.

## Behavior

**Map**
- One canvas (`#map`) in a stage that scales to its width. Logical size 1000 x 700 map units; a village is 200 x 150 units.
- One village per repository. The first 8 repositories stand on an ellipse (centre 500, 340; radii 370 and 215), the first at the top, in the order of the snapshot. Further repositories are hamlet houses, 78 x 30 units, twelve to a row, rows stacked upward from y = 664 with a shared lane road above the top row. Each extra row shrinks the ring (and from two rows its villages are drawn at 0.85) so nothing overlaps. The layout is `web/layout.js`.
- Shared stations sit in the middle: the mill (local model slots and GPU), the granary (Haiku daily cap) and the river across the map (GPU memory). Dashed roads join each village to the mill and granary.
- The `unassigned` entry (`kind: "unassigned"`, runs that belong to no repository) is not a village: it is never drawn on the map and never closed, refused or allowed. It stays in the roster ("runs, no repository"), the List view ("Runs with no repository") and the details panel (recent runs only, no gate, task picker or command button; `tests/test_unassigned.py`).
- A village that is not `allowed` is drawn closed (the portcullis, no fields); unknown data is fogged (spec 05).
- The animation clock redraws every frame while the page is visible and the realm is not halted; a halted realm draws still frames, and a hidden tab draws nothing (spec 20).

**Interaction**
- Hovering a village, step, station, scroll or banner shows a tooltip in words (what it is, its state, how old the data is, and "inferred" for step state).
- Clicking a village, hamlet or roster chip selects it. The selection is shown by a gold edge and the details panel fills in. Selection survives a snapshot refresh and clears when the repo disappears.
- The roster (`#roster`) lists every repository with a status word ("running", "idle", "refused") and selects on click, so the map is never the only way in.

**Header and commands**
- Header: connection badge (`live`, `polling`, `demo`, `connecting`, `disconnected`), Pause and Stop (disabled until commands are unlocked and the state is known), the token form, "Lock commands", and the snapshot time.
- The details panel shows the selected village: the running task and its steps, the last runs with status, calls and PR links, the maintainer mode and last pass, and the buttons `plan`, `run`, `maint-run` for each catalog task. Buttons are disabled when commands are locked, the executor is dead, or the state needed is unknown, and say why.
- The command log (`#log`) lists the latest commands with state and message, newest last.

**Connection**
- Server-sent events by default; polling every few seconds when SSE fails; `?demo=1` runs the client-side sample world with commands off (spec 21).

## Acceptance Criteria

- [x] Three villages on the ellipse with the mill and granary in the middle, and the roster, panel and log present (screenshot 2026-12-06, `docs/screenshots/live-idle.png`).
- [x] A running village shows its quest board, fields, cauldrons, pond and scrolls (screenshot 2026-12-06, `docs/screenshots/demo-running-village.png`).
- [x] A closed village shows the portcullis; an unknown river is a fogged band with a "?" (screenshot 2026-12-06, `docs/screenshots/demo-full.png`).
- [x] Sprites and spacing: no sprite overlaps its neighbour (cooks stand clear of the next cauldron, the hoeing farmer clear of the field), and the village area is used, not mostly empty. See spec 07. (2026-12-10: overlaps by `tests/test_village_layout.py` (passes); the village area is now floored with grass tiles and the map around it carries seeded decoration, renders of the idle, running, halted, unknown and many scenarios at 1400x900 and 390x844 looked at; an idle village's lower half still shows only the scarecrow, sheaves and watering can on grass, which reads as used ground.)
- [x] More than 8 repositories: the extra repositories appear as hamlet houses, selectable from the map and from the roster, with no overlap at 20 and 50 repositories (`tests/test_layout.py` checks 0 to 60 repositories for overlap and bounds; screenshots `docs/screenshots/scenario-many.png` and `scenario-fleet.png`; selection by click was not re-tested).
- [x] Every tooltip names its state in words, says "inferred" for step state and shows the data's age; a test walks the hit regions of a full snapshot. (`tests/test_map_page.py`: the real main.js under Node with a fake browser walks every hit region of ten snapshots; each tip is non-empty and ends with "data N s old"; step tips match `state (queued|running|passed|unknown) (inferred from the run directory)`. The age comes from `Tips.ageNote`.)
- [x] Selection survives a snapshot refresh and clears when the repo disappears. (`test_selection_survives_a_refresh_and_clears_when_the_repo_goes`: selection and panel after a refresh, then after the repo is removed.)
- [x] Buttons are disabled with a stated reason in each of: commands locked, executor dead, state unknown, swarm busy. (`test_buttons_are_disabled_with_a_reason_in_each_case` checks the header and panel buttons and their titles in each case, plus the unknown pause state.)
- [x] The connection badge shows each of its five states and the page recovers from an SSE drop to polling and back. (`test_connection_badge_through_an_sse_drop_and_recovery`: connecting, live, drop shows disconnected and starts polling, a poll shows polling, a failed poll shows disconnected, the stream returning shows live and stops polling; `test_without_event_source_the_page_polls` and `test_demo_badge_and_commands_off` cover the rest. `net.js` now sets "polling" when a poll answers.)
