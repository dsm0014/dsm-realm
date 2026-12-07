"""`python -m realm demo`: a self-contained playground. Builds a fake swarm environment in a temp dir (three repos, history, fake
swarm and maintainer scripts), runs the REAL executor and server against it, so every button works end to end with no cluster."""
import json, os, stat, sys, tempfile, threading, time

from . import executor, server, state

FAKE_SWARM = r'''#!/usr/bin/env python3
import json, os, sys, time
args = sys.argv[1:]
task_yaml = args[0]; dry = "--dry-run" in args
rid = args[args.index("--run-id") + 1]
state_dir = os.environ["SWARM_STATE"]
name = [l.split(":", 1)[1].strip() for l in open(task_yaml) if l.startswith("name:")][0]
d = os.path.join(state_dir, "runs", rid); os.makedirs(os.path.join(d, "steps"), exist_ok=True)
steps = [{"id": "s%d" % i, "title": "summarise file %d" % i, "tag": "normal", "deps": []} for i in range(1, 6)]
steps.append({"id": "research", "title": "research prior art", "tag": "hard", "deps": []})
steps.append({"id": "merge", "title": "merge", "tag": "hard", "deps": [s["id"] for s in steps]})
time.sleep(1); json.dump({"steps": steps}, open(os.path.join(d, "plan.json"), "w"))
if not dry:
    for s in steps:
        time.sleep(2.5); open(os.path.join(d, "steps", s["id"] + ".out"), "w").write("ok"); os.utime(d)
with open(os.path.join(state_dir, "audit.jsonl"), "a") as f:
    f.write(json.dumps({"task": name, "run_id": rid, "status": "ok", "reason": "", "dry_run": dry, "chat_calls": 0 if dry else 5,
                        "haiku_calls": 0 if dry else 2, "seconds": 20, "ts": int(time.time())}) + "\n")
'''
FAKE_MAINT = '''#!/bin/bash
echo "{\\"event\\": \\"run\\", \\"status\\": \\"ok\\", \\"repo\\": \\"$3\\", \\"ts\\": $(date +%s)}" >> "$SWARM_STATE/audit.jsonl"
'''


def _w(path, text):
    with open(path, "w") as f:
        f.write(text)


def build(root):
    data = os.path.join(root, "data"); jobs = os.path.join(root, "jobs")
    for p in (data + "/swarm", data + "/claude-haiku", data + "/realm", jobs + "/swarm", jobs + "/repo-maintainer"):
        os.makedirs(p, exist_ok=True)
    repos = {"dsm0014/dsm-shai": ["swarm-example", "swarm-repo-work"], "dsm0014/dsm-realm": ["realm-docs"], "dsm0014/fishdex": ["fishdex-digest"]}
    for repo, tasks in repos.items():
        for t in tasks:
            os.makedirs("%s/%s" % (jobs, t), exist_ok=True)
            _w("%s/%s/task.yaml" % (jobs, t), "name: %s\nrepo: %s\nkind: swarm\ngoal: demo\n" % (t, repo))
    for name, body in (("swarm/run.sh", "#!/bin/bash\nexec python3 \"$(dirname \"$0\")/fake_swarm.py\" \"$@\"\n"), ("swarm/fake_swarm.py", FAKE_SWARM),
                       ("repo-maintainer/run.sh", FAKE_MAINT)):
        p = os.path.join(jobs, name); _w(p, body); os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR)
    _w(jobs + "/repo-maintainer/repos.yaml", "dsm0014/dsm-shai:\n  mode: merge-and-run\ndsm0014/dsm-realm:\n  mode: observe\n")
    now = int(time.time())
    hist = [{"task": "swarm-example", "run_id": "20261120T030000", "status": "ok", "chat_calls": 7, "haiku_calls": 2, "seconds": 140, "ts": now - 86400},
            {"task": "swarm-repo-work", "run_id": "20261121T030000", "status": "failed", "reason": "step s3 failed its verifier: min_chars", "ts": now - 40000},
            {"event": "merge", "repo": "dsm0014/dsm-shai", "pr": 214, "ts": now - 30000},
            {"event": "run", "status": "ok", "repo": "dsm0014/dsm-shai", "ts": now - 900},
            {"task": "fishdex-digest", "run_id": "20261122T030000", "status": "capped", "reason": "max_haiku_calls", "ts": now - 70000}]
    _w(data + "/swarm/audit.jsonl", "".join(json.dumps(h) + "\n" for h in hist))
    _w("%s/claude-haiku/calls-%s" % (data, time.strftime("%Y-%m-%d")), "37")
    return data, jobs


SCENARIOS = ("running", "halted", "kill-switch")


def apply_scenario(name, data):
    """Put the fake swarm in a named state before the page opens: `halted` (the emergency stop), `kill-switch` (Haiku disabled) or
    `running` (a real run is queued through the spool, which the real executor starts)."""
    if name == "halted":
        _w(data + "/ESTOP", "")
    elif name == "kill-switch":
        _w(data + "/claude-haiku/disabled", "")
    elif name == "running":
        os.makedirs(data + "/realm/commands", exist_ok=True)
        _w(data + "/realm/commands/c0-demo00000001.json", json.dumps({"id": "c0-demo00000001", "ts": int(time.time()), "verb": "run",
                                                                    "repo": "dsm0014/dsm-shai", "task": "swarm-example", "confirm": True}))
    elif name is not None:
        raise ValueError("unknown demo scenario %r (one of %s)" % (name, ", ".join(SCENARIOS)))


def main(argv):
    argv = list(argv)
    scenario = None
    if "--scenario" in argv:
        i = argv.index("--scenario")
        scenario = argv[i + 1] if i + 1 < len(argv) else ""
        del argv[i:i + 2]
        if scenario not in SCENARIOS:
            print("usage: python -m realm demo [PORT] [--scenario %s]" % "|".join(SCENARIOS), file=sys.stderr)
            return 2
    root = tempfile.mkdtemp(prefix="realm-demo-")
    data, jobs = build(root)
    apply_scenario(scenario, data)
    os.environ.update({"SWARM_STATE": data + "/swarm", "CLAUDE_HAIKU_STATE": data + "/claude-haiku", "HERMES_HOME": data,
                       "REALM_SPOOL": data + "/realm", "REALM_TOKEN": os.environ.get("REALM_TOKEN", "demo"), "REALM_REFRESH": "0.5"})
    cfg = executor.config({"jobs": jobs, "swarm_repos": ["dsm0014/dsm-shai", "dsm0014/dsm-realm", "dsm0014/fishdex"],
                           "maint_repos": ["dsm0014/dsm-shai", "dsm0014/dsm-realm"], "tick": 0.5, "swarm_run": jobs + "/swarm/run.sh",
                           "maint_run": jobs + "/repo-maintainer/run.sh", "hermes_bin": "true"})
    threading.Thread(target=executor.Executor(cfg).serve, daemon=True).start()
    port = int(argv[0]) if argv else 8080
    host = os.environ.get("REALM_HOST", "127.0.0.1")          # 0.0.0.0 inside a container, so a published port reaches it
    httpd = server.serve(host, port)
    print("demo realm: http://%s:%d/  (command token: %s, state in %s)" % (host, port, os.environ["REALM_TOKEN"], root), flush=True)
    httpd.serve_forever()
