"""Tests for feature extraction."""

from logsentinel.features import LogVectorizer, template_of, token_entropy
from logsentinel.parser import parse_line


def test_template_collapses_numbers_and_hex():
    a = template_of("request id=0xabc123 took 42ms")
    b = template_of("request id=0xdeadbeef took 7ms")
    assert a == b


def test_template_of_preserves_words():
    assert "connection pool exhausted" in template_of("connection pool exhausted after 30s")


def test_token_entropy_ordering():
    ordered = "the the the the the the the the"
    chaotic = "x9Q# aK2p z01W qR8s"
    assert token_entropy(ordered) < token_entropy(chaotic)


def test_token_entropy_empty():
    assert token_entropy("") == 0.0


def test_vectorizer_template_rarity_grows():
    vec = LogVectorizer()
    line = parse_line("2026-02-01T10:00:00 [INFO] worker heartbeat ok")
    first = vec.transform(line)[0]
    vec.fit_reset()
    second_pass = [vec.transform(line)[0] for _ in range(3)]
    # template_seen feature is log1p(seen): first occurrence is 0
    assert first == 0.0
    assert second_pass[0] == 0.0
    assert second_pass[1] > 0.0


def test_level_weight_reflected():
    vec = LogVectorizer()
    low = vec.transform(parse_line("2026-02-01T10:00:00 [DEBUG] tick"))[2]
    high = vec.transform(parse_line("2026-02-01T10:00:00 [CRITICAL] disk failure"))[2]
    assert high > low


def test_transform_many_length():
    vec = LogVectorizer()
    lines = [parse_line(f"2026-02-0{i+1}T10:00:00 [INFO] msg {i}") for i in range(5)]
    rows = vec.transform_many(lines)
    assert len(rows) == 5
    assert all(len(row) == 5 for row in rows)