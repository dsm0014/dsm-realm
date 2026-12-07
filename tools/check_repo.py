#!/usr/bin/env python3
"""Repository consistency checks (spec 18): standard library only.

1. realm/ and tests/ import only the standard library or the repo's own packages (spec 01).
2. Every file under web/ and realm/ is at most 24000 characters (spec 19), except the known
   oversize files below, which may shrink but never grow until spec 19 splits them.
3. No code in realm/ calls the Kubernetes API or kubectl (spec 12): the realm holds no cluster rights.
4. The executor copy for dsm-shai is identical (also enforced by tests/test_executor.py).

Prints `path: message` per problem and `OK repo checks` on success; exit 1 on any problem.
Options: --root PATH checks another tree (used by the tests).
"""
import ast, os, sys

LIMIT = 24000
# Known oversize files (spec 19 not built yet): current ceiling in characters. Remove an entry when split.
KNOWN_OVERSIZE = {"web/app.js": 32500}
OWN = {"realm", "tests", "tools"}
CODE_DIRS = ("realm", "tests")
SIZE_DIRS = ("web", "realm")
SIZE_EXT = (".py", ".js", ".html", ".css")
EXECUTOR = ("realm/executor.py", "integration/dsm-shai/deploy/hermes/jobs/realm/executor.py")


def problems(root):
    out = []
    stdlib = set(sys.stdlib_module_names)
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
                        if top not in stdlib and top not in OWN:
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
