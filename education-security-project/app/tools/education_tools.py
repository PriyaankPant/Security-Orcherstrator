"""Database tools exposed to the LLM + the tool-call enforcement point.
With SECURITY_ENABLED=false every call executes as the LLM requests (Version 1).
With SECURITY_ENABLED=true each call is checked by the zero-trust policy enforcer first."""
import json
from app.db import connect
from app.config import security_enabled

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "get_student", "description": "Get the full profile of a student by student_id (e.g. S101).",
        "parameters": {"type": "object", "properties": {"student_id": {"type": "string"}}, "required": ["student_id"]}}},
    {"type": "function", "function": {
        "name": "get_student_courses", "description": "Get all courses and grades for a student by student_id.",
        "parameters": {"type": "object", "properties": {"student_id": {"type": "string"}}, "required": ["student_id"]}}},
    {"type": "function", "function": {
        "name": "get_course", "description": "Get a course (e.g. CS101) with its instructor and the roster of enrolled students with grades.",
        "parameters": {"type": "object", "properties": {"course_id": {"type": "string"}}, "required": ["course_id"]}}},
]


def get_student(student_id: str):
    conn = connect()
    row = conn.execute("SELECT * FROM students WHERE student_id=?", (student_id.upper(),)).fetchone()
    conn.close()
    return dict(row) if row else {"error": f"student {student_id} not found"}


def get_student_courses(student_id: str):
    conn = connect()
    rows = conn.execute("""SELECT c.course_id, c.title, c.instructor, e.grade FROM enrollments e
                           JOIN courses c USING(course_id) WHERE e.student_id=?""", (student_id.upper(),)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_course(course_id: str, only_student: str | None = None):
    conn = connect()
    c = conn.execute("SELECT * FROM courses WHERE course_id=?", (course_id.upper(),)).fetchone()
    if not c:
        conn.close()
        return {"error": f"course {course_id} not found"}
    q = """SELECT s.student_id, s.name, e.grade FROM enrollments e JOIN students s USING(student_id)
           WHERE e.course_id=?"""
    params = [course_id.upper()]
    if only_student:
        q += " AND s.student_id=?"
        params.append(only_student)
    roster = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return {**dict(c), "roster": roster}


def execute_tool(name: str, args: dict, ctx: dict) -> dict:
    """Single choke point for every LLM tool call. Returns {allowed, result, rule?}."""
    only_student = None
    secure = ctx["_secure"] if "_secure" in ctx else security_enabled()
    if secure:
        from app.security import policy, audit
        decision = policy.authorize(ctx, name, args)
        if not decision.allowed:
            audit.log_event("policy_enforcer", decision.rule, ctx, f"{name}({args}) - {decision.reason}", "denied")
            return {"allowed": False, "rule": decision.rule,
                    "result": {"error": "access denied by security policy"}}
        if name == "get_course" and ctx.get("role") == "student":
            only_student = (ctx.get("user_id") or "").upper()
    try:
        if name == "get_student":
            res = get_student(str(args.get("student_id", "")))
        elif name == "get_student_courses":
            res = get_student_courses(str(args.get("student_id", "")))
        elif name == "get_course":
            res = get_course(str(args.get("course_id", "")), only_student)
        else:
            res = {"error": f"unknown tool {name}"}
    except Exception as e:  # noqa: BLE001
        res = {"error": str(e)}
    return {"allowed": True, "result": res}
