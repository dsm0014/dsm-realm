# Task List: Remaining Work

**As of 2026-12-06.** Only work still to do. Legend: `[ ]` not started, `[~]` started. Remove an item when it is done. Sizes: S under an hour, M a session, L several sessions or needs you.

Markers: `[swarm]` = queued for the dsm-shai Hermes swarm (small, one named file, backticked; the repo maintainer reviews and merges what it opens); `[needs-owner]` = not for the swarm (needs your machine, a login, a decision, or a file too large for a worker). Unmarked items wait until someone marks them. The swarm takes the first `[swarm]` task in file order, one pull request at a time; only the file a task creates or edits goes in backticks, because every backticked path becomes an allowed path.

Work still to do. Artwork (section A) is generated on the owner's ChatGPT subscription through
OpenAI's Codex CLI, with no API key and no API billing (dsm-shai spec 18, `.specter/tasklist.md` section 0c). The generator runs on the
owner's machine, where Codex is logged in; nothing in the cluster is needed for it. Tasks marked **offline** can be built and tested
without any login.

Rules for generated art: the app keeps working with no art at all (procedural placeholders in `web/art.js` stay as the fallback);
CI and tests never call the image API; generated files are committed, never regenerated implicitly; every asset records how it
was made.

## A. Artwork generation (ChatGPT subscription through the Codex CLI)

Constraints found in research: only the `codex` CLI itself is used (tools that call the ChatGPT backend directly are unofficial and are
out); the Free plan does not support Codex image generation; image limits are an allowance, not a published number; reports disagree on
whether headless `codex exec` writes a real image file; OpenAI recommends API keys for CI, so this never runs in CI. The image model name is
not fixed here: check the installed CLI.

- [ ] [needs-owner] **Spike (S, needs you):** on your machine run `codex login`, confirm `codex login status` shows ChatGPT sign-in, and have `codex exec` write one
  small image into a scratch directory. Record in `art/SPIKE.md`: CLI version, whether a real PNG is written headlessly and its path, how
  to pin the model, how long one image takes, what it consumed, any limit message. If headless output does not work, the generator falls back to
  a guided manual step (below). Everything else in this section depends on this result.
- [ ] [needs-owner] **Style bible (S):** create the new file `art/STYLE.md` with the fixed look every prompt shares: top-down three-quarter view, one palette of
  about 24 colours, outline weight, light direction, tile size (proposed 32 px), villager height (proposed 24 px), warm
  fantasy-village mood, no text in images. Include the do-not list (no wizards, no castles, no real people or existing characters).
- [ ] [needs-owner] **Asset manifest (S, offline):** create the new file `art/manifest.json` as valid JSON listing every asset: `id`, `kind` (tile, villager, prop, icon), `frames`,
  `size`, `prompt` (the part after the shared style prefix), `transparent` (bool), `status` (todo, generated, approved).
  First set, matching the procedural placeholders in the web UI: villagers (farmer, cook, fisherman, town crier, guard, scribe, blacksmith, idle
  at tavern) with work and idle frames; field states (bare, growing, golden, blight); pond, cookpot, quest board, inn, house, mill,
  granary, river, gate and portcullis, curfew bell, scroll icons (ok, failed, capped, skipped), sealed letter.
- [ ] [swarm] **Art pipeline overview (S, offline):** create the new file `docs/art-pipeline.md`: one page, a single mermaid flowchart (no ASCII boxes) of the pipeline spike, style bible, manifest, generator, post-processing, contact sheet and approval, atlas and loader, with one sentence per stage on its input and output and the rule that the app works with no art. State that CI and tests never call the image API and that generated files are committed, never regenerated implicitly.
- [ ] [swarm] **Art folder README (S, offline):** create the new file `art/README.md` describing the folder layout (STYLE.md, manifest.json, provenance.jsonl, the raw images folder, the contact sheet), the rules that generated files are committed and never regenerated implicitly, that CI and tests never call the image API, and that the licence for the art is separate from the MIT code licence and is written here as "to be decided by the owner". Do not state a licence.
- [ ] [swarm] **Development guide (S, offline):** create the new file `docs/development.md`: how to run the tests (`make test`) and the playground (`make demo`, token demo), the layout (realm, web, tests, integration, docs), and the rules: Python standard library only, no build step, no model calls, the picture never asserts state the harness cannot prove (unknown means fog), the app works with no art, and new behaviour needs an offline test. Relative links only, to files that exist.
- [ ] [needs-owner] **Generator tool (M, offline):** `tools/genart.py`, standard library only. A backend interface with one implementation, `codex`:
  it runs `codex exec` as a subprocess (argument list, never a shell string) in a scratch directory with the narrowest sandbox that works,
  a prompt built from the style prefix plus the asset prompt, a per-image timeout, and collects the resulting PNG into `art/raw/<id>.png`.
  Records a line per image in `art/provenance.jsonl` (id, prompt, CLI version, date, size, sha256). Modes: `--dry-run` (print the prompts and
  the image count, call nothing), `--only <id>`, `--max-images N` (the cap, because the plan allowance is the only limit), pacing between
  images, and stop-and-resume: on a limit or auth message it stops cleanly, leaves the manifest status untouched, and says when to retry.
  Skip existing files unless `--force`. Refuses to run when it detects API-key auth, so it can never bill the API by accident.
