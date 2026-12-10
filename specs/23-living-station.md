# Spec 23 — Living Station

**Status:** TODO

## Purpose

The realm should feel like a place that is running, not a screenshot. StarNet (androoAGI/starnet, MIT) is the reference: a pixel-art station where agents sit at workstations, hallways are authorised handoff lanes, approvals arrive as cards, finished work lands in an outbox, and the picture is a projection of live state that never asserts what the harness cannot prove. This spec takes the parts that fit the realm and keeps its rules.

Today the frame loop stops whenever nothing is running (`web/app.js`, `animating`), so an idle realm is frozen: villagers do not breathe, smoke does not drift, nothing moves between runs. That reads as dead. The fix must not make idle motion mean anything.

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

- [ ] With no run in progress and the tab visible, the picture changes at least twice in 3 seconds (ambient clock running) and the status pictures are identical to the still picture (a pixel comparison of the state elements only).
- [ ] With the tab hidden, no frames are requested (`make perf --frames` in its hidden form).
- [ ] With reduced motion on, no frames are requested and no ambient motion is drawn.
- [ ] A handoff mark appears only for a handoff in the audit within the last 2 minutes, and not for one older (a pure-function test over fixed timestamps).
- [ ] A parcel appears only for a run whose PR is open, and has a tooltip and a hit region.
- [ ] Ambient motion has no tooltip, no hit region and no label (a layout test over the demo scenario).
- [x] The decision above is recorded here, with the choice made (option (a), the 8 fps ambient redraw, confirmed by the owner 2026-12-09; see the Decision section).
