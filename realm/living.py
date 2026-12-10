"""Living station (spec 23): what the audit says about pull requests and hand-offs between repositories. Standard library only.

Rule (spec 01): a value we cannot prove is None. A pull request is `open` only when the audit holds a run with a well-formed
https pull request URL and no later merge or close record for that number; a URL we cannot read gives state None (unknown),
never "open". A hand-off is only what the audit records as `{"event": "handoff", "from": repo, "to": repo, "ts": seconds}`."""
import re

PULL = re.compile(r"^https://[A-Za-z0-9.-]+/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/pull/([0-9]{1,9})$")
MAX_HANDOFFS = 20


def pr_infos(audit, repo_of):
    """{repo: {"state": "open"|"merged"|"closed"|None, "url", "number", "ts"}}: the newest PR each repo's runs opened.
    `audit` is oldest first; `repo_of(entry)` names the entry's repository. A later `merge`/`close` record for the same number ends it."""
    newest = {}
    for e in audit:
        url = e.get("pr_url")
        if e.get("event") or e.get("dry_run") or not isinstance(url, str) or not url:
            continue
        m = PULL.match(url)
        newest[repo_of(e)] = {"state": "open" if m else None, "url": url if m else None, "number": int(m.group(1)) if m else None, "ts": e.get("ts")}
    for e in audit:
        end = {"merge": "merged", "close": "closed"}.get(e.get("event"))
        info = newest.get(repo_of(e)) if end else None
        if info and info["number"] is not None and str(e.get("pr")) == str(info["number"]) and _after(e.get("ts"), info["ts"]):
            info["state"] = end
    return newest


def _after(ts, base):
    return isinstance(ts, (int, float)) and isinstance(base, (int, float)) and ts >= base


def handoffs(audit, known):
    """[{"from", "to", "ts"}] for the newest hand-off records between two known repositories (oldest first, at most MAX_HANDOFFS)."""
    out = []
    for e in audit:
        a, b, ts = e.get("from"), e.get("to"), e.get("ts")
        if e.get("event") == "handoff" and isinstance(a, str) and isinstance(b, str) and a != b and a in known and b in known \
                and isinstance(ts, (int, float)) and not isinstance(ts, bool):
            out.append({"from": a, "to": b, "ts": int(ts)})
    return out[-MAX_HANDOFFS:]
