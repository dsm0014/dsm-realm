# Spec 23 — Living Station

**Status:** DONE (2026-12-10: ambient layer and 8 fps clock, hand-off lane marks and parcels from the snapshot's `global.handoffs` and `repos[].pr`; the swarm must write hand-off audit records for a mark ever to appear)

## Purpose

The realm should feel like a place that is running, not a screenshot. StarNet (androoAGI/starnet, MIT) is the reference: a pixel-art station where agents sit at workstations, hallways are authorised handoff lanes, approvals arrive as cards, finished work lands in an outbox, and the picture is a projection of live state that never asserts what the harness cannot prove. This spec takes the parts that fit the realm and keeps its rules.

Today the frame loop stops whenever nothing is running (`web/js/main.js`, `animating`), so an idle realm is frozen: villagers do not breathe, smoke does not drift, nothing moves between runs. That reads as dead. The fix must not make idle motion mean anything.

## Behavior

**Two kinds of motion, kept apart**
- *State motion* means something: a working pose while a run is real (`running` is an object), the bell swinging for an approval, a quest note changing, an effect when the snapshot changes (spec 09). It keeps the current rules.
- *Ambient motion* is decoration: breathing villagers, drifting smoke, a flickering lamp, birds, reeds moving, water shimmer. It must never change a label, a colour, a position that carries meaning, or any count. A user who sees it must not be able to read a state from it.

**Ambient clock**
- While the tab is visible and motion is not reduced, the page redraws at most 8 frames a second when nothing else is moving, and stops entirely when the tab is hidden.
- With reduced motion, or the Motion toggle off (spec 09), there is no ambient clock. Status pictures stay as they are.
- This replaces "frames only while something moves" for ambient motion only. The budget that counts animation frames in `make perf --frames` must be amended to allow the ambient rate (see the decision below).

**Handoff lanes**
- A road between two village panels may show a small moving mark when, and only when, the audit records a real handoff between those two repositories in the last 2 minutes. No recent handoff, no mark. The mark is labelled in the list view and in the accessible text, so a screen reader hears it too.

**Deliverables**
- A finished run that produced a PR gets a small parcel beside its village for as long as the PR is open. It is removed when the PR closes. It is a link, not decoration: it has a tooltip and a hit region (spec 05).

**Rules**
- Ambient motion is drawn behind every status element (spec 08 decoration rule).
- No ambient motion is a hit region or has a tooltip.
- The page stays under the weight budget (spec 20).

## Decision needed (owner)

Spec 20 says the page stays idle when nothing moves and `make perf --frames` fails above 3 frames in 3 seconds. This spec needs the 8 fps ambient clock, which is about 24 frames in 3 seconds. Either:
- (a) amend spec 20 and the `--frames` limit to 8, and accept a small constant redraw while the tab is visible; or
- (b) keep spec 20 as it is, and make ambient motion happen only when a state change occurs (for example, a smoke puff on each new snapshot).

Decided: option (a). Proposed 2026-12-08 by the session and CONFIRMED by the owner on 2026-12-09. The ambient redraw runs every 125 ms (8 fps) while the tab is visible, not in still or reduced-motion views. The idle-frame check in `tools/perf_check.py` covers only still scenarios and reduced motion, so it is unchanged.

## Acceptance Criteria

- [x] With no run in progress and the tab visible, the picture changes at least twice in 3 seconds (ambient clock running) and the status pictures are identical to the still picture (a pixel comparison of the state elements only). Verified in real Chrome: `python3 tools/perf_check.py --mode ambient` loads the `idle` scenario with `?animate=1`, paints at 25 clock values over 3 s (every 125 ms), the picture differed from the previous one 24 times of 24, and 0 of 37685 state pixels (every hit region except the village panels and the tavern, minus the idle crier's rectangle) differed from the still picture while 20281 other pixels did. The idle villagers (tavern, crier) are poses from spec 09's table and are left out of "state elements". `tests/test_motion.py` checks the ambient layer in Node: nothing at t = 0, a different picture every 125 ms.
- [x] With the tab hidden, no frames are requested: `python3 tools/perf_check.py --mode hidden --seconds 10` (the `make perf --frames` hidden form; headless Chrome cannot hide a tab, so the page's `document.hidden` is defined and `visibilitychange` dispatched): 0 frames in 10 hidden seconds; and `tests/test_motion.py` with a fake document (the 8 fps timer is stopped while hidden, restarted with one redraw on return).
- [x] With reduced motion on, no frames are requested and no ambient motion is drawn: `python3 tools/perf_check.py --frames --seconds 10 --reduced-motion --scenarios sample` requested 0 frames; the page then draws t = 0 and `art.drawAmbient` draws nothing at t = 0 (`tests/test_motion.py`: 0 operations, and a reduced loop requests 0 frames over 10 s). The Motion toggle off does the same (`--mode toggle`).
- [x] A handoff mark appears only for a handoff in the audit within the last 2 minutes, and not for one older (a pure-function test over fixed timestamps: `tests/test_motion.py`, `Living.handoffs` and `activeHandoffs` with `now` 1790000000: 30 s old counts, exactly 120 s counts, 121 s does not, a future one does not, junk records do not, repeats count once; a snapshot left open ages its marks out). The marks come from `global.handoffs`, which `realm/living.py` builds from audit records `{"event": "handoff", "from", "to", "ts"}` between two known repositories (`tests/test_living.py`); they are named in the List view ("Hand-offs (last 2 minutes)"), in the canvas label and in the live-region announcements. No hand-off record is written by the swarm today (it has to start writing them), so on a real swarm no mark is drawn yet.
- [x] A parcel appears only for a run whose PR is open, and has a tooltip and a hit region. `repos[].pr` is built from the audit by `realm/living.py` (`open` only for a well-formed https pull request URL with no later `merge` or `close` record for that number, otherwise `merged`, `closed` or null for unknown; `tests/test_living.py`), and `Village.draw` adds the parcel and its focusable, clickable hit region with the tooltip "Parcel: pull request open (URL)" only for `open` (`tests/test_motion.py`: open gives one region; merged, none, absent, unknown state and an http URL give none). Limit: the audit does not see a PR closed by hand, so "open" means none recorded.
- [x] Ambient motion has no tooltip, no hit region and no label: `art.drawAmbient(ctx, t, w, h)` is given no region maker and draws no text (`tests/test_motion.py`: 0 text calls over 25 clock values), and the whole page's regions are identical at 25 clock values (`perf_check.py --mode ambient`, `regionsSame: true`) and per village over the demo fixtures (`running`, `idle`, `halted`, `living`, `many`).
- [x] The decision above is recorded here, with the choice made (option (a), the 8 fps ambient redraw, confirmed by the owner 2026-12-09; see the Decision section).

## Review

Living-station review, 2026-12-10, by the orchestrating session for the owner: the live cluster at 1400x900 with motion on (scenery, ambient birds and smoke, every status element unchanged) and with reduced motion (nothing moves, scenery off by default). It reads as alive and does not imply state; accepted.
