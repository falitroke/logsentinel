# LogSentinel

[![CI](https://github.com/falitroke/logsentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/falitroke/logsentinel/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/falit-logsentinel)](https://pypi.org/project/falit-logsentinel/)
[![Downloads](https://img.shields.io/pypi/dm/falit-logsentinel)](https://pypi.org/project/falit-logsentinel/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Unsupervised anomaly detection for server logs — parse, vectorize, score.**

LogSentinel reads ordinary server logs (apache, syslog, plain ISO timestamps)
and flags the lines that don't look like the rest of the traffic. No labels,
no GPUs, no pandas: a compact pure-Python isolation forest over three cheap
signals is enough to surface the `CRITICAL` in a sea of `INFO`.

```
$ logsentinel score app.log
3 anomalous line(s) (threshold 0.6):

  [0.91] CRITICAL unhandled 0xdeadbeef fault cascade after 918273ms
  [0.78] ERROR    disk /dev/sdb1 unreadable: I/O error 0xffffffff
  [0.66] FATAL    kernel panic: not syncing attempted 0x1234abcd
```

## How it works

1. **Parse** — regex parsers turn raw lines into structured `LogLine` records
   (timestamp, level, fields). Unparseable lines are handled gracefully.
2. **Vectorize** — each line becomes a 5-dimensional vector:
   - template rarity (log-scaled count of the line's *template*)
   - token entropy
   - severity weight (TRACE=0 … CRITICAL=1)
   - message length
   - digit ratio
3. **Score** — an isolation-forest ensemble (pure Python) maps each vector to
   a score in `[0, 1]`. Lines above the threshold are reported.

Templates are produced by collapsing hex numbers and numeric runs, so
`request id=0xabc1 took 42ms` and `request id=0xdef took 7ms` share a template
and only genuinely novel shapes stand out.

## Install

```bash
pip install falit-logsentinel
```

Zero runtime dependencies.

## Usage

```bash
# score a log file (fits on the fly, unsupervised)
logsentinel score access.log

# use the apache parser and only report the 5 worst lines
logsentinel score access.log --parser apache-common --top 5

# build a reference model from a known-good week, then score with it
logsentinel fit reference-week.log -o model.json --seed 42
logsentinel score today.log --model model.json --threshold 0.7

# CI-friendly: exit code 1 when anomalies exist, no output
logsentinel score app.log --quiet && echo OK
```

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | no anomalies above threshold |
| 1 | at least one anomaly detected |
| 2 | usage error / empty file |

## Library use

```python
from logsentinel import parse_line, AnomalyDetector

lines = [parse_line(raw) for raw in open("app.log")]
detector = AnomalyDetector(n_trees=60, seed=42).fit(lines)

for scored in detector.score(lines):
    if scored.is_anomalous:
        print(f"{scored.score:.2f} {scored.level}: {scored.message}")
```

## Roadmap

- [ ] Streaming mode (`tail -f | logsentinel watch`)
- [ ] JSON/OTLP output for dashboards
- [ ] Per-source baselines

## Why this exists

Full SIEMs are overkill (and over budget) for many small sites I have
supported: a handful of servers where you mostly need to know *when error
rates start climbing*. I kept writing the same streaming detector by hand, so
I turned it into a tool: parse what you already log, watch the rates, and get
an alert before the pager does.

## Installation

```bash
pip install falit-logsentinel
```

Then watch a log file:

```bash
logsentinel watch /var/log/app.log
```

## About

Maintained by Rafael Fuentes — infrastructure and security engineer with 21+
years in critical systems.

- Blog: https://falifuentes.com
- LinkedIn: https://linkedin.com/in/rafaelfuente

## License

MIT