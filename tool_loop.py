"""A tool-calling loop by hand: the model asks, our code runs the tool, the result goes back."""

import sys
import time
from datetime import datetime, timezone

from llm import DEFAULT_MODEL, complete

MAX_STEPS = 5
TIME_LIMIT_S = 180

FAKE_DOCS = {
    "restart": "Compose: set `restart: unless-stopped` on a service to restart it unless stopped by hand.",
    "log": "Run `docker logs --tail 100 <container>` to see a container's last 100 log lines.",
    "rate": "PromQL rate(v[5m]) gives the per-second average increase of a counter over 5 minutes.",
}


def get_time() -> str:
    """Current UTC time in ISO 8601."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def search_docs(query: str) -> str:
    """Search the Docker and Prometheus docs.

    Args:
        query: what to look for, a few words
    """
    if not isinstance(query, str) or not 2 <= len(query) <= 200:
        raise ValueError("query must be a string of 2 to 200 characters")
    hits = [text for word, text in FAKE_DOCS.items() if word in query.lower()]
    return "\n".join(hits) or "No matching pages."


TOOLS = {"get_time": get_time, "search_docs": search_docs}
ALLOWED_ARGS = {"get_time": set(), "search_docs": {"query"}}


def run_tool(name, args):
    # The model only proposes a call; what may run, with which arguments, is decided here.
    if name not in TOOLS:
        return f"error: unknown tool {name!r}"
    if set(args) != ALLOWED_ARGS[name]:
        return f"error: {name} takes {sorted(ALLOWED_ARGS[name])}, got {sorted(args)}"
    try:
        return str(TOOLS[name](**args))
    except Exception as e:
        # Sent back as the result, so the model can try something else.
        return f"error: {e}"


def ask(question, *, model=DEFAULT_MODEL, client=None, max_steps=MAX_STEPS, time_limit=TIME_LIMIT_S):
    messages = [{"role": "user", "content": question}]
    deadline = time.monotonic() + time_limit
    for _ in range(max_steps):
        if time.monotonic() > deadline:
            return "Stopped: time limit reached.", messages
        reply = complete(messages, model=model, tools=list(TOOLS.values()), client=client).message
        messages.append(reply)
        if not reply.tool_calls:
            return reply.content, messages
        for call in reply.tool_calls:
            result = run_tool(call.function.name, dict(call.function.arguments or {}))
            print(f"  tool {call.function.name}({dict(call.function.arguments or {})}) -> {result[:80]}")
            messages.append({"role": "tool", "tool_name": call.function.name, "content": result})
    return "Stopped: step limit reached.", messages


if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "What time is it, and how do I see a container's last 100 log lines?"
    print(ask(q)[0])
