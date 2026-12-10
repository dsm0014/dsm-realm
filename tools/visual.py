#!/usr/bin/env python3
"""Visual tests (spec 18): render demo scenarios at three sizes and compare them with the committed baselines. Local only (needs
Chrome; `make test` never runs this). Standard library only.

  python3 tools/visual.py [--update] [--scenarios a,b] [--sizes 1400x900,768x1024,390x844]

Renders four scenarios, plus the running scenario with the details panel open, in the List view, in a replay and with a dry-run plan shown, into tests/visual/out/ at device scale 1, compares each image with tests/visual/baseline/ using tools/pngdiff.py
(channel tolerance 8, at most 0.02% of pixels different; a difference is rendered a second time before it is reported, because a page that did not finish loading shows up as a huge false difference), and on a difference writes `<name>-diff.png` (baseline | new | changed
pixels in red). --update replaces the baselines with the new renders. Exit 1 on any difference or missing baseline or render.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import pngdiff, screenshots

SCENARIOS = ["running", "halted", "unknown", "many", "living", "unassigned"]
# Extra views of the running scenario: (file prefix, query string). They cover the details panel and the List view.
VIEWS = [("panel", "select=demo/alpha"), ("list", "view=list"), ("replay", "select=demo/alpha&replay=demo-hist-2&at=0.45"), ("plan", "select=demo/beta&plan=demo/beta")]
SIZES = ["1400x900", "768x1024", "390x844"]
MAX_DIFFERENT = 0.0002
BASE = os.path.join(ROOT, "tests", "visual", "baseline")
OUT = os.path.join(ROOT, "tests", "visual", "out")


def rerender(name, size):
    """Render one scenario or view again at one size (same file names as the first pass). True when it produced a file."""
    views = dict(VIEWS)
    if name in views:
        args = ["--scenarios", "running", "--query", views[name], "--name", name + "-" + size]
    else:
        args = ["--scenarios", name, "--name", "%s-" + size]
    return screenshots.main(["--out", OUT, "--size", size, "--scale", "1"] + args) == 0


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--") and argv[i] != "--update"}
    update = "--update" in argv
    scenarios = opts.get("--scenarios", ",".join(SCENARIOS)).split(",")
    sizes = opts.get("--sizes", ",".join(SIZES)).split(",")
    os.makedirs(OUT, exist_ok=True)
    bad = 0
    names = []                                       # (file name, scenario, extra query)
    for size in sizes:
        rc = screenshots.main(["--out", OUT, "--scenarios", ",".join(scenarios), "--size", size, "--scale", "1", "--name", "%s-" + size])
        bad += 1 if rc else 0
        for prefix, query in VIEWS:
            rc = screenshots.main(["--out", OUT, "--scenarios", "running", "--size", size, "--scale", "1", "--query", query, "--name", prefix + "-" + size])
            bad += 1 if rc else 0
    for size in sizes:
        for name in scenarios + [v[0] for v in VIEWS]:
            fn = ("%s-%s.png" % (name, size)) if name in scenarios else ("%s-%s-running.png" % (name, size))
            new, base = os.path.join(OUT, fn), os.path.join(BASE, fn)
            if not os.path.exists(new):
                print("%s: not rendered" % fn)
                bad += 1
            elif update:
                os.makedirs(BASE, exist_ok=True)
                with open(new, "rb") as s, open(base, "wb") as d:
                    d.write(s.read())
                print("%s: baseline updated" % fn)
            elif not os.path.exists(base):
                print("%s: no baseline (run with --update and look at the image first)" % fn)
                bad += 1
            else:
                try:
                    diff, box, total = pngdiff.compare(base, new)
                except (OSError, ValueError) as e:
                    print("%s: cannot compare (%s)" % (fn, e))
                    bad += 1
                    continue
                if diff / total > MAX_DIFFERENT:                 # a page that did not finish loading (WSL's port forwarding is flaky): look again once
                    again = rerender(name, size)
                    if again:
                        try:
                            diff, box, total = pngdiff.compare(base, new)
                        except (OSError, ValueError):
                            pass
                if diff / total <= MAX_DIFFERENT:
                    print("%s: ok (%d of %d pixels differ)" % (fn, diff, total))
                else:
                    out = os.path.join(OUT, "%s-%s-diff.png" % (name, size))
                    pngdiff.side_by_side(base, new, out)
                    print("%s: DIFFERS, %d of %d pixels (%.3f%%), box x %d..%d y %d..%d; see %s" % (fn, diff, total, 100.0 * diff / total, box[0], box[2], box[1], box[3], os.path.relpath(out, ROOT)))
                    bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
