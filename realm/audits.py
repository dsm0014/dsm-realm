"""audits.py - the two audit files the realm reads, and what one audit entry says about its workers. Standard library only."""


def merge(audit, maint_audit):
    """The swarm audit plus the maintainer CronJob's events ($MAINT_STATE/audit.jsonl: run, merge, close, merge-demotion, each with
    repo), oldest first by ts. Without maintainer events the swarm audit is returned as it is (sorted is stable: ties keep file order)."""
    events = [e for e in maint_audit if e.get("event")]
    if not events:
        return audit
    return sorted(audit + events, key=lambda e: e.get("ts") if isinstance(e.get("ts"), (int, float)) and not isinstance(e.get("ts"), bool) else 0)


def sole_worker(e):
    """'haiku' or 'chat' when the audit entry counts calls to only that worker, else None (none, both, or not counted)."""
    chat, haiku = e.get("chat_calls"), e.get("haiku_calls")
    if not all(isinstance(n, int) and not isinstance(n, bool) for n in (chat, haiku)):
        return None
    if haiku > 0 and chat == 0:
        return "haiku"
    if chat > 0 and haiku == 0:
        return "chat"
    return None
