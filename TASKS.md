# Tasks

Work still to do. Remove an item when it is done. The artwork tasks (section A) need the `art` image alias in LiteLLM from
dsm-shai spec 18 (`.specter/tasklist.md`, section 0c); tasks marked **offline** can be built and tested before that exists.

Rules for generated art: the app keeps working with no art at all (procedural placeholders in `web/art.js` stay as the fallback);
CI and tests never call the image API; generated files are committed, never regenerated implicitly; every asset records how it
was made.

## A. Artwork generation (OpenAI image model through LiteLLM)

- [ ] **Style bible (S):** `art/STYLE.md` with the fixed look every prompt shares: top-down three-quarter view, one palette of
  about 24 colours, outline weight, light direction, tile size (proposed 32 px), villager height (proposed 24 px), warm
  fantasy-village mood, no text in images. Include the do-not list (no wizards, no castles, no real people or existing characters).
- [ ] **Asset manifest (S, offline):** `art/manifest.json` listing every asset: `id`, `kind` (tile, villager, prop, icon), `frames`,
  `size`, `prompt` (the part after the shared style prefix), `transparent` (bool), `status` (todo, generated, approved).
  First set, matching the `art` object in `web/art.js`: villagers (farmer, cook, fisherman, town crier, guard, scribe, blacksmith, idle
  at tavern) with work and idle frames; field states (bare, growing, golden, blight); pond, cookpot, quest board, inn, house, mill,
  granary, river, gate and portcullis, curfew bell, scroll icons (ok, failed, capped, skipped), sealed letter.
- [ ] **Generator tool (M, offline):** `tools/genart.py`, standard library only: reads the manifest, builds each prompt from the
  style prefix plus the asset prompt, calls `POST $LITELLM_URL/v1/images/generations` with the model alias `art` and the key in
  `REALM_ART_KEY` (never a flag, never logged), writes the decoded PNG to `art/raw/<id>.png`, and records a provenance line in
  `art/provenance.jsonl` (id, prompt, model alias, date, size, sha256). Modes: `--dry-run` (print prompts and the cost estimate,
  call nothing), `--only <id>`, `--max-images N`, and a hard `--budget` that refuses to start when the estimate exceeds it. Skip any asset
  that already has a file unless `--force`.
- [ ] **Fake server and tests (S, offline):** a tiny local server returning a small fixed PNG, tests for prompt building, dry run
  makes no request, budget refusal, skip-existing, key never appears in output or files, and a failed or malformed response leaves no partial file.
- [ ] **Post-processing (M):** `tools/prep.py` turns raw images into game-ready sprites: crop to content, remove the background to
  transparency, downscale with nearest-neighbour to the tile size, quantise to the shared palette. Needs Pillow; keep it a tool
  dependency only, the server and web UI stay dependency-free. Write results to `web/assets/`.
- [ ] **Sprite sheets and loader (M, offline):** pack approved assets into one atlas PNG plus `web/assets/atlas.json`, and add an
  atlas loader to `web/art.js` so each `art.draw*` uses the sprite when present and falls back to the procedural drawing when not.
  Test with a handful of hand-made fixture sprites. Total asset size budget: 1 MB.
- [ ] **Contact sheet and approval (S):** `tools/sheet.py` builds `art/contact-sheet.html` showing every generated asset next to its
  prompt, with its status; approving means setting `status: approved` in the manifest. Only approved assets are packed.
- [ ] **First batch (S, needs you, after spec 18 is live):** run the dry run, check the estimate, generate the villager set first
  (consistency across the set is the main risk), review the contact sheet, adjust the style bible, then the rest. Keep the
  per-batch `--budget` small until the style is settled.
- [ ] **Consistency fixes (M):** if villagers drift in style between images, add a short fixed character description per
  villager to the manifest and generate each as a full sheet of all its frames in one image, then slice it, rather than one image per frame.
- [ ] **Provenance and rights (S):** a short `art/README.md` stating how the art was made (image model through the owner's API
  account), where prompts and dates are recorded, and the licence for the art (kept separate from the MIT code licence). Check
  OpenAI's current terms on commercial use and attribution before publishing the repo's art.
- [ ] **Animation (S):** two to four frames per working villager, driven by the existing animation clock; keep idle villagers static.

## B. App

- [ ] **Wire to the live swarm (needs dsm-shai spec 17 rollout):** the realm cannot be run against real state until the dsm-shai
  rollout tasks (image, token secret, Prometheus allow rule, executor patch) are done. Then run the live checks in spec 17.
- [ ] **Dry-run plan on the quest board (S):** show the plan from a `plan` command as ghosted steps on the village's board before
  any real run.
- [ ] **Map readability on phones (S):** larger sprites at 390 px, pinch zoom, and a tap target for each village.
- [ ] **History scrubber (M):** replay a past run from `runs/<id>/` and the audit.
- [ ] **Maintainer suspend and resume (M):** needs the Kubernetes API, so it needs a separate design decision on credentials first.
- [ ] **Browser coverage (S):** check Firefox and Safari; so far only Chrome was tried.
- [ ] **Frontend size (S):** `web/app.js` is about 750 lines; split it if it keeps growing.
