# Spec 09 — Animation and Effects

**Status:** DONE (event effects 2026-12-06; the Motion toggle, the table test, the hidden-tab loop and the checks of both 2026-12-10)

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
| Town crier | a maintainer pass is running (`Maint.of(rep)` is true: the server reports the pass lock held, `maintainer.pass_running`, or a `maint-run` command is running; null is unknown and does not ring; spec 05) | `crier_ring`, 4 at 160 ms; otherwise `crier_idle` at 500 ms |
| Mill wheel | any local slot is in use | `mill_wheel`, 4 frames, one turn per cycle of the wheel angle |
| Resting villagers | the realm is idle | `rester_drink` 2 at 900 ms; `rester_sit` when halted (a halted realm draws the still frame) |
| Chimney smoke | a village is running | `smoke`, 4 frames (drawn with the tavern chimney by spec 07, owner decision 2026-12-09; not in this spec's tests) |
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

- [x] Every animation in the table is driven by `tick` from the frame clock; a test asserts the sprite id and frame for a fixed `t` (`tests/test_motion.py`, Node with a recording atlas: farmer 700 ms gives `farmer_work` frame 1; cook 681 ms gives `cook_stir` 1 and `cookpot_running` 1; fisher 2250 ms gives `fisher_reel` 1 and `pond` 0; crier 960 ms `crier_ring` 2, 1500 ms `crier_idle` 1, still `crier_idle` 0; rester 2700 ms `rester_drink` 1; the wheel angle from `wheelAngle` gives `mill_wheel` frame 2 at half a turn; `run_glow` alpha follows the clock and is steady at t = 0). The crier now rings only while `maintainer.running === true` (not in the snapshot yet), so it idles; this changed the village baselines. The chimney smoke row is drawn by spec 07 (2026-12-10): `drawTavern` draws `smoke` on the tavern roof with the frame from the paint clock, so it is still under reduced motion, the Motion toggle off and a halted realm (the tavern is only drawn for an idle or halted village).
- [x] A step turning `passed` between two snapshots plays `sparkle` once; the first snapshot plays nothing; more than 8 effects are capped (`tests/test_effects.py`: at most 3 sparkles per village per snapshot, a step that was not in the previous snapshot plays none, the oldest of more than 8 are dropped, each effect ends after 600 ms; a run ending `failed` or `capped` plays `fail_puff`, ending `ok` a sparkle; `docs/screenshots/effects.png` shows one of each from `?fx=1`; seen live only in that fixed-phase view, not through a real changing snapshot).
- [x] A halted realm draws still frames and plays only the bell (the bell rings when the realm becomes halted and every other effect is suppressed in that snapshot and while halted: `test_the_bell_rings_once_when_the_realm_becomes_halted_and_nothing_else_plays_then`; the frame loop requests 0 frames while halted, measured with `make perf` tooling; `tests/test_motion.py` also asserts the loop and its ambient clock request none for a halted realm).
- [x] A hidden tab runs no frames and resumes with one redraw. Headless Chrome cannot hide a tab, so the page is told it is hidden: `tests/test_motion.py` runs `web/js/loop.js` in Node with a fake document (ten seconds hidden: 0 frame requests and the ambient timer stopped; a pending frame is cancelled; a frame that fires after hiding draws nothing; back: exactly one redraw and the timer restarts), and `python3 tools/perf_check.py --mode hidden --seconds 10` does it in real Chrome by defining `document.hidden` and dispatching `visibilitychange` in the page (2026-12-10: 62 frames in the visible second, 0 over 10 hidden seconds, a synchronous redraw on return).
- [x] With reduced motion on, nothing moves and no effect plays; the toggle overrides it. The header button "Motion: on/off" (`#btn-motion`, `aria-pressed`, `web/js/motion.js`) overrides the system preference for the session. Verified in real Chrome with `python3 tools/perf_check.py --mode toggle --reduced-motion` (a snapshot change plays 0 effects; after the toggle a change plays 1 and the page requests 122 frames in 2 s) and without the flag (a change plays an effect; after the toggle off a change plays no new effect and the page requests 0 frames); `--frames --reduced-motion` requests 0 frames over 10 seconds. `tests/test_motion.py` covers the override logic and that a reduced loop requests no frame.
- [x] No animation changes a hit region or the layout (`tests/test_motion.py` draws every village of the `running`, `idle`, `halted`, `living` and `many` fixtures with the atlas and without it at t = 0 and at three other clock values and asserts the regions, tooltips and click flags are identical; `perf_check.py --mode ambient` asserts the whole page's regions are identical across 25 clock values in Chrome).
