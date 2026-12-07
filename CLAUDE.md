# CLAUDE.md

`dsm-realm` is a light, local view of a dsm-shai agent swarm, drawn as a fantasy kingdom of villages (one per repository), with a small command path. The server and executor are Python standard library only; the picture is browser JavaScript with no build step. The cluster side lives in `dsm0014/dsm-shai` (its spec 17).

## Principles (specs/01-architecture-and-principles.md)

- The picture never asserts state the harness cannot prove: unknown is `null` and drawn as fog with a "?".
- The server executes nothing; only `realm/executor.py` runs processes, with argument lists built from validated names. Fail closed.
- Python standard library only on the server; the one dependency anywhere is Pillow in `tools/pack_atlas.py`, never at runtime.
- No model calls, no image API calls, no network except the optional Prometheus query.
- The app works with no art: every sprite has a procedural fallback.
- Keep every file under `web/` and `realm/` at most 24000 characters, so a swarm worker can see it whole.

## Conventions

- Specs live in `specs/`, numbered `NN-<slug>.md`, with `**Status:**` (TODO, IN PROGRESS, DONE or BLOCKED), Purpose, Behavior and Acceptance Criteria (checkboxes; `[x]` only when verified, with how). Update `specs/00-index.md` with each spec; `tools/check_specs.py` (run by `make test`) fails on an index mismatch, a DONE spec with an unchecked box, or a reference to a missing spec.
- Specs are authored with `/new-spec` (claude-specter) and implemented with `/do-spec`.
- The task list is `.specter/tasklist.md`: only work still to do. `[swarm]` tasks name exactly one file in backticks (every backticked path becomes an allowed path for the swarm); `[needs-owner]` tasks are not for the swarm. The dsm-shai repo maintainer reviews and merges swarm pull requests after running `make test`.
- `realm/executor.py` has a copy in `integration/dsm-shai/deploy/hermes/jobs/realm/` (a test enforces it) and one in dsm-shai that a reviewed pull request there updates; re-copy after every executor change.
- `make test` is the offline suite (Python unittest and Node smoke tests; no network, no browser, no Pillow). `make check` is the syntax check.
- Sprite sheets are hand-made (ChatGPT) from `art/PROMPTS.md`, kept outside the repo, and packed with `python3 tools/pack_atlas.py --sheets DIR`.
- Diagrams in docs are mermaid blocks; no ASCII boxes.
