"""Read-only run history (spec 11): the repository's recent runs from the audit, and one run's plan with the time each step finished.
Nothing outside $SWARM_STATE/runs/<run_id> is read, and step output files are never returned, only their modification times."""
import os, re

from . import state

RUN_ID = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}/[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
MAX_RUNS = 50
MAX_STEPS = 200


def _audit_and_tasks(cfg):
    task_repo = {}
    try:
        catalog = state.read_json(os.path.join(cfg["spool"], "catalog.json"))
        task_repo = state.task_repo_map(catalog)
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    try:
        audit = state.tail_jsonl(os.path.join(cfg["state"], "audit.jsonl"))
    except OSError:
        audit = []
    return audit, task_repo


def _has_detail(cfg, run_id):
    """A run has detail when its directory holds a plan or at least one finished step's output (repo-work runs keep only the outputs)."""
    if not run_id or not isinstance(run_id, str) or not RUN_ID.match(run_id):
        return False
    d = os.path.join(cfg["state"], "runs", run_id)
    if os.path.isfile(os.path.join(d, "plan.json")):
        return True
    try:
        return any(f.endswith(".out") for f in os.listdir(os.path.join(d, "steps")))
    except OSError:
        return False


def list_runs(cfg, repo):
    """(status, body): the repo's runs newest first, at most MAX_RUNS. 400 for a malformed repo name."""
    if not isinstance(repo, str) or not REPO.match(repo):
        return 400, {"error": "bad repo"}
    audit, task_repo = _audit_and_tasks(cfg)
    rows = []
    for e in audit:
        if e.get("event") or not e.get("run_id"):
            continue                                              # maintainer events and entries without a run are not runs
        if state.repo_for_entry(e, task_repo) != repo:
            continue
        r = state.entry_to_recent(e)
        rows.append({"run_id": str(r["run_id"])[:100], "task": r["task"], "status": r["status"], "reason": r["reason"], "ts": r["ts"], "seconds": r["seconds"],
                     "chat_calls": r["chat_calls"], "haiku_calls": r["haiku_calls"], "dry_run": r["dry_run"], "pr_url": r["pr_url"],
                     "has_detail": _has_detail(cfg, str(r["run_id"]))})
    rows.sort(key=lambda r: r["ts"] if isinstance(r["ts"], (int, float)) else 0, reverse=True)
    return 200, {"repo": repo, "runs": rows[:MAX_RUNS]}


def run_detail(cfg, run_id):
    """(status, body): the plan and the time each step finished, or the audit entry alone when the directory is gone."""
    if not isinstance(run_id, str) or not RUN_ID.match(run_id) or run_id in (".", ".."):
        return 400, {"error": "bad run id"}
    audit, task_repo = _audit_and_tasks(cfg)
    entry = next((state.entry_to_recent(e) for e in reversed(audit) if e.get("run_id") == run_id and not e.get("event")), None)
    base = os.path.join(cfg["state"], "runs")
    d = os.path.realpath(os.path.join(base, run_id))
    if os.path.dirname(d) != os.path.realpath(base) or not os.path.isdir(d):
        if entry is None:
            return 404, {"error": "no such run"}
        return 200, {"run_id": run_id, "has_detail": False, "audit": entry, "steps": [], "start": None, "end": entry["ts"]}
    plan_path = os.path.join(d, "plan.json")
    raw, plan_known = None, False
    if os.path.isfile(plan_path):
        try:
            plan = state.read_json(plan_path)
            raw = plan.get("steps") if isinstance(plan, dict) else None
            plan_known = isinstance(raw, list)
        except (OSError, ValueError):
            raw = None
    audit_entry = next((e for e in reversed(audit) if e.get("run_id") == run_id and not e.get("event")), None) or {}
    if plan_known:
        start = int(os.stat(plan_path).st_mtime)
    else:
        raw, start = _steps_from_outputs(d), None                     # repo-work runs keep no plan: the steps are the output files
        if not raw:
            return 200, {"run_id": run_id, "has_detail": False, "audit": entry, "steps": [], "start": None, "end": entry["ts"] if entry else None}
        secs, ts = audit_entry.get("seconds"), audit_entry.get("ts")
        if isinstance(secs, (int, float)) and isinstance(ts, (int, float)):
            start = int(ts - secs)                                      # the audit entry is written at the end of the run
    steps, finished = [], []
    for s_ in raw[:MAX_STEPS]:
        if not isinstance(s_, dict) or not isinstance(s_.get("id"), str) or not RUN_ID.match(s_["id"]):
            continue
        t = s_.get("finished_ts") if not plan_known else None
        if plan_known:
            try:
                t = int(os.stat(os.path.join(d, "steps", s_["id"] + ".out")).st_mtime)        # only the time; the file is never read
            except OSError:
                t = None
        if t is not None:
            finished.append(t)
        if plan_known:
            steps.append({"id": s_["id"], "title": str(s_.get("title", s_["id"]))[:80], "tag": s_.get("tag", "normal"),
                          "worker": "haiku" if s_.get("tag") == "hard" else "chat",
                          "deps": [x for x in (s_.get("deps") or []) if isinstance(x, str)], "finished_ts": t})
        else:
            steps.append({"id": s_["id"], "title": s_["id"], "tag": None, "worker": None, "deps": [], "finished_ts": t})
    if start is None:
        start = min(finished) if finished else 0
    end = entry["ts"] if entry and isinstance(entry["ts"], (int, float)) else (max(finished) if finished else start)
    return 200, {"run_id": run_id, "has_detail": True, "plan_known": plan_known, "audit": entry, "start": int(start), "end": int(max(end, start)), "steps": steps}


def _steps_from_outputs(d):
    """Without a plan, the steps are the output files of the run, oldest first: id from the file name, finish time from its modification
    time (the file is never read). Workers, tags and dependencies are unknown."""
    sd = os.path.join(d, "steps")
    try:
        names = [f[:-4] for f in os.listdir(sd) if f.endswith(".out") and RUN_ID.match(f[:-4])]
    except OSError:
        return []
    rows = []
    for n in names:
        try:
            rows.append({"id": n, "finished_ts": int(os.stat(os.path.join(sd, n + ".out")).st_mtime)})
        except OSError:
            pass
    return sorted(rows, key=lambda r: (r["finished_ts"], r["id"]))
