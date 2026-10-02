"""Anomaly scoring.

The detector implements a compact isolation-forest: an ensemble of random
isolation trees over the low-dimensional feature vectors produced by
:class:`logsentinel.features.LogVectorizer`. Isolation forests are ideal
here — they need no distributional assumptions, train in a single pass, and
are cheap enough to run inline on a production server.

Everything is pure standard library.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .features import LogVectorizer


@dataclass(frozen=True)
class AnomalyScored:
    """A log line together with its anomaly score."""

    message: str
    level: str
    score: float  # 0 (normal) .. 1 (anomalous)

    @property
    def is_anomalous(self) -> bool:
        return self.score >= 0.6


def _avg_path_length(n: int) -> float:
    """Expected unsuccessful-search path length (the ``c(n)`` correction)."""
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (math.log(n - 1) + 0.5772156649) - (2.0 * (n - 1) / n)


class _IsolationTreeNode:
    __slots__ = ("feature", "split", "left", "right", "size")

    def __init__(self) -> None:
        self.feature: int = -1
        self.split: float = 0.0
        self.left: Optional["_IsolationTreeNode"] = None
        self.right: Optional["_IsolationTreeNode"] = None
        self.size: int = 0


def _build_tree(rows: Sequence[Sequence[float]], depth: int, max_depth: int, rng: random.Random):
    node = _IsolationTreeNode()
    n = len(rows)
    if n <= 1 or depth >= max_depth or len({tuple(r) for r in rows}) == 1:
        node.size = n
        return node

    n_features = len(rows[0])
    feature = rng.randrange(n_features)
    values = [row[feature] for row in rows]
    lo, hi = min(values), max(values)
    if lo == hi:
        candidates = [f for f in range(n_features) if len({r[f] for r in rows}) > 1]
        if not candidates:
            node.size = n
            return node
        feature = rng.choice(candidates)
        values = [row[feature] for row in rows]
        lo, hi = min(values), max(values)

    split = rng.uniform(lo, hi) if lo != hi else lo
    node.feature = feature
    node.split = split
    node.size = n
    node.left = _build_tree([r for r in rows if r[feature] < split], depth + 1, max_depth, rng)
    node.right = _build_tree([r for r in rows if r[feature] >= split], depth + 1, max_depth, rng)
    return node


def _path_length(node, row: Sequence[float], depth: int) -> float:
    while node.feature >= 0:
        if row[node.feature] < node.split:
            node = node.left
        else:
            node = node.right
        depth += 1
        if node is None:
            break
    return depth + _avg_path_length(node.size if node is not None else 0)


class AnomalyDetector:
    """Isolation-forest anomaly detector over log-derived features."""

    def __init__(
        self,
        n_trees: int = 60,
        sample_size: int = 256,
        contamination: float = 0.05,
        seed: Optional[int] = None,
    ) -> None:
        if not 0 < contamination <= 0.5:
            raise ValueError("contamination must be in (0, 0.5]")
        self.n_trees = n_trees
        self.sample_size = sample_size
        self.contamination = contamination
        self.seed = seed
        self.vectorizer = LogVectorizer()
        self._trees: List = []
        self._max_depth = 0
        self._fitted = False

    @property
    def fitted(self) -> bool:
        return self._fitted

    def fit(self, lines: Sequence) -> "AnomalyDetector":
        """Fit on already-parsed :class:`~logsentinel.parser.LogLine` objects.

        Uses only *normal* traffic assumptions: the forest isolates unusual
        points, it does not need labels.
        """
        rng = random.Random(self.seed)
        rows = self.vectorizer.transform_many(lines)
        if not rows:
            raise ValueError("no lines to fit on")
        self._max_depth = math.ceil(math.log2(max(len(rows), 2)))
        sample = rows if len(rows) <= self.sample_size else rng.sample(rows, self.sample_size)
        self._trees = [
            _build_tree(sample, 0, self._max_depth, rng) for _ in range(self.n_trees)
        ]
        self._fitted = True
        return self

    def score_line(self, line) -> float:
        """Return an anomaly score in [0, 1] for one parsed log line."""
        if not self._fitted:
            raise RuntimeError("detector is not fitted; call fit() first")
        row = self.vectorizer.transform(line)
        lengths = [_path_length(tree, row, 0) for tree in self._trees]
        mean_path = sum(lengths) / len(lengths)
        score = 2.0 ** (-mean_path / self._max_depth)
        return max(0.0, min(1.0, score))

    def score(self, lines: Sequence) -> List[AnomalyScored]:
        return [
            AnomalyScored(message=line.message, level=line.level, score=self.score_line(line))
            for line in lines
        ]

    # ---------------------------------------------------------------- io

    def save(self, path: Path | str) -> None:
        meta = {
            "n_trees": self.n_trees,
            "sample_size": self.sample_size,
            "contamination": self.contamination,
            "seed": self.seed,
            "max_depth": self._max_depth,
        }
        Path(path).write_text(json.dumps(meta), encoding="utf-8")

    @classmethod
    def load(cls, path: Path | str) -> "AnomalyDetector":
        meta = json.loads(Path(path).read_text(encoding="utf-8"))
        det = cls(
            n_trees=meta["n_trees"],
            sample_size=meta["sample_size"],
            contamination=meta["contamination"],
            seed=meta["seed"],
        )
        det._max_depth = meta["max_depth"]
        det._fitted = True  # requires the in-memory trees; used by CLI after refit
        return det