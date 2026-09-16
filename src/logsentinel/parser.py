"""Log line parsing.

LogSentinel ships a small regex parser registry for the most common server
log formats. Every parsed line becomes a structured :class:`LogLine` with
named fields, which makes downstream feature extraction trivial.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional


@dataclass(frozen=True)
class LogLine:
    """A single parsed log record."""

    timestamp: Optional[datetime]
    level: str
    message: str
    fields: Dict[str, str] = field(default_factory=dict)

    @property
    def source(self) -> str:
        return self.fields.get("source", "unknown")


@dataclass(frozen=True)
class ParserSpec:
    name: str
    regex: re.Pattern
    level_group: Optional[str] = None
    ts_format: Optional[str] = None


_COMMON_TS = r"(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"

PARSERS: Dict[str, ParserSpec] = {
    spec.name: spec
    for spec in (
        ParserSpec(
            "apache-common",
            re.compile(
                r'(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] '
                r'"(?P<method>\S+) (?P<path>\S+)[^"]*" '
                r"(?P<status>\d{3}) (?P<bytes>\S+)"
            ),
            ts_format="%d/%b/%Y:%H:%M:%S %z",
        ),
        ParserSpec(
            "syslog-rfc5424-ish",
            re.compile(
                r"(?P<ts>\w{3}\s+\d{2}\s+\d{2}:\d{2}:\d{2})\s+"
                r"(?P<host>\S+)\s+(?P<proc>[\w./-]+)(?:\[(?P<pid>\d+)\])?:\s+(?P<msg>.*)"
            ),
        ),
        ParserSpec(
            "generic-iso",
            re.compile(_COMMON_TS + r"\s+\[?(?P<level>[A-Z]+)\]?\s+(?P<msg>.*)"),
        ),
    )
}

LEVELS = {"CRITICAL", "FATAL", "ERROR", "ERR", "WARNING", "WARN", "NOTICE", "INFO", "DEBUG", "TRACE"}


def parse_line(line: str, parser_name: str = "generic-iso") -> LogLine:
    """Parse one raw log line with the named parser (falls back to raw)."""
    spec = PARSERS.get(parser_name)
    if spec is None:
        raise KeyError(f"unknown parser: {parser_name!r} (known: {sorted(PARSERS)})")

    m = spec.regex.search(line)
    if m is None:
        level = next((lv for lv in LEVELS if f" {lv} " in f" {line} "), "INFO")
        return LogLine(timestamp=None, level=level, message=line.strip())

    fields = {k: v for k, v in m.groupdict().items() if v is not None and k not in ("ts", "msg", "level")}

    raw_ts = m.groupdict().get("ts")
    ts: Optional[datetime] = None
    if raw_ts and spec.ts_format:
        try:
            ts = datetime.strptime(raw_ts, spec.ts_format)
        except ValueError:
            ts = None
    if ts is None and raw_ts:
        try:
            ts = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        except ValueError:
            ts = None

    level_match = re.search(r"\b(ERROR|FATAL|CRITICAL|WARN(?:ING)?|NOTICE|INFO|DEBUG|TRACE)\b", line)
    level = level_match.group(1) if level_match else "INFO"
    msg = m.groupdict().get("msg") or line.strip()

    return LogLine(timestamp=ts, level=level.upper(), message=msg, fields=fields)