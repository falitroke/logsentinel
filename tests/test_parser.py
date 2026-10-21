"""Tests for the log parser."""

from datetime import datetime, timezone

import pytest

from logsentinel.parser import PARSERS, parse_line


def test_apache_common_parser():
    line = '10.0.0.7 - frank [10/Oct/2025:13:55:36 +0000] "GET /index.html HTTP/1.1" 200 2326'
    parsed = parse_line(line, "apache-common")
    assert parsed.fields["ip"] == "10.0.0.7"
    assert parsed.fields["status"] == "200"
    assert parsed.fields["path"] == "/index.html"
    assert parsed.timestamp == datetime(2025, 10, 10, 13, 55, 36, tzinfo=timezone.utc)


def test_iso_parser_extracts_level_and_timestamp():
    line = "2026-01-14T08:12:45.123Z [ERROR] connection reset by peer"
    parsed = parse_line(line)
    assert parsed.level == "ERROR"
    assert parsed.timestamp is not None
    assert "connection reset" in parsed.message


def test_syslog_parser():
    line = "Jan 14 08:12:45 web-01 sshd[2211]: Failed password for root"
    parsed = parse_line(line, "syslog-rfc5424-ish")
    assert parsed.fields["host"] == "web-01"
    assert parsed.fields["proc"] == "sshd"
    assert parsed.fields["pid"] == "2211"


def test_unparseable_line_still_yields_logline():
    parsed = parse_line("??? garbage without structure ???")
    assert parsed.level == "INFO"
    assert "garbage" in parsed.message


def test_unknown_parser_raises():
    with pytest.raises(KeyError):
        parse_line("whatever", "not-a-parser")


def test_all_registered_parsers_have_regex():
    for name, spec in PARSERS.items():
        assert spec.regex.pattern, name