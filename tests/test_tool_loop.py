import tool_loop
from tool_loop import ask, run_tool

from fakes import FakeClient, text, tool_call


def test_runs_the_tool_and_sends_the_result_back():
    client = FakeClient(tool_call("search_docs", query="container logs"), text("Use docker logs --tail 100."))
    answer, messages = ask("How do I see logs?", client=client)
    assert answer == "Use docker logs --tail 100."
    tool_msg = messages[2]
    assert tool_msg["role"] == "tool" and "docker logs --tail 100" in tool_msg["content"]


def test_bad_argument_goes_back_as_an_error():
    client = FakeClient(tool_call("search_docs", query="x"), text("Sorry."))
    _, messages = ask("q", client=client)
    assert messages[2]["content"].startswith("error: query must be")


def test_unexpected_argument_is_refused_before_running():
    assert run_tool("search_docs", {"query": "logs", "path": "/etc/passwd"}).startswith("error: search_docs takes")


def test_unknown_tool_is_refused():
    assert run_tool("delete_everything", {}) == "error: unknown tool 'delete_everything'"


def test_failing_tool_is_reported_and_the_loop_recovers(monkeypatch):
    def broken(query):
        raise TimeoutError("docs index unavailable")
    monkeypatch.setitem(tool_loop.TOOLS, "search_docs", broken)
    client = FakeClient(tool_call("search_docs", query="logs"), text("The docs are down, try later."))
    answer, messages = ask("q", client=client)
    assert messages[2]["content"] == "error: docs index unavailable"
    assert answer == "The docs are down, try later."


def test_stops_after_the_step_limit():
    client = FakeClient(*[tool_call("get_time") for _ in range(10)])
    answer, _ = ask("q", client=client)
    assert answer == "Stopped: step limit reached."
    assert len(client.calls) == 5


def test_stops_at_the_time_limit():
    client = FakeClient(*[tool_call("get_time") for _ in range(10)])
    answer, _ = ask("q", client=client, time_limit=-1)
    assert answer == "Stopped: time limit reached."
    assert client.calls == []
