"""Turn a raw incident write-up into a validated Incident."""

import sys
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, ValidationError

from llm import DEFAULT_MODEL, complete


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Incident(BaseModel):
    service: str
    severity: Severity
    root_cause: str | None
    actions: list[str]


SYSTEM = """You extract facts from incident write-ups into JSON.
Use only what the write-up says. service is the one service name, lower case.
root_cause is the cause the write-up states as confirmed. If it says the cause is unknown,
suspected, unconfirmed or not given, root_cause must be null. Never guess a cause.
actions lists what the team did or will do, one short item each."""

# One worked example of the hard case: a suspected cause that was never confirmed.
EXAMPLE = [
    {"role": "user", "content": "Search was slow for an hour (severity: low). We think the new index "
                                "might be to blame but couldn't reproduce it. Actions: added a latency alert."},
    {"role": "assistant", "content": '{"service": "search", "severity": "low", "root_cause": null, '
                                     '"actions": ["added a latency alert"]}'},
]

PROMPTS = {
    "v1": [{"role": "system", "content": SYSTEM}],
    "v2": [{"role": "system", "content": SYSTEM}, *EXAMPLE],
}


def extract(text: str, *, prompt="v1", model=DEFAULT_MODEL, client=None) -> Incident:
    messages = [*PROMPTS[prompt], {"role": "user", "content": text}]
    schema = Incident.model_json_schema()
    reply = complete(messages, model=model, format=schema, client=client, quiet=True).message.content
    try:
        return Incident.model_validate_json(reply)
    except ValidationError as e:
        # One retry: show the model its reply and what was wrong with it.
        messages += [{"role": "assistant", "content": reply},
                     {"role": "user", "content": f"That JSON is invalid:\n{e}\nReply again with valid JSON only."}]
        reply = complete(messages, model=model, format=schema, client=client, quiet=True).message.content
        return Incident.model_validate_json(reply)


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "data-samples/incidents/01-payments-pool.md")
    print(extract(path.read_text()).model_dump_json(indent=2))
