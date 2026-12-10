"""Build the world snapshot (see docs/contract.md) from read-only swarm state. Standard library only.

Rule: a value we cannot prove is None / absent, never a guess. Every reader swallows I/O errors and records them in
`global.source_errors` so the UI can fog the affected part instead of showing stale or invented state."""
import datetime, json, os, re, time, urllib.parse, urllib.request

from . import audits, living

UNASSIGNED = "unassigned"
RECENT_PER_REPO = 8
AUDIT_TAIL_BYTES = 1_000_000


def config(overrides=None):
    e = os.environ.get
    data = e("HERMES_HOME", "/opt/data")
    c = {
        "state": e("SWARM_STATE", os.path.join(data, "swarm")),
        "haiku_state": e("CLAUDE_HAIKU_STATE", os.path.join(data, "claude-haiku")),
        "data": data,
        "spool": e("REALM_SPOOL", os.path.join(data, "realm")),
        "haiku_cap": int(e("REALM_HAIKU_DAILY_CAP") or e("CLAUDE_HAIKU_DAILY_CALLS") or 200),
        "local_cap": int(e("REALM_LOCAL_SLOTS", "2")),
        "haiku_slot_cap": int(e("SWARM_HAIKU_PARALLEL", "2")),
        "fresh": int(e("REALM_RUN_FRESH_SECONDS", "3600")),
        "heartbeat_max_age": 30,
        "prom_url": e("REALM_PROM_URL", ""),
        "prom_timeout": 2.0,
        "maint_cronjob": e("REALM_MAINT_CRONJOB", "repo-maintainer"),
        "maint_state": e("MAINT_STATE", os.path.join(data, "maintainer")),   # the maintainer CronJob's state; its pass locks are in locks/
        "proc_locks": "/proc/locks",                  # where the kernel lists held locks (a test points it at a fixture)
    }
    c.update(overrides or {})
    return c


# ---- readers -------------------------------------------------------------------------------------------------------
def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tail_jsonl(path, nbytes=AUDIT_TAIL_BYTES):
    """Last ~nbytes of a JSONL file as dicts; a torn first line and bad lines are skipped."""
    out = []
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - nbytes))
        raw = f.read()
    lines = raw.split(b"\n")
    if size > nbytes:
        lines = lines[1:]
    for ln in lines:
        try:
            obj = json.loads(ln)
        except ValueError:
            continue
        if isinstance(obj, dict):
            out.append(obj)
    return out


def haiku_used_today(cfg):
    day = datetime.date.today().isoformat()
    try:
        with open(os.path.join(cfg["haiku_state"], "calls-" + day)) as f:
            return int(f.read().strip() or 0)
    except FileNotFoundError:
        return 0  # no file means no call today (the wrapper creates it on the first call)


def prom_query(cfg, q):
    url = cfg["prom_url"].rstrip("/") + "/api/v1/query?" + urllib.parse.urlencode({"query": q})
    with urllib.request.urlopen(url, timeout=cfg["prom_timeout"]) as r:  # noqa: S310 (fixed, configured internal URL)
        body = json.load(r)
    res = body.get("data", {}).get("result", [])
    return float(res[0]["value"][1]) if res else None


# ---- derived pieces ------------------------------------------------------------------------------------------------
def task_repo_map(catalog):
    """Task name -> repository: the catalog's tasks, plus the swarm's repo-work tasks, which are named repo-work-<owner>-<repo> and are not
    in the catalog. The allowed repositories are the key: owner and repo names can both contain hyphens, so the name alone cannot be split."""
    m = {t["name"]: t["repo"] for t in catalog.get("tasks", []) if "name" in t and "repo" in t}
    for r in catalog.get("swarm_repos") or []:
        if isinstance(r, str):
            m.setdefault("repo-work-" + r.replace("/", "-"), r)
    return m


def repo_for_entry(e, task_repo):
    if isinstance(e.get("repo"), str):
        return e["repo"]
    return task_repo.get(e.get("task"), UNASSIGNED)


