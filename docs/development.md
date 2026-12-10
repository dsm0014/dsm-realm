# Development Guide

## Running the tests
Run the offline test suite with:
```sh
make test
```

## Running the playground
Start the playground (including the token demo) with:
```sh
make demo
```

## Layout
- **`realm/`**: the Python server, the state builder, history, the executor and the demo.
- **`web/`**: the static page: `index.html`, `style.css`, the ES modules in `web/js/` (entry point `web/js/main.js`) and the sprite atlas in `web/assets/`.
- **`pure/`**: pure JavaScript modules (no DOM) for decoration, ground, landmarks and scenery state.
- **`tools/`**: local checks and helpers (packing, screenshots, visual, layout, accessibility and performance checks, image smoke test).
- **`tests/`**: the offline test suite, its fixtures and the visual baselines.
- **`integration/dsm-shai/`**: the copies of manifests and the executor that the `dsm-shai` repository carries (spec 17).

## Rules
1. **Python standard library only**: No external dependencies beyond the standard library.
2. **No build step**: The code must run without compilation or build tools.
3. **No model calls**: Avoid direct calls to external models or APIs.
4. **The picture never asserts state**: The harness cannot prove unknown state; it is shown as fog.
5. **The app works with no art**: Functionality must remain intact without visual assets.
6. **New behaviour needs an offline test**: All new features require corresponding offline tests.
7. **Keep `web/js/main.js` small**: it is close to its 24000-character limit, so new code goes in a new module.
8. **Merge pull requests that touch `web/js/main.js` or the visual baselines one at a time**: merge `origin/main` into the branch, resolve conflicts in the baseline PNG files by taking the main side, re-render with `make visual`, look at the renders, and only then refresh the baselines with `make visual-update`.
