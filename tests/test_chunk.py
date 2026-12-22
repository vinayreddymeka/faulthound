from chunk import _sections, _windows, by_heading, fixed_size


def test_sibling_headings_replace_each_other():
    body = "intro words\n## A\na text\n### A1\nsub\n## B\nb text"
    headings = [h for h, _ in _sections("Title", body)]
    assert headings == ["Title", "Title > A", "Title > A > A1", "Title > B"]


def test_hash_inside_code_is_not_a_heading():
    body = "## Run\n```sh\n# a comment\necho hi\n```"
    assert [h for h, _ in _sections("T", body)] == ["T", "T > Run"]


def test_windows_overlap():
    words = [str(i) for i in range(250)]
    parts = [p.split() for p in _windows(words, 200, 30)]
    assert len(parts) == 2 and parts[1][0] == "170" and parts[1][-1] == "249"


def test_short_sections_join_the_next_one():
    body = "## Tiny\nfew words\n## Real\n" + "word " * 40
    chunks = by_heading([("f.md", "T", body)])
    assert len(chunks) == 1 and chunks[0]["text"].startswith("few words")


def test_fixed_size_keeps_the_source():
    chunks = fixed_size([("f.md", "T", "word " * 300)])
    assert {c["source_file"] for c in chunks} == {"f.md"} and len(chunks) == 2
