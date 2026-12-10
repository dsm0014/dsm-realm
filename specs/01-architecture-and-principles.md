# Spec 01 — Architecture and Principles

**Status:** DONE

## Purpose

State what the realm is, how its parts fit together and the rules every other spec relies on, so a change can be checked against them before it is made. The realm is a light, local view of a dsm-shai agent swarm, drawn as a fantasy kingdom of villages (one per repository), plus a small command path.

## Behavior

**Parts**
- **Read side** (`realm/state.py`, the `GET` routes of `realm/server.py`): builds the world snapshot from files and metrics the swarm already publishes (spec 02).
- **Picture** (`web/`: `index.html`, `style.css` and the ES modules under `js/` (entry point `js/main.js`, drawing in `js/art/`)): draws the snapshot on one canvas, with a roster, a details panel and a command log (specs 04, 05, 07 to 11, 13, 14).
- **Write side** (`POST /api/command` in the server and `realm/executor.py` in the Hermes pod): the server writes one command file to a spool; the executor is the only component that acts on the swarm (specs 03, 12, 15).
- **Art pipeline** (`tools/pack_atlas.py`, `art/`, `web/assets/`): turns hand-made sprite sheets into one atlas (spec 06).
- **Deployment** (`Dockerfile`, `integration/dsm-shai/`): the image and the files that go into dsm-shai (spec 17). The cluster side is dsm-shai spec 17.

**Principles** (every spec keeps these)
1. **The picture never asserts state the harness cannot prove.** A missing or unreadable source is `null` or "unknown" in the snapshot and is drawn as fog with a "?"; it is never drawn as zero, idle or healthy.
2. **The server executes nothing.** It reads files and metrics and writes command files. Only `realm/executor.py` runs processes, and only with argument lists built from validated names.
3. **Fail closed.** An unknown verb, an unlisted repo, a stale command, a missing token or an unset allowlist refuses the request and does nothing.
4. **Standard library only** on the server, and browser JavaScript with no build step and no dependencies. The one dependency anywhere is Pillow in `tools/pack_atlas.py`, never at runtime.
5. **No model calls, no image API calls, no network** except the optional read-only Prometheus query.
6. **The app works with no art.** Every sprite has a procedural fallback; a missing atlas changes nothing else (spec 06).
7. **One swarm at a time** across all repositories, until the shared local slot cap is verified (spec 03).
8. **Files stay small enough for a swarm worker to see whole** (spec 19), so the repo can maintain itself through the dsm-shai swarm.
9. **Everything is testable offline** (spec 18).

**Out of scope (decided)**
- Accounts, roles or more than one operator; a single shared token is the model.
- Editing task lists, specs or code from the UI; the only writes are the verbs in spec 03.
- Showing prompts, file contents, secrets or tokens anywhere in the picture.
- Sound.

## Acceptance Criteria

- [x] Every module under `realm/` imports only standard-library modules. Verified 2026-12-06 by parsing the imports of `realm/*.py`.
- [x] Only `realm/executor.py` imports `subprocess`; the server and state builder never start a process. Verified 2026-12-06.
- [x] An unreadable source yields `null` or "unknown", never a default value (`test_unknown_when_nothing_published`, `test_prometheus_down_is_unknown_not_error`).
- [x] The server writes only a command file and answers 202 (`test_writes_spool_file_only`).
- [x] Commands are refused without a token or with an unset allowlist (`test_disabled_without_token`, `test_empty_allowlist_fails_closed`).
- [x] The image runs as a non-root user and installs nothing (`Dockerfile`: no `pip install`, `USER 10001`).

**Tracked elsewhere:** the check that fails the build on a third-party import is in spec 18.
