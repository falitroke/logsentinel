"""Feature extraction: turn parsed log lines into numeric vectors.

LogSentinel avoids heavyweight NLP. Three cheap, robust signals are enough
to catch most operational anomalies:

1. **Template frequency** — logs come from a small set of templates. A line
   whose template has never (or almost never) been seen is suspicious.
2. **Token entropy** — abnormal messages tend to carry unusual characters,
   long hex blobs, stack-trace markers, etc.
3. **Level encoding** — WARNING/ERROR lines get progressively higher weight.

All of this is implemented in pure Python so the tool works on servers that
cannot install numpy.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List

from .parser import LogLine

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")
_TEMPLATE_RE = re.compile(r"0x[0-9a-fA-F]+|\d+(?:\.\d+)*")

_LEVEL_WEIGHT = {
    "TRACE": 0.0,
    "DEBUG": 0.1,
    "INFO": 0.2,
    "NOTICE": 0.4,
    "WARN": 0.6,
    "WARNING": 0.6,
    "ERR": 0.8,
    "ERROR": 0.8,
    "FATAL": 1.0,
    "CRITICAL": 1.0,
}


def template_of(message: str) -> str:
    """Collapse numbers/hex/UUID-ish tokens so similar lines share a template."""
    collapsed = _TEMPLATE_RE.sub("#", message)
    collapsed = re.sub(r"\s+", " ", collapsed).strip()
    return collapsed[:120]


def token_entropy(message: str) -> float:
    tokens = _TOKEN_RE.findall(message.lower())
    if not tokens:
        return 0.0
    counts = Counter(tokens)
    total = len(tokens)
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


@dataclass
class FeatureRow:
    """Numeric features extracted from one log line."""

    template: str
    template_seen: int  # how often this template appeared before this line
    entropy: float
    level_weight: float
    length: float
    digit_ratio: float


class LogVectorizer:
    """Stateful vectorizer: maintains template statistics as lines stream in."""

    def __init__(self) -> None:
        self._template_counts: Counter = Counter()

    @property
    def template_counts(self) -> Dict[str, int]:
        return dict(self._template_counts)

    def transform(self, line: LogLine) -> List[float]:
        template = template_of(line.message)
        seen = self._template_counts[template]
        self._template_counts[template] += 1

        length = max(len(line.message), 1)
        digits = sum(ch.isdigit() for ch in line.message)
        return [
            math.log1p(seen),  # rarity of the template
            token_entropy(line.message),
            _LEVEL_WEIGHT.get(line.level, 0.2),
            math.log1p(length),
            digits / length,
        ]

    def transform_many(self, lines: Iterable[LogLine]) -> List[List[float]]:
        return [self.transform(line) for line in lines]

    def fit_reset(self) -> None:
        self._template_counts.clear()