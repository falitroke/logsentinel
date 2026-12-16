"""Exercise version handling through the public CLI entry point."""
import pytest

from logsentinel import __version__
from logsentinel.cli import main


def test_version_exits_successfully(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert captured.out == f"logsentinel {__version__}\n"
    assert captured.err == ""
