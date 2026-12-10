# Spec 21 — Demo Mode and Fixtures

**Status:** DONE (named scenarios, JSON fixtures checked against the real state builder, spool-built agreement for five scenarios, server demo scenarios, deterministic renders; verified 2026-12-07)

## Purpose

Make the realm showable and testable without a cluster: a fake swarm for the server, sample worlds for the browser, and named, deterministic scenarios that screenshots, visual tests and the accessibility checks all use.

## Behavior

**Two demos**
- **Server demo**: `make demo` runs the real server and the real executor against a fake swarm in a temporary spool (`realm/demo.py`) at `http://127.0.0.1:8080/`, token `demo`. Commands really go through the spool and executor, so the command path can be tried end to end.
- **Client demo**: `?demo=1` runs sample worlds in the browser with no server data and commands off, badge "demo". It is the source of the screenshots in `docs/screenshots/`.

**Scenarios** (`?demo=1&scenario=<name>`; default `running`)

| Name | Shows |
|---|---|
| `idle` | three villages, nothing running, scrolls of past runs |
| `running` | one village mid-run (fields, cauldrons, pond, board), one idle, one closed |
| `halted` | the realm paused: dimmed map, bell, villagers sitting still |
| `kill-switch` | a Haiku kill switch set with its reason listed |
| `executor-offline` | the heartbeat stale: the badge and disabled buttons |
| `unknown` | every source missing: everything fogged with "?" |
| `many` | 20 repositories: 8 on the ring and 12 hamlet houses |
| `fleet` | 50 repositories |
| `failures` | failed, capped and skipped runs, a refused command |
| `long-names` | very long repository and step names |
| `living` | idle villages with a hand-off 30 seconds old (and one 10 minutes old, drawn as nothing) and a parcel for an open pull request (spec 23) |

- Scenarios are deterministic: fixed timestamps, no random numbers, so two renders are identical. Time-dependent drawing uses the scenario's clock.
- The server demo seeds the same worlds into its spool, so a scenario can be reproduced against the real server.
- Each scenario is also a JSON fixture under `tests/fixtures/` used by the state, contract and Node tests (spec 18).

**Rules**
- Demo data is clearly labelled: a "demo" badge and the line "Demo mode: the map is sample data and commands are off".
- A scenario never contains a real repository name or token.

## Acceptance Criteria

- [x] `make demo` starts and serves the page, and the client demo renders a running scenario (screenshots 2026-12-06).
- [x] The ten named scenarios exist and render (an eleventh, `living`, and a twelfth, `unassigned`, were added later: runs with no repository, shown only in the List view, roster and panel); `?scenario=` selects one (`web/scenarios.js`; `tests/test_scenarios.py`; screenshots 2026-12-06 of unknown, halted, many and fleet in `docs/screenshots/scenario-*.png`; the other six were rendered and looked at but are not committed; `?still=1` freezes animation, and a named scenario is still by default).
- [x] Two renders of any scenario are pixel-identical (visual test). `make visual` renders running, halted, unknown and many at three sizes and a second run matches; on 2026-12-07 all ten scenarios were rendered twice with `tools/screenshots.py` (eight at 1400 x 900, `failures` and `long-names` at 1400 x 900 and 2x) and `tools/pngdiff.py --tolerance 0` reported identical for every pair. The one-pixel-row difference seen earlier did not recur (it came from a page that had not finished loading; `visual.py` re-renders once).
- [x] Every scenario has a JSON fixture under `tests/fixtures/` that builds through the real state builder (state test). Done in part: all ten scenarios are exported by `tools/export_fixtures.py` to `tests/fixtures/*.json`, `tests/test_fixtures.py` fails when a fixture is stale, orphaned or uses a field not documented in `docs/contract.md`, and checks for real names and tokens; `tests/test_fixture_shapes.py` builds a snapshot with the real `realm.state` from a spool with a run in progress and fails if it emits a field no fixture shows (it found `running.dry_run` missing from the sample world: fixed); `tests/test_spool_scenarios.py` writes a spool (catalog, audit log, run directory, switch files) for idle, running, halted, kill-switch and failures from the fixtures and reads it back through `realm.state`: the switches, running tasks, step states and recent statuses agree (a step the fixture shows as unknown is skipped, the builder cannot produce fog). The other five scenarios (executor-offline, unknown, many, fleet, long-names) rely on states a spool cannot express or on size, and are covered by the field-shape test only.
- [x] The server demo can reproduce `running`, `halted` and `kill-switch` (`python3 -m realm demo PORT --scenario NAME`, `make demo SCENARIO=NAME`; `halted` writes the ESTOP file, `kill-switch` disables Haiku, `running` queues a confirmed run that the real executor starts; `tests/test_demo_scenarios.py` reads halted and kill-switch back through `realm.state`, and I checked `running` live: the snapshot showed `swarm-example` with 7 steps).
- [x] The README names the scenarios and `make screenshots` renders them (README, section Demo scenarios; `make screenshots` renders four by default, `tools/screenshots.py --scenarios` any).
