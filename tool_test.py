"""Can a small local model pick the right tool? 10 questions, 4 stub tools.

Pass: at least 8 of 10 right (tool and arguments) at 20 s or less per call.
Usage: uv run python tool_test.py [model[@think] ...]
"""

import statistics
import subprocess
import sys
import time
from pathlib import Path

from llm import complete

SERVICES = ["payments", "checkout", "orders", "inventory", "auth"]


def _tool(name, description, properties, required):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required}}}


TOOLS = [
    _tool("get_status", "Is a service up or down right now, and since when.",
          {"service": {"type": "string", "enum": SERVICES}}, ["service"]),
    _tool("get_metric", "Current value of one metric for a service.",
          {"service": {"type": "string", "enum": SERVICES},
           "metric": {"type": "string", "enum": ["error_rate", "p95_latency_ms", "requests_per_second"]}},
          ["service", "metric"]),
    _tool("get_logs", "Recent log lines for a service, filtered by level.",
          {"service": {"type": "string", "enum": SERVICES},
           "level": {"type": "string", "enum": ["error", "warning", "info"]},
           "limit": {"type": "integer", "description": "How many lines, default 20"}},
          ["service", "level"]),
    _tool("search_docs", "Search the Docker and Prometheus documentation.",
          {"query": {"type": "string"}}, ["query"]),
]

SYSTEM = ("You are an on-call assistant for a small online shop. Use a tool when the question needs "
          "live data about a service or the Docker/Prometheus docs. Answer general questions directly.")

# (question, expected tool or None, expected args; for search_docs, words the query must contain)
CASES = [
    ("Is payments up?", "get_status", {"service": "payments"}),
    ("Show me checkout's last errors", "get_logs", {"service": "checkout", "level": "error"}),
    ("What's the p95 latency on orders right now?", "get_metric", {"service": "orders", "metric": "p95_latency_ms"}),
    ("How many requests per second is inventory serving?", "get_metric",
     {"service": "inventory", "metric": "requests_per_second"}),
    ("Is the error rate on payments climbing?", "get_metric", {"service": "payments", "metric": "error_rate"}),
    ("Any warnings in the auth logs?", "get_logs", {"service": "auth", "level": "warning"}),
    ("Is checkout healthy at the moment?", "get_status", {"service": "checkout"}),
    ("How do I set a restart policy for a container in Docker Compose?", "search_docs", {"query": ["restart"]}),
    ("What does p95 mean?", None, {}),
    ("In one sentence, what's the difference between a log and a metric?", None, {}),
]


def score(call, want_tool, want_args):
    """Returns (right tool, right args)."""
    if want_tool is None:
        return call is None, call is None
    if call is None or call.function.name != want_tool:
        return False, False
    args = call.function.arguments or {}
    for key, want in want_args.items():
        got = str(args.get(key, "")).lower()
        if isinstance(want, list):
            if not all(w in got for w in want):
                return True, False
        elif got != want:
            return True, False
    return True, True


def run(model, think):
    subprocess.run(["ollama", "stop", model], capture_output=True)
    complete([{"role": "user", "content": "hi"}], model=model, think=think, quiet=True)  # load, untimed

    rows = []
    for question, want_tool, want_args in CASES:
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
        start = time.perf_counter()
        r = complete(messages, model=model, tools=TOOLS, think=think, quiet=True)
        seconds = time.perf_counter() - start
        calls = r.message.tool_calls or []
        first = calls[0] if calls else None
        tool_ok, args_ok = score(first, want_tool, want_args)
        got = f"{first.function.name}({dict(first.function.arguments)})" if first else "(answered)"
        rows.append((question, got, tool_ok, args_ok, seconds))
        print(f"  {'OK ' if args_ok else 'BAD'} {seconds:5.1f}s  {question}  ->  {got}")
    subprocess.run(["ollama", "stop", model], capture_output=True)
    return rows


def main(settings):
    summary = []
    for setting in settings:
        model, _, think = setting.partition("@")
        think = think == "think"
        label = f"{model} (thinking {'on' if think else 'off'})"
        print(label)
        rows = run(model, think)
        times = [r[4] for r in rows]
        right = sum(r[3] for r in rows)
        passed = right >= 8 and statistics.mean(times) <= 20
        summary.append((label, sum(r[2] for r in rows), right, statistics.mean(times), max(times), passed, rows))

    lines = [f"Run {time.strftime('%Y-%m-%d %H:%M')} on this Mac (Intel i7-9750H, 16 GB, CPU only), temperature 0.", "",
             "| Model | Right tool | Right tool + args | Avg s/call | Max s/call | Pass |",
             "|---|---|---|---|---|---|"]
    for label, tools_ok, right, avg, mx, passed, _ in summary:
        lines.append(f"| {label} | {tools_ok}/10 | {right}/10 | {avg:.1f} | {mx:.1f} | {'yes' if passed else 'no'} |")
    for label, *_, rows in summary:
        misses = [f"- {q} → {got}" for q, got, _, ok, _ in rows if not ok]
        if misses:
            lines += ["", f"Misses, {label}:", *misses]
    out = Path("results/model_test.md")
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1:] or ["qwen3:4b-instruct", "qwen3.5:4b", "llama3.2:3b", "qwen3:1.7b", "qwen3:1.7b@think"])
