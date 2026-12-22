"""The one place that talks to the model. Every other file calls complete() or embed()."""

import hashlib
import json
import random
import sqlite3
import time
from functools import cache
from pathlib import Path

import httpx
import numpy as np
import ollama
from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "qwen3:4b-instruct"
FAST_MODEL = "qwen3:1.7b"
EMBED_MODEL = "nomic-embed-text"

TIMEOUT_S = 120
MAX_ATTEMPTS = 4
CACHE_DB = Path("data/cache.sqlite")

# Ollama not running or too slow is worth retrying; a bad request is not.
RETRYABLE = (ConnectionError, httpx.ConnectError, httpx.TimeoutException)


@cache
def _client() -> ollama.Client:
    return ollama.Client(timeout=TIMEOUT_S)


@cache
def _can_think(model: str) -> bool:
    return "thinking" in (_client().show(model).capabilities or [])


def _with_retry(call):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return call()
        except RETRYABLE as e:
            if attempt == MAX_ATTEMPTS:
                raise
            # Exponential backoff with jitter: 1, 2, 4 s plus up to 1 s.
            wait = 2 ** (attempt - 1) + random.random()
            print(f"  ollama: {type(e).__name__}, retry {attempt}/{MAX_ATTEMPTS - 1} in {wait:.1f}s")
            time.sleep(wait)


def complete(messages, model=DEFAULT_MODEL, *, tools=None, format=None, think=False,
             client=None, quiet=False, **options):
    """One chat call. Returns ollama's ChatResponse (text in .message.content)."""
    client = client or _client()
    opts = {"temperature": 0, "num_ctx": 8192} | options
    kwargs = {"model": model, "messages": messages, "tools": tools, "format": format, "options": opts}
    # Sending think to a model without the capability is an error, so only send it when it can.
    if client is not _client() or _can_think(model):
        kwargs["think"] = think

    start = time.perf_counter()
    response = _with_retry(lambda: client.chat(**kwargs))
    seconds = time.perf_counter() - start
    if not quiet:
        print(f"  [{model}] in={response.prompt_eval_count} out={response.eval_count} {seconds:.1f}s")
    return response


def _cache():
    CACHE_DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(CACHE_DB)
    db.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector BLOB)")
    return db


def _key(model: str, text: str) -> str:
    return hashlib.sha256(f"{model}\n{text}".encode()).hexdigest()


def embed(texts: list[str], model=EMBED_MODEL, batch_size=32) -> np.ndarray:
    """Vectors for texts, one row each. Cached by content hash, so nothing is embedded twice.

    nomic-embed-text needs a task prefix: "search_document: " or "search_query: ". The caller adds it.
    """
    db = _cache()
    keys = [_key(model, t) for t in texts]
    found = {}
    for i in range(0, len(keys), 500):
        part = keys[i:i + 500]
        rows = db.execute(f"SELECT key, vector FROM embeddings WHERE key IN ({','.join('?' * len(part))})", part)
        found.update({k: np.frombuffer(v, dtype=np.float32) for k, v in rows})

    missing = [i for i, k in enumerate(keys) if k not in found]
    for start in range(0, len(missing), batch_size):
        idx = missing[start:start + batch_size]
        batch = [texts[i] for i in idx]
        response = _with_retry(lambda: _client().embed(model=model, input=batch))
        for i, vector in zip(idx, response.embeddings):
            v = np.asarray(vector, dtype=np.float32)
            found[keys[i]] = v
            db.execute("INSERT OR REPLACE INTO embeddings VALUES (?, ?)", (keys[i], v.tobytes()))
        db.commit()
    db.close()
    return np.vstack([found[k] for k in keys]) if keys else np.empty((0, 768), dtype=np.float32)


if __name__ == "__main__":
    prompt = [
        {"role": "system", "content": "You are an on-call engineer. Answer in two sentences."},
        {"role": "user", "content": "A service returns 503 after a deploy. What do you check first?"},
    ]
    for m in (DEFAULT_MODEL, FAST_MODEL):
        print(m, json.dumps(complete(prompt, model=m).message.content))
    print("embedding shape:", embed(["search_document: payments is not responding"]).shape)
