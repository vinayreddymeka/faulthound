"""Top 5 chunks for a question, by cosine similarity over the saved vectors.

Usage: uv run python search.py [heading|fixed] "question"
"""

import json
import sys
from pathlib import Path

import numpy as np

from llm import embed
from similarity import cosine_similarity

INDEX = Path("data/index")


def load(method):
    meta = json.loads((INDEX / f"{method}.json").read_text())
    return meta["chunks"], np.load(INDEX / f"{method}.npy")


def search(question, method="heading", k=5):
    chunks, vectors = load(method)
    q = embed([f"search_query: {question}"])[0]
    scores = [cosine_similarity(q, v) for v in vectors]
    best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:k]
    return [(scores[i], chunks[i]) for i in best]


if __name__ == "__main__":
    method, question = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("heading", sys.argv[1])
    for score, c in search(question, method):
        print(f"{score:.3f}  {c['source_file']} | {c['heading']}")
        print(f"       {c['text'][:160]!r}")
