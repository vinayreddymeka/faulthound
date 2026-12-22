# Decisions

Newest last. Numbers are measured on this Mac: Intel i7-9750H, 16 GB, CPU only, Ollama 0.40.22, temperature 0.

## 1. Main model: qwen3:4b-instruct (21 Dec 2026)

The riskiest part of the project is a small local model picking the wrong tool, so I tested that first. `tool_test.py`: 10 questions, 4 stub tools (`get_status`, `get_metric`, `get_logs`, `search_docs`). Eight need a tool and two don't. Pass = at least 8/10 right tool and arguments, at 20 s or less per call (average).

| Model | Right tool | Right tool + args | Avg s/call | Max s/call | Pass |
|---|---|---|---|---|---|
| qwen3:4b-instruct (thinking off) | 9/10 | 9/10 | 8.2 | 21.5 | yes |
| qwen3.5:4b (thinking off) | 9/10 | 9/10 | 15.9 | 17.9 | yes |
| llama3.2:3b | 8/10 | 8/10 | 2.2 | 6.2 | yes |
| qwen3:1.7b (thinking off) | 9/10 | 9/10 | 3.0 | 11.4 | yes |
| qwen3:1.7b (thinking on) | 9/10 | 9/10 | 11.7 | 27.6 | yes |
| qwen3.5:4b (thinking on) | 9/10 | 9/10 | 29.0 | 51.4 | no |

- **Picked qwen3:4b-instruct** as the main model: tied for most right answers among the three candidates, and twice as fast as qwen3.5:4b. qwen3:1.7b stays as the fast model for quick loops.
- **Thinking didn't help.** Same score, 3–4× slower. It stays off.
- **llama3.2:3b is fast but reaches for a tool on everything**, including "What does p95 mean?". In an agent that's wasted steps.
- **The miss most models share:** "How do I set a restart policy in Docker Compose?" gets answered from memory instead of `search_docs`. The model already knows the answer, so it skips the docs. To fix when the agent is built: say in `search_docs`'s description that how-to and config questions must be checked against the docs.
- **Caveat:** 10 questions is a small sample; one question is 10 points. The scorecard on 20 incidents in January is the real test.
- The first call after a model loads is slower (10–14 s vs 3–5 s).

Removed `qwen3.5:4b` and `llama3.2:3b` after the test.

## 2. Extractor: schema-held JSON, one retry, null over a guess (21 Dec 2026)

`extract.py` sends `Incident.model_json_schema()` as `format`, validates with Pydantic, and on a bad reply sends the error back once. The system prompt says to leave `root_cause` null unless the write-up states it as confirmed. 10 sample write-ups; 3 have no confirmed cause (one has a suspected cause that was never confirmed).

| Prompt | Service | Severity | Invalid after retry | Invented causes | Stated causes missed | Time |
|---|---|---|---|---|---|---|
| v1: rules only | 9/10 | 10/10 | 0 | 0 | 2 (07, 08) | 104 s |
| v2: rules + one example of an unconfirmed cause | 9/10 | 10/10 | 0 | 0 | 1 (08) | 88 s |

- **Kept v2.** One example made the model more willing to state a cause that is there, without inventing one.
- **Service miss:** "inventory sync" for a job of the inventory service. A list of known services in the prompt or schema (an `enum`) would fix it.
- **08 is missed both times:** the cause is in a sentence that never says "cause" ("shipped with the staging client id"). On 07 v2 says "disk full", which is the symptom, not why it filled.
- **Erring toward null is the right side to fail on:** a missed cause is visible, an invented one is trusted.

## 3. Tool loop: our code decides what runs (21 Dec 2026)

`tool_loop.py`: at most 5 steps and 180 s. Arguments are checked against an allowlist before a tool runs, unknown tools are refused, and a tool's exception goes back to the model as its result, so it can recover. Tests use a fake client with the same `chat()` method, so all of them run in under a second without a model.

## 4. Chunking: by heading, capped at 400 words (21 Dec 2026)

153 files: Prometheus docs (70), PromQL pages from prometheus/prometheus (7), Docker Compose (46), networking (14) and logging (16). Embedded with `nomic-embed-text` (`search_document: ` prefix plus the heading path), searched with cosine similarity in NumPy.

| Chunking | Chunks | Median words | Embedding time, all files |
|---|---|---|---|
| By heading (`#`–`###`), sections over 400 words split into 200-word windows, under 15 words joined to the next | 1,593 | 121 | 475 s (0.30 s/chunk) |
| Fixed 200 words, 30-word overlap | 1,206 | 200 | 482 s (0.40 s/chunk) |

On 5 real questions both found the right file every time, with near-equal top scores. **Picked heading chunks:**
- The top hit names the exact section ("Bridge network driver > Differences between user-defined bridges and the default bridge"), which is what a citation needs on Day 4.
- Fixed chunks often fill the top 5 with overlapping pieces of one file; heading chunks spread across sections.
- The 400-word cap is there because Ollama's `nomic-embed-text` reads at most 2,048 tokens and cuts the rest silently.

**Gap found:** "How do I make a Compose service restart automatically?" finds nothing useful. `restart:` is documented in the Compose file reference (`content/reference/compose-file/`), outside the folders I took. Add it on Day 4 or 5, or the golden set will mark this as a retrieval failure.

Vectors are saved in `data/index/` and cached by content hash in `data/cache.sqlite`, so nothing is embedded twice.
