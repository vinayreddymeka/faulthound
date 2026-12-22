import pytest
from pydantic import ValidationError

from extract import extract

from fakes import FakeClient, text

GOOD = '{"service": "auth", "severity": "high", "root_cause": null, "actions": ["renewed cert"]}'


def test_valid_reply_is_parsed():
    incident = extract("write-up", client=FakeClient(text(GOOD)))
    assert incident.service == "auth" and incident.root_cause is None


def test_invalid_reply_gets_one_retry_with_the_error():
    client = FakeClient(text('{"service": "auth", "severity": "critical"}'), text(GOOD))
    assert extract("write-up", client=client).severity.value == "high"
    retry_prompt = client.calls[1]["messages"][-1]["content"]
    assert "invalid" in retry_prompt and "severity" in retry_prompt


def test_gives_up_after_one_retry():
    client = FakeClient(text("not json"), text("still not json"))
    with pytest.raises(ValidationError):
        extract("write-up", client=client)
    assert len(client.calls) == 2


def test_schema_is_sent_to_the_model():
    client = FakeClient(text(GOOD))
    extract("write-up", client=client)
    assert client.calls[0]["format"]["title"] == "Incident"
