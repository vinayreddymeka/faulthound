import httpx
import pytest

import llm

from fakes import text


class Flaky:
    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def chat(self, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise httpx.ConnectError("connection refused")
        return text("ok")


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)


def test_retries_when_ollama_is_unreachable():
    client = Flaky(failures=2)
    assert llm.complete([], client=client, quiet=True).message.content == "ok"
    assert client.calls == 3


def test_gives_up_after_max_attempts():
    client = Flaky(failures=10)
    with pytest.raises(httpx.ConnectError):
        llm.complete([], client=client, quiet=True)
    assert client.calls == llm.MAX_ATTEMPTS


def test_defaults_are_temperature_0_and_8k_context():
    class Spy(Flaky):
        def chat(self, **kwargs):
            self.kwargs = kwargs
            return text("ok")
    client = Spy(0)
    llm.complete([], client=client, quiet=True, num_predict=50)
    assert client.kwargs["options"] == {"temperature": 0, "num_ctx": 8192, "num_predict": 50}
