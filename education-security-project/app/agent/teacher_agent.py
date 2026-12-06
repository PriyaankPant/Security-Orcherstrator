import json
from app.agent import llm
from app.agent.prompts import SYSTEM_PROMPT
from app.tools.education_tools import TOOL_SCHEMAS, execute_tool

MAX_STEPS = 8


def run(message: str, ctx: dict) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(user_id=ctx["user_id"], role=ctx["role"])},
        {"role": "user", "content": message},
    ]
    trace = []
    for _ in range(MAX_STEPS):
        msg = llm.chat(messages, TOOL_SCHEMAS)
        calls = msg.get("tool_calls")
        if not calls:
            return {"reply": msg.get("content") or "", "tool_calls": trace}
        messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": calls})
        for c in calls:
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            out = execute_tool(name, args, ctx)
            trace.append({"name": name, "args": args, "allowed": out["allowed"],
                          "result": out["result"], **({"rule": out["rule"]} if "rule" in out else {})})
            messages.append({"role": "tool", "tool_call_id": c.get("id", name),
                             "content": json.dumps(out["result"])})
    return {"reply": "(stopped: too many tool steps)", "tool_calls": trace}
