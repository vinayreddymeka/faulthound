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
