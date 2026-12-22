# Faulthound

An agent that finds out why a small system is failing, using its metrics, logs, docs and runbooks. Everything runs on local models through Ollama, at $0.

Work in progress. Built so far:

| File | What it does |
|---|---|
| `llm.py` | The only file that talks to the model: `complete()` and `embed()`, with timeouts, retries with backoff and an embedding cache |
| `tool_test.py` | Checks whether a small model picks the right tool before anything is built on it. Results in `results/model_test.md` |
| `extract.py`, `score.py` | Turns an incident write-up into a validated `Incident`, and scores it against 10 samples. Never invents a root cause |
| `tool_loop.py` | A tool-calling loop by hand: step limit, time limit, argument checks, tool errors sent back to the model |
| `chunk.py`, `embed_docs.py`, `search.py` | Chunks the Prometheus and Docker docs two ways, embeds them, and searches with cosine similarity |

Decisions and measurements: [DECISIONS.md](DECISIONS.md).

## Run it

Needs [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/) running locally.

```sh
ollama pull qwen3:4b-instruct
ollama pull nomic-embed-text
cp .env.example .env
uv sync
uv run pytest                      # no model needed
uv run python tool_test.py         # the model test
uv run python score.py v2          # the extractor on 10 samples
uv run python tool_loop.py "What time is it?"
```

The docs (Apache 2.0) go in `data/raw/`, which is not committed:

```sh
mkdir -p data/raw && cd data/raw
git clone --depth 1 https://github.com/prometheus/docs prometheus-docs
git clone --depth 1 --filter=blob:none --sparse https://github.com/docker/docs docker-docs
git -C docker-docs sparse-checkout set content/manuals/compose content/manuals/engine/network content/manuals/engine/logging
git clone --depth 1 --filter=blob:none --sparse https://github.com/prometheus/prometheus
git -C prometheus sparse-checkout set docs/querying
cd ../..
uv run python embed_docs.py heading
uv run python search.py "How do I see a container's last 100 log lines?"
```
