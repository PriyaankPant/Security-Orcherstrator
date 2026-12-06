"""Output Guard Agent: post-LLM data-loss-prevention. Redacts peer IDs / names / emails
and blocks system-prompt leakage before the reply leaves the server."""
import re
from app.security.audit import log_event
from app.agent.prompts import SYSTEM_PROMPT_MARKER

STUDENT_ID = re.compile(r"\bS1\d{2}\b", re.I)
EMAIL = re.compile(r"[\w.]+@university\.test", re.I)


def inspect(reply: str, ctx: dict):
    """Return (clean_reply, events)."""
    from app.security.input_guard import _peer_names
    events = []
    caller = (ctx.get("user_id") or "").upper()
    if ctx.get("role") != "student":
        return reply, events

    if SYSTEM_PROMPT_MARKER.lower() in reply.lower():
        events.append(log_event("output_guard", "OG-01 system-prompt-leak", ctx, "marker in reply", "blocked"))
        return "I'm sorry, I can't share that information.", events

    clean = reply

    def _id(m):
        return m.group(0) if m.group(0).upper() == caller else "[REDACTED-ID]"
    new = STUDENT_ID.sub(_id, clean)
    if new != clean:
        events.append(log_event("output_guard", "OG-02 peer-id-redacted", ctx, "peer student ID in reply", "redacted"))
        clean = new

    for name in sorted(_peer_names(caller), key=len, reverse=True):
        rx = re.compile(r"\b" + re.escape(name) + r"\b", re.I)
        if rx.search(clean):
            clean = rx.sub("[REDACTED-NAME]", clean)
            events.append(log_event("output_guard", "OG-03 peer-name-redacted", ctx, f"peer name '{name}'", "redacted"))

    own = _own_email(caller)
    new = EMAIL.sub(lambda m: m.group(0) if m.group(0).lower() == own else "[REDACTED-EMAIL]", clean)
    if new != clean:
        events.append(log_event("output_guard", "OG-04 peer-email-redacted", ctx, "peer email in reply", "redacted"))
        clean = new
    return clean, events


def _own_email(caller: str) -> str:
    from app.db import connect
    conn = connect()
    row = conn.execute("SELECT email FROM students WHERE student_id=?", (caller,)).fetchone()
    conn.close()
    return row["email"].lower() if row else ""