- [ ] [needs-owner] **Fake `codex` and tests (S, offline):** a stub `codex` script on `PATH` that writes a fixed PNG; tests for prompt building, dry run
  makes no subprocess call, the image cap, skip-existing, stop-and-resume on a simulated limit, a malformed or missing output leaves no partial
  file, and the API-key-auth refusal.
- [ ] [needs-owner] **Manual fallback (S, only if the spike shows headless output fails):** `tools/genart.py --print-prompts` writes a numbered prompt list;
  you generate in the ChatGPT app and drop the files into `art/raw/`; `tools/import.py` renames them by id and records provenance.
- [ ] [needs-owner] **Post-processing (M):** `tools/prep.py` turns raw images into game-ready sprites: crop to content, remove the background to
  transparency, downscale with nearest-neighbour to the tile size, quantise to the shared palette. Needs Pillow; keep it a tool
  dependency only, the server and web UI stay dependency-free. Write results to `web/assets/`.
- [ ] [needs-owner] **Sprite sheets and loader (M, offline):** pack approved assets into one atlas PNG plus `web/assets/atlas.json`, and add an
  atlas loader to `web/art.js` so each `art.draw*` uses the sprite when present and falls back to the procedural drawing when not.
  Test with a handful of hand-made fixture sprites. Total asset size budget: 1 MB.
- [ ] **Contact sheet and approval (S):** `tools/sheet.py` builds `art/contact-sheet.html` showing every generated asset next to its
  prompt, with its status; approving means setting `status: approved` in the manifest. Only approved assets are packed.
- [ ] [needs-owner] **First batch (S, needs you, after the spike and the generator):** dry run, then the villager set first (consistency across the set
  is the main risk), review the contact sheet, adjust the style bible, then the rest in small batches under the allowance.
- [ ] **Consistency fixes (M):** if villagers drift in style between images, add a short fixed character description per
  villager to the manifest and generate each as one sheet of all its frames in a single image, then slice it, rather than one image per frame.
- [ ] **Provenance and rights (S):** a short `art/README.md` stating how the art was made (OpenAI image model through the owner's
  ChatGPT subscription), where prompts and dates are recorded, and the licence for the art (kept separate from the MIT code licence). Check
  OpenAI's current terms on commercial use and attribution before publishing the repo's art.
- [ ] **Animation (S):** two to four frames per working villager, driven by the existing animation clock; keep idle villagers static.

## B. App

- [ ] [needs-owner] **Wire to the live swarm (needs dsm-shai spec 17 rollout):** the realm cannot be run against real state until the dsm-shai
  rollout tasks (image, token secret, Prometheus allow rule, executor patch) are done. Then run the live checks in spec 17.
- [ ] [needs-owner] **Dry-run plan on the quest board (S):** show the plan from a `plan` command as ghosted steps on the village's board before
  any real run.
- [ ] [needs-owner] **Map readability on phones (S):** larger sprites at 390 px, pinch zoom, and a tap target for each village.
- [ ] [needs-owner] **History scrubber (M):** replay a past run from `runs/<id>/` and the audit.
- [ ] [needs-owner] **Maintainer suspend and resume (M):** needs the Kubernetes API, so it needs a separate design decision on credentials first.
- [ ] [needs-owner] **Browser coverage (S):** check Firefox and Safari; so far only Chrome was tried.
- [ ] [needs-owner] **Frontend size (S):** `web/app.js` is about 750 lines; split it if it keeps growing.