def entry_to_recent(e):
    ev = e.get("event")
    if ev == "merge":
        task, status, reason = "maintainer", "ok", "merged PR #%s" % e.get("pr", "?")
    elif ev == "close":
        task, status, reason = "maintainer", "failed", "closed PR #%s" % e.get("pr", "?")
    elif ev == "run":
        task, status, reason = "maintainer", e.get("status", "unknown"), e.get("reason", "")
    elif ev:
        task, status, reason = "maintainer", "skipped", str(ev)
    else:
        task, status, reason = e.get("task", "?"), e.get("status", "unknown"), e.get("reason", "")
    if status not in ("ok", "failed", "capped", "skipped"):
        status = "skipped"
    return {"ts": e.get("ts"), "task": task, "run_id": e.get("run_id"), "status": status, "reason": str(reason)[:160],
            "chat_calls": e.get("chat_calls"), "haiku_calls": e.get("haiku_calls"), "seconds": e.get("seconds"),
            "dry_run": bool(e.get("dry_run")), "pr_url": e.get("pr_url")}


def flock_held(cfg, d):
    """Names (without .lock) of the lock files in directory d that are held exclusively (flock) by a running process, or None when that
    cannot be told (the directory or /proc/locks is unreadable). The kernel lists held locks in /proc/locks; matching their inode (and
    device) against the lock files shows which are held WITHOUT taking any lock, so a holder's own non-blocking attempt can never be
    refused because the realm looked."""
    inodes = {}
    try:
        for n in os.listdir(d):
            if n.endswith(".lock"):
                try:
                    st = os.stat(os.path.join(d, n))
                    inodes[(os.major(st.st_dev), os.minor(st.st_dev), st.st_ino)] = n[:-5]
                except OSError:
                    pass
        with open(cfg["proc_locks"], encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    held = set()
    for line in text.splitlines():
        p = line.split()                              # "8: FLOCK  ADVISORY  WRITE 1609200 08:30:544608 0 EOF"
        if len(p) >= 6 and p[1] == "FLOCK" and p[3] == "WRITE":
            try:
                maj, mnr, ino = p[5].split(":")
                key = (int(maj, 16), int(mnr, 16), int(ino))
            except ValueError:
                continue
            if key in inodes:
                held.add(inodes[key])
    return held


def held_locks(cfg):
    """Names of the tasks whose lock file under $SWARM_STATE/locks is held by a running swarm process.

    A repo-work run keeps no plan.json while it works, but the swarm holds locks/<task>.lock for the whole run. Unreadable means "not
    provably running": an empty set."""
    return flock_held(cfg, os.path.join(cfg["state"], "locks")) or set()


def maint_lock_name(repo):
    """The lock file the maintainer CronJob (dsm-shai maintain.py) takes for one repository's pass: locks/<slug>.lock."""
    return re.sub("[^a-z0-9]+", "-", str(repo).lower())


def maint_pass_running(cfg, repo_names):
    """{repo: True | False | None}: is the maintainer pass of that repository running right now (its lock is held)? None when the lock
    directory or /proc/locks cannot be read, so the picture never claims the crier is idle without proof."""
    held = flock_held(cfg, os.path.join(cfg["maint_state"], "locks"))
    return {n: None if held is None else maint_lock_name(n) in held for n in repo_names}


def lock_runs(cfg, audit, task_repo):
    """Runs that are provably in progress through their held lock (repo-work tasks, which write no plan.json): {repo: running object}.
    Steps are the output files of the newest run directory that has no audit entry yet (what has finished, nothing more: the plan is
    unknown, so tags, workers and dependencies are not claimed). The start is when the swarm took the lock."""
    out = {}
    done = {e.get("run_id") for e in audit if e.get("run_id")}
    for name in sorted(held_locks(cfg)):
        repo = task_repo.get(name)
        if repo is None or not name.startswith("repo-work-"):
            continue
        try:
            started = int(os.stat(os.path.join(cfg["state"], "locks", name + ".lock")).st_mtime)     # the swarm opens it for writing at each start
        except OSError:
            continue
        steps, run_id, runs_dir = [], None, os.path.join(cfg["state"], "runs")
        try:
            fresh = [(os.stat(os.path.join(runs_dir, r)).st_mtime, r) for r in os.listdir(runs_dir) if r not in done]
            fresh = [x for x in sorted(fresh, reverse=True) if x[0] >= started - 5]
        except OSError:
            fresh = []
        if fresh:
            run_id = fresh[0][1]
            sd = os.path.join(runs_dir, run_id, "steps")
            try:
                outs = sorted((int(os.stat(os.path.join(sd, f)).st_mtime), f[:-4]) for f in os.listdir(sd) if f.endswith(".out"))
            except OSError:
                outs = []
            steps = [{"id": sid, "title": sid, "tag": None, "worker": None, "state": "passed", "deps": []} for _, sid in outs[:12]]
        out[repo] = {"task": name, "run_id": run_id, "started_ts": started, "steps": steps, "dry_run": False}
    return out


LAST_STEPS = 12
SAFE_ID = re.compile(r"^[A-Za-z0-9._-]{1,100}$")


def last_task_work(cfg, audit, task_repo):
    """{repo: last}: the newest task run of each repo, for the village to keep showing while nothing runs (the villagers carry on
    with what the last task did). last = {task, run_id, ts, status, pr_url, did_work, steps}. did_work is False for a dry run and for a
    run that finished no step and opened no PR: those leave the village at rest (the tavern). Steps are the plan's steps, each passed
    (its output file exists) or queued; without a plan, the finished outputs. Read-only; a missing or odd file gives fewer steps."""
    newest = {}
    for e in audit:                                   # oldest first, so the last one seen per repo is the newest
        rid = e.get("run_id")
        if e.get("event") or not isinstance(rid, str) or not SAFE_ID.match(rid):
            continue
        newest[repo_for_entry(e, task_repo)] = e
    out = {}
    runs_dir = os.path.join(cfg["state"], "runs")
    for repo, e in newest.items():
        d = os.path.join(runs_dir, e["run_id"])
        steps = _last_steps(d)
        worker = audits.sole_worker(e)
        if worker:                                    # outputs carry no worker; the call counts can
            for s in steps:
                if s["worker"] is None:
                    s["worker"] = worker
        done = any(s["state"] == "passed" for s in steps)
        out[repo] = {"task": e.get("task") if isinstance(e.get("task"), str) else None, "run_id": e["run_id"], "ts": e.get("ts"),
                     "status": e.get("status") if isinstance(e.get("status"), str) else "unknown", "pr_url": e.get("pr_url") if isinstance(e.get("pr_url"), str) else None,
                     "did_work": (not e.get("dry_run")) and (done or bool(e.get("pr_url"))), "steps": steps[:LAST_STEPS]}
    return out


def _last_steps(d):
    sd = os.path.join(d, "steps")
    try:
        plan = read_json(os.path.join(d, "plan.json"))
        raw = plan.get("steps") if isinstance(plan, dict) else None
    except (OSError, ValueError):
        raw = None
    if isinstance(raw, list):
        steps = []
        for s in raw:
            if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not SAFE_ID.match(s["id"]):
                continue
            finished = os.path.isfile(os.path.join(sd, s["id"] + ".out"))
            steps.append({"id": s["id"], "title": str(s.get("title", s["id"]))[:80], "tag": s.get("tag", "normal"),
                          "worker": "haiku" if s.get("tag") == "hard" else "chat", "state": "passed" if finished else "queued", "deps": []})
        return steps
    try:
        outs = sorted((int(os.stat(os.path.join(sd, f)).st_mtime), f[:-4]) for f in os.listdir(sd) if f.endswith(".out") and SAFE_ID.match(f[:-4]))
    except (OSError, ValueError):
        return []
    return [{"id": sid, "title": sid, "tag": None, "worker": None, "state": "passed", "deps": []} for _, sid in outs]


def find_runs(cfg, audit, catalog, now):
    """Runs that are provably in progress, newest first. Returns (runs, errors)."""
    runs_dir = os.path.join(cfg["state"], "runs")
    done = {e.get("run_id") for e in audit if e.get("run_id")}
    names = [t["name"] for t in catalog.get("tasks", [])]
    out = []
    try:
        ids = os.listdir(runs_dir)
    except FileNotFoundError:
        return [], []
    except OSError as e:
        return [], ["runs: %s" % type(e).__name__]
    for rid in ids:
        d = os.path.join(runs_dir, rid)
        plan_path = os.path.join(d, "plan.json")
        try:
            if rid in done or not os.path.isfile(plan_path):
                continue
            if now - os.stat(d).st_mtime > cfg["fresh"]:
                continue
            plan = read_json(plan_path)
            steps_in = plan.get("steps") if isinstance(plan, dict) else None
            if not isinstance(steps_in, list):
                continue
            passed = {s["id"] for s in steps_in if isinstance(s, dict) and os.path.isfile(os.path.join(d, "steps", str(s.get("id")) + ".out"))}
            steps = []
            for s in steps_in:
                if not isinstance(s, dict) or not isinstance(s.get("id"), str):
                    continue
                deps = [x for x in (s.get("deps") or []) if isinstance(x, str)]
                if s["id"] in passed:
                    st = "passed"
                elif all(x in passed for x in deps):
                    st = "running"
                else:
                    st = "queued"
                steps.append({"id": s["id"], "title": str(s.get("title", s["id"]))[:80], "tag": s.get("tag", "normal"),
                              "worker": "haiku" if s.get("tag") == "hard" else "chat", "state": st, "deps": deps})
            # task: the run id convention `<task>-[plan-]<timestamp>` set by the executor; otherwise unknown
            task = next((n for n in sorted(names, key=len, reverse=True) if rid.startswith(n + "-")), None)
            out.append({"task": task, "run_id": rid, "started_ts": int(os.stat(plan_path).st_mtime), "steps": steps,
                        "dry_run": "-plan-" in rid})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    out.sort(key=lambda r: r["started_ts"], reverse=True)
    return out, []


def cap_slots(steps, local_cap, haiku_cap):
    """Mark at most `cap` steps per worker as running (the scheduler never exceeds them); the rest are queued.
    Returns (local_in_use, haiku_in_use)."""
    used = {"chat": 0, "haiku": 0}
    caps = {"chat": local_cap, "haiku": haiku_cap}
    for s in steps:
        if s["state"] == "running":
            if used[s["worker"]] < caps[s["worker"]]:
                used[s["worker"]] += 1
            else:
                s["state"] = "queued"
    return used["chat"], used["haiku"]


PLAN_MAX_STEPS = 12
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]+")


