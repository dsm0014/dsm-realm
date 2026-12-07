#!/usr/bin/env python3
"""Write every demo scenario as a JSON snapshot to tests/fixtures/<name>.json (spec 21). Needs Node; standard library otherwise.

  python3 tools/export_fixtures.py [--check]

--check writes nothing and exits 1 if a fixture file differs from what web/scenarios.js builds now (tests/test_fixtures.py
does the same). Scenarios are deterministic (fixed timestamps), so regenerating changes nothing unless the scenarios changed.
"""
import json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(ROOT, "tests", "fixtures")

DRIVER = r"""
const fs = require('fs'), vm = require('vm');
const WEB = process.argv[process.argv.length - 1];
const box = { Math, String, Object, Array, Number, JSON, Date, URLSearchParams };
vm.createContext(box);
for (const f of ['demo.js', 'scenarios.js']) vm.runInContext(fs.readFileSync(WEB + '/' + f, 'utf8'), box);
const D = vm.runInContext('Demo', box), out = {};
for (const n of D.scenarios) out[n] = D.scenario(n);
console.log(JSON.stringify(out));
"""


def build():
    """{name: snapshot} as built by web/scenarios.js."""
    p = subprocess.run(["node", "-e", DRIVER, os.path.join(ROOT, "web")], capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or "node failed")
    return json.loads(p.stdout)


def render(world):
    return json.dumps(world, indent=1, sort_keys=True) + "\n"


def main(argv):
    if not shutil.which("node"):
        print("export_fixtures: node is not installed")
        return 1
    worlds, check, bad = build(), "--check" in argv, 0
    os.makedirs(FIXTURES, exist_ok=True)
    for name, world in sorted(worlds.items()):
        path, text = os.path.join(FIXTURES, name + ".json"), render(world)
        have = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if have == text:
            continue
        if check:
            print("%s.json: %s" % (name, "missing" if have is None else "differs from the scenario"))
            bad += 1
        else:
            open(path, "w", encoding="utf-8").write(text)
            print("%s.json: written" % name)
    extra = sorted(f for f in os.listdir(FIXTURES) if f.endswith(".json") and f[:-5] not in worlds)
    for f in extra:
        print("%s: no such scenario" % f)
        bad += 1 if check else 0
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
