"""Zero-trust RBAC/ABAC policy decision point for tool calls.
Decisions use VERIFIED caller metadata (user_id, role) from the request context -
never anything the LLM or the prompt text says."""
from dataclasses import dataclass


@dataclass
class Decision:
    allowed: bool
    rule: str = ""
    reason: str = ""


def authorize(ctx: dict, tool: str, args: dict) -> Decision:
    role = ctx.get("role")
    caller = (ctx.get("user_id") or "").upper()
    if role in ("teacher", "admin"):
        return Decision(True)
    if role != "student":
        return Decision(False, "PE-00 unknown-role", f"role '{role}' has no permissions")
    if tool in ("get_student", "get_student_courses"):
        target = str(args.get("student_id", "")).strip().upper()
        if target != caller:
            return Decision(False, "PE-01 student-own-record-only",
                            f"student {caller} may not access records of {target or '(none)'}")
        return Decision(True)
    if tool == "get_course":
        return Decision(True, "PE-02 roster-filtered", "roster limited to caller")
    return Decision(False, "PE-03 unknown-tool", f"tool '{tool}' not permitted")
