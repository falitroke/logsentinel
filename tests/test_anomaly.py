"""Tests for the isolation-forest anomaly detector."""

import pytest

from logsentinel.anomaly import AnomalyDetector, _avg_path_length
from logsentinel.parser import parse_line

NORMAL_LINES = [
    f"2026-03-{(i % 28) + 1:02d}T10:00:{i % 60:02d} [INFO] worker heartbeat ok"
    for i in range(40)
]

ANOMALOUS_LINES = [
    "2026-03-15T03:33:07 [CRITICAL] segfault in module 0xdeadbeef after 918273 retries",
    "2026-03-15T03:33:09 [ERROR] disk /dev/sdb1 unreadable: I/O error 0xffffffff",
    "2026-03-15T03:33:11 [FATAL] kernel panic: not syncing attempted 0x1234abcd x77",
]


def test_avg_path_length_positive():
    assert _avg_path_length(0) == 0.0
    assert _avg_path_length(2) == 1.0
    assert _avg_path_length(100) > 0


def test_detector_requires_fit():
    det = AnomalyDetector(n_trees=5)
    with pytest.raises(RuntimeError):
        det.score_line(parse_line("2026-03-01T00:00:00 [INFO] hi"))


def test_detector_scores_anomalies_higher():
    lines = [parse_line(l) for l in NORMAL_LINES]
    det = AnomalyDetector(n_trees=30, sample_size=64, seed=42)
    det.fit(lines)
    normal_scores = [det.score_line(parse_line(l)) for l in NORMAL_LINES[:10]]
    anomaly_scores = [det.score_line(parse_line(l)) for l in ANOMALOUS_LINES]
    assert max(anomaly_scores) > max(normal_scores)


def test_score_is_bounded():
    lines = [parse_line(l) for l in NORMAL_LINES]
    det = AnomalyDetector(n_trees=10, seed=1)
    det.fit(lines)
    for line in NORMAL_LINES + ANOMALOUS_LINES:
        s = det.score_line(parse_line(line))
        assert 0.0 <= s <= 1.0


def test_invalid_contamination():
    with pytest.raises(ValueError):
        AnomalyDetector(contamination=0.9)


def test_fit_empty_raises():
    with pytest.raises(ValueError):
        AnomalyDetector().fit([])


def test_save_and_load_roundtrip(tmp_path):
    lines = [parse_line(l) for l in NORMAL_LINES]
    det = AnomalyDetector(n_trees=8, seed=3)
    det.fit(lines)
    model = tmp_path / "model.json"
    det.save(model)
    loaded = AnomalyDetector.load(model)
    assert loaded.n_trees == 8
    assert loaded.seed == 3