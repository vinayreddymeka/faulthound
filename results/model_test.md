Run 2026-12-21 19:38 on this Mac (Intel i7-9750H, 16 GB, CPU only), temperature 0.

| Model | Right tool | Right tool + args | Avg s/call | Max s/call | Pass |
|---|---|---|---|---|---|
| qwen3:4b-instruct (thinking off) | 9/10 | 9/10 | 8.2 | 21.5 | yes |
| qwen3.5:4b (thinking off) | 9/10 | 9/10 | 15.9 | 17.9 | yes |
| llama3.2:3b (thinking off) | 8/10 | 8/10 | 2.2 | 6.2 | yes |
| qwen3:1.7b (thinking off) | 9/10 | 9/10 | 3.0 | 11.4 | yes |
| qwen3:1.7b (thinking on) | 9/10 | 9/10 | 11.7 | 27.6 | yes |
| qwen3.5:4b (thinking on) | 9/10 | 9/10 | 29.0 | 51.4 | no |

Misses, qwen3:4b-instruct (thinking off):
- How do I set a restart policy for a container in Docker Compose? → (answered)

Misses, qwen3.5:4b (thinking off):
- What does p95 mean? → search_docs({'query': 'p95 latency definition'})

Misses, llama3.2:3b (thinking off):
- What does p95 mean? → search_docs({'query': 'p95'})
- In one sentence, what's the difference between a log and a metric? → search_docs({'query': 'What is the difference between a log and a metric?'})

Misses, qwen3:1.7b (thinking off):
- How do I set a restart policy for a container in Docker Compose? → (answered)

Misses, qwen3:1.7b (thinking on):
- How do I set a restart policy for a container in Docker Compose? → (answered)

Misses, qwen3.5:4b (thinking on):
- How do I set a restart policy for a container in Docker Compose? → (answered)
