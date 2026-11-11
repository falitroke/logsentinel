"""CLI smoke tests."""

import pytest

from logsentinel.cli import main

SAMPLE_LOG = """2026-03-01T10:00:01 [INFO] worker heartbeat ok
2026-03-01T10:00:02 [INFO] worker heartbeat ok
2026-03-01T10:00:03 [INFO] cache warm complete
2026-03-01T10:00:04 [INFO] worker heartbeat ok
2026-03-01T10:00:05 [INFO] scheduled backup started
2026-03-01T10:00:06 [INFO] worker heartbeat ok
2026-03-01T10:00:07 [INFO] worker heartbeat ok
2026-03-01T10:00:08 [INFO] connection accepted from 10.1.2.3
2026-03-01T10:00:09 [INFO] worker heartbeat ok
2026-03-01T10:00:10 [CRITICAL] unhandled 0xdeadbeef fault cascade after 918273ms
"""


@pytest.fixture
def sample_log(tmp_path):
    path = tmp_path / "app.log"
    path.write_text(SAMPLE_LOG, encoding="utf-8")
    return path


CLEAN_LOG = "\n".join(
    f"2026-03-01T10:00:{i:02d} [INFO] worker heartbeat ok" for i in range(20)
)


def test_score_clean_log_exit_zero(tmp_path):
    path = tmp_path / "clean.log"
    path.write_text(CLEAN_LOG, encoding="utf-8")
    assert main(["score", str(path), "--quiet"]) == 0


def test_score_anomalous_log_exit_one(sample_log):
    assert main(["score", str(sample_log), "--quiet"]) == 1


def test_fit_creates_model(sample_log, tmp_path):
    model = tmp_path / "m.json"
    code = main(["fit", str(sample_log), "--model", str(model), "--trees", "8", "--seed", "1"])
    assert code == 0
    assert model.exists()


def test_score_with_model_flag(sample_log, tmp_path):
    model = tmp_path / "m.json"
    main(["fit", str(sample_log), "--model", str(model), "--trees", "8"])
    assert main(["score", str(sample_log), "--model", str(model), "--quiet"]) == 1


def test_empty_file_returns_2(tmp_path):
    empty = tmp_path / "empty.log"
    empty.write_text("", encoding="utf-8")
    assert main(["score", str(empty), "--quiet"]) == 2