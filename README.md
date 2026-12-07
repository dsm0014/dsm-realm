# dsm-realm

A light, local view of a [dsm-shai](https://github.com/dsm0014/dsm-shai) agent swarm, drawn as a fantasy kingdom of people
doing chores: farmers tend the fields (local `chat` steps), a cook stirs the pot (Haiku merge), a fisherman casts for research,
a town crier rings for the maintainer. **One village per repo**; the mill (Ollama) and granary (Haiku daily cap) are shared.

Rule borrowed from StarNet: **the picture never asserts state the harness cannot prove.** Unknown means fog, not a guess.
Art is placeholder (procedural shapes behind a single `art` object in `web/`), so real sprites can drop in later.

- Python standard library only, no build step, ~100 lines of server. No model calls, no GPU.
- Read side: swarm audit, run dirs, flag files, optional Prometheus. See [`docs/contract.md`](docs/contract.md).
- Write side: the browser can only drop a command file in a spool. A small executor inside the Hermes pod validates it
  (fixed verbs, both repo allowlists, confirm for Haiku spending, one swarm at a time) and runs the same scripts as `make swarm-*`.

```
make demo     # fake swarm + the real executor; open http://127.0.0.1:8080/ , token "demo"
make test     # 40+ offline tests
```

Specs: [`specs/00-index.md`](specs/00-index.md) (21 specs; the status of each and what is left). Open work: [`.specter/tasklist.md`](.specter/tasklist.md) (artwork generation first).

Layout: `realm/` (server, state builder, executor, demo) · `web/` (UI) · `tests/` · `integration/dsm-shai/` (spec 17, manifests and the
executor patch for the dsm-shai repo) · `docs/contract.md`.

## Screenshots

With the hand-made sprites (2026-12-06; `make demo`, then open `http://127.0.0.1:8080/?demo=1` for the scenario with running quests):

![The map in demo mode: a village with running quests, the mill and the granary in the middle](docs/screenshots/demo-full.png)

![A running village: fields, cauldrons with cooks, a pond with a fisherman, the town crier and the status scrolls](docs/screenshots/demo-running-village.png)

![The live view with nothing running: taverns with resting villagers](docs/screenshots/live-idle.png)

## Honest limits

- Step "running" is **inferred** from the run dir (plan exists, no `.out` yet, dependencies passed, capped at the slot limits);
  the swarm does not publish live step state. Runs started outside the realm map to a repo only through the run-id convention
  or the audit entry that appears when they finish; otherwise they show under `unassigned`.
- `stop` can only see swarm processes if the Hermes pod sets `shareProcessNamespace: true`.
- Maintainer suspend/resume is not wired (needs the Kubernetes API); use `make maint-suspend`.
- Whether two concurrent swarms share the 2-slot local cap is unverified, so the executor allows one swarm at a time across repos.
