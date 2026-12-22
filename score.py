"""Score the extractor on the 10 sample write-ups.

Usage: uv run python score.py [v1|v2] [model]
"""

import json
import sys
import time
from pathlib import Path

from extract import extract
from llm import DEFAULT_MODEL

FOLDER = Path("data-samples/incidents")


def main(prompt="v1", model=DEFAULT_MODEL):
    expected = json.loads((FOLDER / "expected.json").read_text())
    service_ok = severity_ok = 0
    invented, missed, failed = [], [], []
    start = time.perf_counter()

    for name, want in expected.items():
        try:
            got = extract((FOLDER / name).read_text(), prompt=prompt, model=model)
        except Exception as e:  # still invalid after the retry
            failed.append(f"{name}: {e}")
            continue
        service_ok += got.service == want["service"]
        severity_ok += got.severity.value == want["severity"]
        if want["root_cause"] is None and got.root_cause:
            invented.append(f"{name}: {got.root_cause}")
        if want["root_cause"] and not got.root_cause:
            missed.append(name)
        print(f"{name:28} {got.service:10} {got.severity.value:7} cause={got.root_cause!r}")
        print(f"{'':28} expected cause={want['root_cause']!r}")

    n = len(expected)
    print(f"\nprompt {prompt}, {model}, {time.perf_counter() - start:.0f}s")
    print(f"service {service_ok}/{n}, severity {severity_ok}/{n}, invalid after retry {len(failed)}")
    print(f"invented causes ({len(invented)}, should be 0):", *invented, sep="\n  ")
    print(f"stated causes it missed ({len(missed)}):", *missed, sep="\n  ")
    for f in failed:
        print("  failed:", f)


if __name__ == "__main__":
    main(*sys.argv[1:])
