# Task List: Remaining Work

**As of 2026-12-10.** Only work still to do. Legend: `[ ]` not started, `[~]` started. Remove an item when it is done. Sizes: XS a few lines, S under an hour, M a session, L several sessions or needs you.

Markers: `[swarm]` = queued for the dsm-shai Hermes swarm (small, one named file, backticked; a local model writes it and Haiku steps in after two closed attempts; the repo maintainer reviews and merges what it opens); `[swarm-skill]` = the same, but Haiku writes it from the first attempt; `[needs-owner]` = not for the swarm (needs your machine, a login, a decision, or a file too large for a worker). Unmarked items wait until someone marks them. The swarm takes the first eligible task in file order, one pull request at a time, and skips a task whose title says "after X" while a task titled X is still open. Only the file a task creates or edits goes in backticks, because every backticked path becomes an allowed path. The worker sees only that one file, so every fact it needs is written into the task.

All 23 specs are DONE and realm 0.2.1 runs in the cluster, deployed by Flux from dsm-shai. What is left is bringing the docs up to that state. The rules for the art and the code stay as before: the app works with no art (procedural fallback, one sprite at a time), generated files are committed and never regenerated implicitly, and `web/js/main.js` is near its 24000-character limit, so new code goes in new modules.

## S. Swarm queue (docs that still describe the realm before its rollout)

`docs/operations.md` (about 6 KB) gets four small edits, one per task, in this order.


The README and the development guide:

- [ ] [swarm] **Development layout (XS):** edit `docs/development.md`: replace the five bullets under "## Layout" with these six, and change nothing else. "- **realm/**: the Python server, the state builder, history, the executor and the demo." "- **web/**: the static page: index.html, style.css, the ES modules in web/js/ (entry point web/js/main.js) and the sprite atlas in web/assets/." "- **pure/**: pure JavaScript modules (no DOM) for decoration, ground, landmarks and scenery state." "- **tools/**: local checks and helpers (packing, screenshots, visual, layout, accessibility and performance checks, image smoke test)." "- **tests/**: the offline test suite, its fixtures and the visual baselines." "- **integration/dsm-shai/**: the copies of manifests and the executor that the dsm-shai repository carries (spec 17)." In the text you add, put file names, paths, commands and URL parameters in backticks, as the rest of the file does.
- [ ] [swarm] **Development merge rules (XS, after Development layout):** edit `docs/development.md`: add two rules at the end of the numbered list under "## Rules", numbered 7 and 8, and change nothing else. "7. **Keep web/js/main.js small**: it is close to its 24000-character limit, so new code goes in a new module." "8. **Merge pull requests that touch web/js/main.js or the visual baselines one at a time**: merge origin/main into the branch, resolve conflicts in the baseline PNG files by taking the main side, re-render with make visual, look at the renders, and only then refresh the baselines with make visual-update." In the text you add, put file names, paths, commands and URL parameters in backticks, as the rest of the file does.

## N. Needs you

- [ ] [needs-owner] **Live hand-off marks (M):** lane marks appear live only when the swarm writes audit records {"event":"handoff","from","to","ts"}. That is a change to the dsm-shai swarm code, which the swarm may not edit; see the dsm-shai task list.
- [ ] [needs-owner] **River level live (XS):** the river reads "GPU memory: unknown" until the dsm-shai gpu-exporter pod is re-enrolled in the mesh (dsm-shai task list). Afterwards, check that the live page shows a level.
- [ ] [needs-owner] **Remove the leftover worktrees (XS):** the `dsm-realm-*` worktrees next to this checkout (19-frontend-structure, sprite-atlas-pipeline, spec-housekeeping, leftovers-11-14-20, 04-05-map, 09-23-motion, 07-08, server-port-env, fix-unassigned, release) are merged and can go with git worktree remove.
