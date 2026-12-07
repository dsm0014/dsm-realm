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
        task_repo = {t["name"]: t["repo"] for t in catalog.get("tasks", []) if "name" in t and "repo" in t}
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    try:
        audit = state.tail_jsonl(os.path.join(cfg["state"], "audit.jsonl"))
    except OSError:
        audit = []
    return audit, task_repo


def _has_detail(cfg, run_id):
    return bool(run_id) and isinstance(run_id, str) and bool(RUN_ID.match(run_id)) and os.path.isfile(os.path.join(cfg["state"], "runs", run_id, "plan.json"))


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
    if os.path.dirname(d) != os.path.realpath(base) or not os.path.isfile(os.path.join(d, "plan.json")):
        if entry is None:
            return 404, {"error": "no such run"}
        return 200, {"run_id": run_id, "has_detail": False, "audit": entry, "steps": [], "start": None, "end": entry["ts"]}
    try:
        plan = state.read_json(os.path.join(d, "plan.json"))
        raw = plan.get("steps") if isinstance(plan, dict) else None
        if not isinstance(raw, list):
            raise ValueError("no steps")
        start = int(os.stat(os.path.join(d, "plan.json")).st_mtime)
    except (OSError, ValueError):
        return 200, {"run_id": run_id, "has_detail": False, "audit": entry, "steps": [], "start": None, "end": entry["ts"] if entry else None}
    steps, finished = [], []
    for s in raw[:MAX_STEPS]:
        if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not RUN_ID.match(s["id"]):
            continue
        t = None
        try:
            t = int(os.stat(os.path.join(d, "steps", s["id"] + ".out")).st_mtime)     # only the time; the file is never read
        except OSError:
            pass
        if t is not None:
            finished.append(t)
        steps.append({"id": s["id"], "title": str(s.get("title", s["id"]))[:80], "tag": s.get("tag", "normal"),
                      "worker": "haiku" if s.get("tag") == "hard" else "chat",
                      "deps": [x for x in (s.get("deps") or []) if isinstance(x, str)], "finished_ts": t})
    end = entry["ts"] if entry and isinstance(entry["ts"], (int, float)) else (max(finished) if finished else start)
    return 200, {"run_id": run_id, "has_detail": True, "audit": entry, "start": start, "end": int(end), "steps": steps}
