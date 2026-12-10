# Keyboard checklist (spec 14)

Every action the pointer can do has a keyboard path. Native controls (buttons, the range input, the select) carry their own keyboard
behavior; the canvas map is one focusable element (`tabindex=0`) whose keys are handled in `web/js/input.js`.

| Pointer action | Keyboard path | Checked by |
|---|---|---|
| Select a village, hamlet or station on the map | Tab to the map, arrow keys move between them (nearest in that direction), Enter or Space selects | `tests/test_input.py` (arrows, Enter) |
| Open or close a hamlet | Focus its house with the arrows, Enter; Escape closes | `tests/test_input.py` (Enter runs the focused region's click action; a hamlet is such a region) |
| Clear the selection | Escape | `tests/test_input.py` |
| Zoom in, out, back to fit | `+`, `-`, `0`; the map's Zoom and Fit buttons are ordinary buttons | `tests/test_input.py` |
| Pan while zoomed | Shift + arrow keys pan by an eighth of the view (plain arrows still move the focus and scroll it into view) | `tests/test_input.py`; `tools/walk_check.py` keyboard walk |
| Hover tooltip | Focusing a region announces its tooltip text in the polite live region | `tests/test_announce.py` |
| Pick a village from a list | Roster chips and the List view are buttons | `tests/test_listview.py`, `make layout` (every control at least 44 px) |
| Pause, Stop, Run, Dry-run plan, Maintainer pass | Buttons; a disabled one says why in its `title` and in the page text | `tests/test_panel.py` |
| Scrub a replay | The scrubber is `<input type=range>`: arrows, Home, End; Replay and Back to live are buttons | by construction (native control) |
| See the focused thing | A gold ring around the focused region, drawn only while the map has keyboard focus | `tests/test_input.py` |

Keyboard-only walk: `tools/walk_check.py` (run by `make a11y`, real headless Chrome) checks the Tab order, then uses keys only: arrows, Enter,
Escape, `+` `-` `0`, Shift + arrows, the zoom buttons, a roster chip and the List view buttons. Owner decision 2026-12-09: this and the
`make a11y` rule set replace the manual screen-reader pass; only Chrome on the owner's machine is supported.