def _text(v, limit):
    return _CONTROL.sub(" ", str(v)).strip()[:limit]


def plan_view(plan):
    """A dry-run plan from a result file, cut again to what the page may draw (the spool is not trusted): at most PLAN_MAX_STEPS
    steps with an id, a title of at most 80 characters, a tag and dependency ids, plain text. None when it is not a plan."""
    if not isinstance(plan, dict) or not isinstance(plan.get("steps"), list):
        return None
    steps = []
    for st in plan["steps"]:
        if not isinstance(st, dict) or not isinstance(st.get("id"), str) or not st["id"]:
            continue
        steps.append({"id": _text(st["id"], 40), "title": _text(st.get("title", st["id"]), 80), "tag": _text(st.get("tag", "normal"), 20),
                      "deps": [_text(d, 40) for d in (st.get("deps") or []) if isinstance(d, str)][:PLAN_MAX_STEPS]})
        if len(steps) == PLAN_MAX_STEPS:
            break
    task = plan.get("task")
    return {"task": _text(task, 64) if isinstance(task, str) else None, "steps": steps}


def command_log(cfg, now, limit=12):
    cmds, results = {}, {}
    for sub, bucket in (("commands", cmds), ("results", results)):
        d = os.path.join(cfg["spool"], sub)
        try:
            for n in os.listdir(d):
                if n.endswith(".json"):
                    try:
                        bucket[n[:-5]] = read_json(os.path.join(d, n))
                    except (OSError, ValueError):
                        pass
        except OSError:
            pass
    rows = []
    for cid, c in cmds.items():
        r = results.get(cid) or {}
        row = {"id": cid, "verb": c.get("verb"), "repo": c.get("repo"), "task": c.get("task"), "ts": c.get("ts"),
               "state": r.get("state", "queued"), "message": r.get("message", "")}
        plan = plan_view(r.get("plan")) if c.get("verb") == "plan" and r.get("state") == "done" else None
        if plan is not None:
            row["plan"] = plan                                      # only a finished dry run carries its plan (spec 10)
        rows.append(row)
    rows.sort(key=lambda x: x.get("ts") or 0)
    return rows[-limit:]  # oldest first, newest last


