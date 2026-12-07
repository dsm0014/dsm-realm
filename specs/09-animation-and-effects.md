# Spec 09 — Animation and Effects

**Status:** IN PROGRESS (event effects built 2026-12-06 in `web/effects.js`; frame cycling, reduced motion for the frame loop and the idle rules exist; open: the Motion toggle, the table-driven animation test, the walking villagers, and checks of a hidden tab)

## Purpose

Say which things move, when, how fast, and what the picture does when the user asks for no motion, the tab is hidden or the realm is halted, so motion carries information and never costs the page.

## Behavior

**Clock**
- One clock drives all animation: the `t` the frame loop passes down (milliseconds). Every animated draw derives its frame from `t` with the same helper (`tick(t, frames, ms)`); `t = 0` or unset is the still frame. Nothing animates from its own timer.

**State to animation**

| Element | Animates when | Frames and rate |
|---|---|---|
| Farmer | its field's step is running | `farmer_work`, 4 frames at 140 ms |
| Cook | its cauldron's step is running | `cook_stir`, 4 at 130 ms; `cookpot_running` 3 at 170 ms |
| Fisherman | its pond's step is running | `fisher_reel`, 2 at 450 ms; `pond` 2 at 900 ms |
| Town crier | a maintainer pass is running | `crier_ring`, 4 at 160 ms; otherwise `crier_idle` at 500 ms |
| Mill wheel | any local slot is in use | `mill_wheel`, 4 frames, one turn per cycle of the wheel angle |
| Resting villagers | the realm is idle | `rester_drink` 2 at 900 ms; `rester_sit` when halted |
| Chimney smoke | a village is running | `smoke`, 4 frames |
| Note on the board | its step is running | `run_glow` ring pulsing under it |

**Event effects** (played once, about 600 ms, when the snapshot changes)
- A step turns `passed`: `sparkle` at its element. A run ends `failed` or `capped`: `fail_puff` at the village. The realm becomes halted: `bell_waves` repeat for 5 seconds. A village is selected: `select_ring` stays under it.
- Effects need the previous snapshot; the first snapshot after load plays none. At most 8 effects play at once; more are dropped, oldest first.

**When nothing moves**
- A halted realm (paused or a kill switch) draws still frames and plays no effects, except the bell.
- A hidden tab stops the loop (`document.hidden`) and resumes with one redraw.
- `prefers-reduced-motion: reduce` draws still frames, plays no effects and replaces the pulsing ring with a static ring. A header toggle "Motion" overrides the preference for the session.
- Demo mode animates as the live view does.

**Optional (not required by this spec)**
- Villagers walking between the tavern and a station when a step starts, using `guard_walk` as the pattern. If added it must not move a hit region.

## Acceptance Criteria

- [ ] Every animation in the table is driven by `tick` from the frame clock; a test asserts the sprite id and frame for a fixed `t`.
- [x] A step turning `passed` between two snapshots plays `sparkle` once; the first snapshot plays nothing; more than 8 effects are capped (`tests/test_effects.py`: at most 3 sparkles per village per snapshot, a step that was not in the previous snapshot plays none, the oldest of more than 8 are dropped, each effect ends after 600 ms; a run ending `failed` or `capped` plays `fail_puff`, ending `ok` a sparkle; `docs/screenshots/effects.png` shows one of each from `?fx=1`; seen live only in that fixed-phase view, not through a real changing snapshot).
- [x] A halted realm draws still frames and plays only the bell (the bell rings when the realm becomes halted and every other effect is suppressed in that snapshot and while halted: `test_the_bell_rings_once_when_the_realm_becomes_halted_and_nothing_else_plays_then`; the frame loop requests 0 frames while halted, measured with `make perf` tooling).
- [ ] A hidden tab runs no frames and resumes with one redraw.
- [ ] With reduced motion on, nothing moves and no effect plays; the toggle overrides it. Done in part: with Chrome forced to reduced motion the animated demo requests 0 frames, and the page adds no effect then (`reduced` in `web/app.js`); not tested: that no effect plays (no test drives the page's snapshot handler with that setting), and the Motion toggle does not exist.
- [ ] No animation changes a hit region or the layout.
