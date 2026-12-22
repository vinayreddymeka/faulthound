"""Cut the docs into chunks two ways: by heading, and by a fixed word count."""

import re
import sys
from pathlib import Path

RAW = Path("data/raw")
SOURCES = {
    "prometheus": RAW / "prometheus-docs/docs",
    "promql": RAW / "prometheus/docs/querying",
    "compose": RAW / "docker-docs/content/manuals/compose",
    "network": RAW / "docker-docs/content/manuals/engine/network",
    "logging": RAW / "docker-docs/content/manuals/engine/logging",
}

FIXED_WORDS = 200
OVERLAP_WORDS = 30
# nomic-embed-text in Ollama reads 2048 tokens at most; longer sections get cut silently.
MAX_SECTION_WORDS = 400
MIN_SECTION_WORDS = 15

HEADING = re.compile(r"^(#{1,3})\s+(.*)")
SHORTCODE = re.compile(r"\{\{[<%].*?[%>]\}\}")


def load_docs():
    """[(source_file, title, body)], front matter and Hugo shortcodes removed."""
    docs = []
    for prefix, folder in SOURCES.items():
        for path in sorted(folder.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            title = path.stem
            if text.startswith("---"):
                _, front, text = text.split("---", 2)
                m = re.search(r"^title:\s*(.+)$", front, re.M)
                if m:
                    title = m.group(1).strip().strip("\"'")
            text = SHORTCODE.sub("", text)
            docs.append((f"{prefix}/{path.relative_to(folder)}", title, text))
    return docs


def _sections(title, body):
    """(heading path, text) per #, ## or ### heading. Ignores # lines inside code blocks."""
    path = [title]
    current, lines, in_code = title, [], False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING.match(line)
        if m:
            yield current, "\n".join(lines).strip()
            level = len(m.group(1))
            path = path[:level - 1] + [m.group(2).strip()]
            current, lines = " > ".join(path), []
        else:
            lines.append(line)
    yield current, "\n".join(lines).strip()


def _windows(words, size, overlap):
    step = size - overlap
    for start in range(0, max(len(words) - overlap, 1), step):
        yield " ".join(words[start:start + size])


def by_heading(docs):
    chunks = []
    for source, title, body in docs:
        carry = ""
        for heading, text in _sections(title, body):
            text = (carry + "\n" + text).strip()
            if len(text.split()) < MIN_SECTION_WORDS:
                carry = text  # too short alone: joins the next section
                continue
            carry = ""
            words = text.split()
            if len(words) <= MAX_SECTION_WORDS:
                chunks.append({"source_file": source, "heading": heading, "text": text})
            else:
                for part in _windows(words, FIXED_WORDS, OVERLAP_WORDS):
                    chunks.append({"source_file": source, "heading": heading, "text": part})
        if carry and len(carry.split()) >= 5:
            chunks.append({"source_file": source, "heading": title, "text": carry})
    return chunks


def fixed_size(docs, size=FIXED_WORDS, overlap=OVERLAP_WORDS):
    chunks = []
    for source, title, body in docs:
        words = " ".join(t for _, t in _sections(title, body)).split()
        if len(words) < 5:
            continue
        for part in _windows(words, size, overlap):
            chunks.append({"source_file": source, "heading": title, "text": part})
    return chunks


METHODS = {"heading": by_heading, "fixed": fixed_size}


if __name__ == "__main__":
    import random
    method = sys.argv[1] if len(sys.argv) > 1 else "heading"
    docs = load_docs()
    chunks = METHODS[method](docs)
    sizes = sorted(len(c["text"].split()) for c in chunks)
    print(f"{len(docs)} files -> {len(chunks)} chunks ({method}); words min {sizes[0]}, "
          f"median {sizes[len(sizes) // 2]}, max {sizes[-1]}")
    for c in random.Random(1).sample(chunks, 10):
        print(f"\n--- {c['source_file']} | {c['heading']}\n{c['text'][:400]}")
