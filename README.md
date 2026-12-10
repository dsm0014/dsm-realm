# dsm-realm

A light, local view of a [dsm-shai](https://github.com/dsm0014/dsm-shai) agent swarm, drawn as a fantasy kingdom of people
doing chores: farmers tend the fields (local `chat` steps), a cook stirs the pot (Haiku merge), a fisherman casts for research,
a town crier rings for the maintainer. **One village per repo**; the mill (Ollama) and granary (Haiku daily cap) are shared.

Rule borrowed from StarNet: **the picture never asserts state the harness cannot prove.** Unknown means fog, not a guess.
Art: the owner's sprite sheets, packed into one atlas by `tools/pack_atlas.py`; every sprite has a procedural fallback, so the page also works with no art.

- Python standard library only, no build step, ~100 lines of server. No model calls, no GPU.
- Read side: swarm audit, run dirs, flag files, optional Prometheus. See [`docs/contract.md`](docs/contract.md).
- Write side: the browser can only drop a command file in a spool. A small executor inside the Hermes pod validates it
  (fixed verbs, both repo allowlists, confirm for Haiku spending, one swarm at a time) and runs the same scripts as `make swarm-*`.

```
make demo          # fake swarm + the real executor; open http://127.0.0.1:8080/ , token "demo"
make demo SCENARIO=halted   # or running, kill-switch: start in that state
make test          # offline tests (Python and Node; no browser, no network)
make check         # syntax, repo rules, sprite ids, contrast
make screenshots   # render demo scenarios to docs/screenshots (needs Chrome)
make visual        # compare scenarios at three sizes with tests/visual/baseline (needs Chrome)
make layout        # no horizontal scroll, 44 px touch targets, measured in real Chrome
make a11y          # axe-style accessibility audit of four page states, in real Chrome
make perf          # draw time against the budget, and idle animation frames (--frames); needs Chrome
make smoke         # build the image, start it, check health and the page (needs Docker; run before every release)
```

Specs: [`specs/00-index.md`](specs/00-index.md) (23 specs, all DONE). Open work: [`.specter/tasklist.md`](.specter/tasklist.md) .

Layout: `realm/` (server, state builder, executor, demo) · `web/` (UI) · `tests/` · `integration/dsm-shai/` (spec 17, manifests and the
executor patch for the dsm-shai repo) · `docs/contract.md`.

## Demo scenarios

`http://127.0.0.1:8080/?demo=1&scenario=NAME` shows a fixed, still, deterministic world with no server data and commands off
(`?demo=1` alone is the animated sample). Names: `idle`, `running`, `halted`, `kill-switch`, `executor-offline`, `unknown`
(every source missing, everything fogged), `many` (20 repositories), `fleet` (50), `failures`, `long-names`. Extra parameters for
looking at one thing: `select=demo/alpha` (open its panel), `view=list` (the List view), `zoom=2.5&zx=500&zy=150`, `focus=1`
(the keyboard focus ring). `make screenshots` renders `unknown`, `halted`, `many` and `fleet`; `tools/screenshots.py --help` has the rest.

## Screenshots

All taken from the local demo (2026-12-06), not from the cluster: the realm is not deployed there yet.

![A running village: fields, cauldrons with cooks, a pond, the town crier and scrolls; the river as mist because its level is unknown](docs/screenshots/scenario-running.png)

![Nothing running: notice boards, taverns and props](docs/screenshots/scenario-idle.png)

![Twenty repositories: eight villages on a ring and twelve hamlet houses](docs/screenshots/scenario-many.png)

![The executor is offline: a badge and a note say why things are fogged](docs/screenshots/scenario-executor-offline.png)

![The realm is halted: curfew banner, villagers sitting still](docs/screenshots/scenario-halted.png)

![Every source missing: fog with a question mark](docs/screenshots/scenario-unknown.png)

![The List view, the text equivalent of the map](docs/screenshots/list-view.png)

![The keyboard focus ring on the first village](docs/screenshots/keyboard-focus.png)

## Honest limits

- Step "running" is **inferred** from the run dir (plan exists, no `.out` yet, dependencies passed, capped at the slot limits);
  the swarm does not publish live step state. Runs started outside the realm map to a repo only through the run-id convention
  or the audit entry that appears when they finish; otherwise they show under `unassigned`.
- `stop` can only see swarm processes if the Hermes pod sets `shareProcessNamespace: true`.
- The realm never changes the maintainer (spec 12): suspend and resume are always refused; use `make maint-suspend` and `make maint-resume` in dsm-shai.
- Whether two concurrent swarms share the 2-slot local cap is unverified, so the executor allows one swarm at a time across repos.
- The live page ignores `?select`, `?plan` and `?replay`; they work only in demo mode.
- Hand-off lane marks need audit records with the event handoff, which the swarm does not write yet, so live pages show none; the demo shows one.
- Parcels (open pull requests) are inferred from the audit, which records no merge or close, so the tooltip says inferred and a pull request closed by hand is not seen.
- Only Chrome on the owner's machine is supported and checked.