def maint_modes(catalog):
    return catalog.get("maint_modes") or {}


# The snapshot contract version (docs/contract.md). Raise it when a field is removed or renamed; the page refuses another number.
SNAPSHOT_VERSION = 1


def build_world(cfg=None, now=None):
    cfg = cfg or config()
    now = time.time() if now is None else now
    errors = []

    catalog = {}
    try:
        catalog = read_json(os.path.join(cfg["spool"], "catalog.json"))
    except FileNotFoundError:
        errors.append("catalog: executor has not published one")
    except (OSError, ValueError):
        errors.append("catalog: unreadable")
    task_repo = task_repo_map(catalog)

    audit = []
    try:
        audit = tail_jsonl(os.path.join(cfg["state"], "audit.jsonl"))
    except FileNotFoundError:
        pass  # no runs yet is a normal state
    except OSError:
        errors.append("audit: unreadable")
    maint_audit = []
    try:
        maint_audit = tail_jsonl(os.path.join(cfg["maint_state"], "audit.jsonl"))
    except FileNotFoundError:
        pass
    except OSError:
        errors.append("maintainer audit: unreadable")
    events = audits.merge(audit, maint_audit)

    runs, rerr = find_runs(cfg, audit, catalog, now)
    errors += rerr
    by_lock = lock_runs(cfg, audit, task_repo)

    allowed = set(catalog.get("swarm_repos") or [])
    repos = {}

    def repo_obj(name):
        if name not in repos:
            repos[name] = {"repo": name, "allowed": name in allowed, "maintainer": None, "running": None, "last": None, "recent": [], "tasks": []}
            if name == UNASSIGNED:     # not a repository: runs whose task maps to none. No allow state, no maintainer, no tasks (docs/contract.md)
                repos[name].update({"kind": UNASSIGNED, "allowed": None})
        return repos[name]

    for name in sorted(allowed):
        repo_obj(name)
    for t in catalog.get("tasks", []):
        repo_obj(t["repo"])["tasks"].append({"name": t["name"], "kind": t.get("kind", "swarm")})

    modes = maint_modes(catalog)
    for e in events:
        if e.get("event") == "handoff":                # between two repositories: not a run of either (spec 23)
            continue
        r = repo_obj(repo_for_entry(e, task_repo))
        if e.get("event") == "run":
            r["maintainer"] = {"mode": modes.get(r["repo"]), "suspended": None, "last_ts": e.get("ts"), "last_status": e.get("status")}
        r["recent"].append(entry_to_recent(e))
    for name, mode in modes.items():
        r = repo_obj(name)
        if r["maintainer"] is None:
            r["maintainer"] = {"mode": mode, "suspended": None, "last_ts": None, "last_status": None}
        else:
            r["maintainer"]["mode"] = mode
    passes = maint_pass_running(cfg, list(repos))
    for r in repos.values():
        if r["maintainer"] is not None:
            r["maintainer"]["pass_running"] = passes[r["repo"]]      # true, false, or null when the lock cannot be read
        r["recent"] = r["recent"][-RECENT_PER_REPO:]  # oldest first, newest last

    local_in = haiku_in = 0
    for run in runs:
        repo = task_repo.get(run["task"], UNASSIGNED)
        if run["task"] is None and len(repos) == 1:
            repo = next(iter(repos))
        li, hi = cap_slots(run["steps"], cfg["local_cap"], cfg["haiku_slot_cap"])
        local_in, haiku_in = local_in + li, haiku_in + hi
        target = repo_obj(repo)
        if target["running"] is None:  # one swarm at a time is the rule; a second fresh run dir is shown only as the newest
            target["running"] = run
    for repo, run in by_lock.items():            # a repo-work run is in progress when its lock is held (no plan.json to find it by)
        target = repo_obj(repo)
        if target["running"] is None:
            target["running"] = run
    for repo, last in last_task_work(cfg, audit, task_repo).items():   # what the village shows while nothing runs
        target = repo_obj(repo)
        if target["running"] is None:
            target["last"] = last

    prs = living.pr_infos([e for e in events if e.get("event") != "handoff"], lambda e: repo_for_entry(e, task_repo))
    for name, r in repos.items():
        r["pr"] = prs.get(name)                      # None: no pull request known
    hand = living.handoffs(events, set(repos))

    gpu = {"vram_used_mb": None, "vram_total_mb": None}
    if cfg["prom_url"]:
        try:
            gpu["vram_used_mb"] = prom_query(cfg, "max(gpu_memory_used_mib)")
            gpu["vram_total_mb"] = prom_query(cfg, "max(gpu_memory_total_mib)")
            sus = prom_query(cfg, 'max(kube_cronjob_spec_suspend{cronjob="%s"})' % cfg["maint_cronjob"])
            if sus is not None:
                for r in repos.values():
                    if r["maintainer"] is not None:
                        r["maintainer"]["suspended"] = bool(sus)
        except Exception as e:  # network, JSON, HTTP: all mean "unknown"
            errors.append("prometheus: %s" % type(e).__name__)

    switches = []
    for name, path in (("swarm-disabled", os.path.join(cfg["state"], "disabled")),
                       ("haiku-disabled", os.path.join(cfg["haiku_state"], "disabled")),
                       ("maintainer-disabled", os.path.join(cfg["data"], "maintainer", "disabled")),
                       ("estop", os.path.join(cfg["data"], "ESTOP"))):
        if os.path.exists(path):
            switches.append(name)

    hb = None
    try:
        hb = read_json(os.path.join(cfg["spool"], "heartbeat.json")).get("ts")
    except (OSError, ValueError):
        pass
    executor_alive = isinstance(hb, (int, float)) and now - hb < cfg["heartbeat_max_age"]
    if not executor_alive:
        errors.append("executor: no recent heartbeat (commands will not run)")

    try:
        used = haiku_used_today(cfg)
    except (OSError, ValueError):
        used = None
        errors.append("haiku calls: unreadable")

    return {
        "version": SNAPSHOT_VERSION,
        "ts": int(now),
        "global": {
            "paused": "estop" in switches,
            "kill_switches": switches,
            "haiku": {"used_today": used, "daily_cap": cfg["haiku_cap"]},
            "local_slots": {"in_use": local_in, "cap": cfg["local_cap"]},
            "haiku_slots": {"in_use": haiku_in, "cap": cfg["haiku_slot_cap"]},
            "gpu": gpu,
            "executor": {"alive": executor_alive, "ts": hb},
            "source_errors": errors,
            "handoffs": hand,
        },
        "repos": sorted(repos.values(), key=lambda r: (r["repo"] == UNASSIGNED, r["repo"])),
        "commands": {"recent": command_log(cfg, now)},
    }
