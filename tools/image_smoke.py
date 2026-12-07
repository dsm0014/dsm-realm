#!/usr/bin/env python3
"""Smoke-test the realm container image before a release (spec 17). Standard library only; needs Docker.

  python3 tools/image_smoke.py [--tag realm:dev] [--port 18080] [--no-build] [--wait 30] [--hardened]

Builds the image (unless --no-build), starts it with the port published on 127.0.0.1 only, waits for GET /api/health to answer
{"ok": true}, then checks that GET / serves the page with the security headers and that GET /api/session answers. --hardened starts it the way the cluster manifest does (user 10000, read-only root filesystem with a tmpfs /tmp, all capabilities dropped,
no privilege escalation). The container
is always stopped afterwards. Prints one line per check; exit 0 when all pass, 1 otherwise. $DOCKER overrides the docker binary
(the tests use a fake).
"""
import json, os, subprocess, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers
    except (OSError, ValueError):
        return None, b"", {}


def main(argv):
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    tag, port, wait = opts.get("--tag", "realm:dev"), int(opts.get("--port", 18080)), float(opts.get("--wait", 30))
    docker = os.environ.get("DOCKER", "docker")
    name = "realm-smoke-%d" % os.getpid()
    problems, started = [], False

    def run(args, timeout=600):
        return subprocess.run([docker] + args, capture_output=True, text=True, timeout=timeout)

    try:
        if "--no-build" not in argv:
            b = run(["build", "-t", tag, ROOT])
            print("build %s: %s" % (tag, "ok" if b.returncode == 0 else "FAILED"))
            if b.returncode:
                print((b.stderr or b.stdout).strip()[-400:])
                return 1
        hard = ["--user", "10000:10000", "--read-only", "--tmpfs", "/tmp:size=16m", "--cap-drop", "ALL", "--security-opt", "no-new-privileges"] if "--hardened" in argv else []
        r = run(["run", "-d", "--rm", "--name", name, "-p", "127.0.0.1:%d:8080" % port] + hard + [tag], timeout=120)
        if r.returncode:
            print("start: FAILED\n" + (r.stderr or r.stdout).strip()[-400:])
            return 1
        started = True
        print("start: ok (container %s)" % name)
        base, deadline, health = "http://127.0.0.1:%d" % port, time.time() + wait, None
        while time.time() < deadline:
            status, body, _ = get(base + "/api/health")
            if status == 200:
                try:
                    health = json.loads(body)
                except ValueError:
                    health = None
                break
            time.sleep(0.5)
        if health == {"ok": True}:
            print("GET /api/health: ok")
        else:
            problems.append("GET /api/health did not answer {\"ok\": true} within %gs" % wait)
        status, body, headers = get(base + "/")
        if status == 200 and b"dsm-realm" in body:
            print("GET /: ok")
        else:
            problems.append("GET / did not serve the page (status %s)" % status)
        if status == 200 and headers.get("X-Frame-Options") == "DENY" and "frame-ancestors 'none'" in (headers.get("Content-Security-Policy") or ""):
            print("security headers: ok")
        else:
            problems.append("GET / is missing X-Frame-Options or the CSP frame-ancestors")
        status, body, _ = get(base + "/api/session")
        try:
            ok = status == 200 and "commands_enabled" in json.loads(body)
        except ValueError:
            ok = False
        if ok:
            print("GET /api/session: ok")
        else:
            problems.append("GET /api/session did not answer with commands_enabled (status %s)" % status)
    finally:
        if started:                                   # only a container that was started is stopped
            try:
                run(["stop", name], timeout=60)
            except (OSError, subprocess.SubprocessError):
                pass
    for p in problems:
        print("FAILED: " + p)
    print("image smoke: %s" % ("FAILED" if problems else "OK"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
