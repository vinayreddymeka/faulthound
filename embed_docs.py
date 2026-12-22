"""Embed the chunks and save them, so search never embeds a document twice.

Usage: uv run python embed_docs.py [heading|fixed] [max_files]
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

from chunk import METHODS, load_docs
from llm import EMBED_MODEL, embed

INDEX = Path("data/index")


def doc_text(chunk):
    # The heading path goes in with the text: "Compose > Restart policy" says a lot about a short chunk.
    return f"search_document: {chunk['heading']}\n{chunk['text']}"


def build(method, max_files=None):
    docs = load_docs()
    if max_files:
        # Every nth file, so a small run still covers both Prometheus and Docker.
        step = max(len(docs) // max_files, 1)
        docs = docs[::step][:max_files]
    chunks = METHODS[method](docs)

    start = time.perf_counter()
    vectors = embed([doc_text(c) for c in chunks])
    seconds = time.perf_counter() - start

    INDEX.mkdir(parents=True, exist_ok=True)
    np.save(INDEX / f"{method}.npy", vectors)
    (INDEX / f"{method}.json").write_text(json.dumps({"model": EMBED_MODEL, "chunks": chunks}))
    print(f"{method}: {len(docs)} files, {len(chunks)} chunks, {seconds:.0f}s "
          f"({seconds / max(len(chunks), 1):.2f}s per chunk, cached ones are free)")


if __name__ == "__main__":
    method = sys.argv[1] if len(sys.argv) > 1 else "heading"
    build(method, int(sys.argv[2]) if len(sys.argv) > 2 else None)
