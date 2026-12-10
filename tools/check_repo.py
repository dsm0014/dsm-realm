#!/usr/bin/env python3
"""Repository consistency checks (spec 18): standard library only.

1. realm/ and tests/ import only the standard library or the repo's own packages (spec 01).
2. Every file under web/ and realm/ is at most 24000 characters (spec 19), except any known
   oversize file listed below (none today), which may shrink but never grow.
3. No code in realm/ calls the Kubernetes API or kubectl (spec 12): the realm holds no cluster rights.
4. The executor copy for dsm-shai is identical (also enforced by tests/test_executor.py).

Prints `path: message` per problem and `OK repo checks` on success; exit 1 on any problem.
Options: --root PATH checks another tree (used by the tests).
"""
import ast, os, sys

LIMIT = 24000
# Known oversize files (name -> ceiling in characters): may shrink but never grow. Empty since web/app.js was split (spec 19).
KNOWN_OVERSIZE = {}
OWN = {"realm", "tests", "tools"}
CODE_DIRS = ("realm", "tests")
SIZE_DIRS = ("web", "realm")
SIZE_EXT = (".py", ".js", ".html", ".css")
EXECUTOR = ("realm/executor.py", "integration/dsm-shai/deploy/hermes/jobs/realm/executor.py")

PAGE_BUDGET = 200 * 1000          # bytes of HTML, CSS and JS, uncompressed
ASSET_BUDGET = 1000 * 1000         # bytes under web/assets/


def problems(root):
    out = []
    stdlib = set(sys.stdlib_module_names)
    tools_dir = os.path.join(root, "tools")
    own = OWN | {f[:-3] for f in (os.listdir(tools_dir) if os.path.isdir(tools_dir) else []) if f.endswith(".py")}   # our own tools may be imported by tests
    for d in CODE_DIRS:
        for dp, _, files in os.walk(os.path.join(root, d)):
            for f in sorted(files):
                if not f.endswith(".py"):
                    continue
                path = os.path.join(dp, f)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                try:
                    tree = ast.parse(open(path, encoding="utf-8").read())
                except (OSError, SyntaxError, UnicodeDecodeError) as e:
                    out.append("%s: unreadable (%s)" % (rel, e))
                    continue
                for node in ast.walk(tree):
                    names = []
                    if isinstance(node, ast.Import):
                        names = [a.name for a in node.names]
                    elif isinstance(node, ast.ImportFrom) and not node.level:
                        names = [node.module or ""]
                    for n in names:
                        top = n.split(".")[0]
                        if top not in stdlib and top not in own:
                            out.append("%s: third-party import '%s' (spec 01)" % (rel, n))
    for d in SIZE_DIRS:
        for dp, _, files in os.walk(os.path.join(root, d)):
            for f in sorted(files):
                if not f.endswith(SIZE_EXT):
                    continue
                path = os.path.join(dp, f)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                try:
                    n = len(open(path, encoding="utf-8").read())
                except (OSError, UnicodeDecodeError) as e:
                    out.append("%s: unreadable (%s)" % (rel, e))
                    continue
                cap = KNOWN_OVERSIZE.get(rel, LIMIT)
                if n > cap:
                    out.append("%s: %d characters, over %d%s" % (rel, n, cap, " (known oversize, must not grow)" if rel in KNOWN_OVERSIZE else " (spec 19)"))
    for dp, _, files in os.walk(os.path.join(root, "realm")):
        for f in sorted(files):
            if not f.endswith(".py"):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/")
            try:
                src = open(os.path.join(dp, f), encoding="utf-8").read().lower()
            except (OSError, UnicodeDecodeError):
                continue                                  # already reported as unreadable above
            for needle in ("kubectl", "/apis/", "/api/v1/namespaces", "kubernetes.default", "kubernetes.client", "serviceaccount/token"):
                if needle in src:
                    out.append("%s: mentions '%s' (spec 12: the realm never calls the Kubernetes API)" % (rel, needle))
    web = os.path.join(root, "web")                       # spec 20 budgets: the page (HTML, CSS, JS) and the assets
    if os.path.isdir(web):
        page = sum(os.path.getsize(os.path.join(dp, f)) for dp, ds, fs in os.walk(web) for f in fs if f.endswith((".html", ".css", ".js")) and "assets" not in os.path.relpath(dp, web).split(os.sep))
        if page > PAGE_BUDGET:
            out.append("web/: page weight %d bytes, over the %d budget (spec 20)" % (page, PAGE_BUDGET))
        assets = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(web, "assets")) for f in fs)
        if assets > ASSET_BUDGET:
            out.append("web/assets/: %d bytes, over the %d budget (spec 20)" % (assets, ASSET_BUDGET))
    a, b = (os.path.join(root, p) for p in EXECUTOR)
    if os.path.exists(a) and os.path.exists(b) and open(a, "rb").read() != open(b, "rb").read():
        out.append("%s: differs from %s" % (EXECUTOR[1], EXECUTOR[0]))
    return out


def main(argv):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if "--root" in argv:
        root = argv[argv.index("--root") + 1]
    found = problems(root)
    for line in found:
        print(line)
    if not found:
        print("OK repo checks")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
