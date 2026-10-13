"""Command line interface for LogSentinel."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .anomaly import AnomalyDetector
from .parser import PARSERS, parse_line


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logsentinel",
        description="Unsupervised anomaly detection for server logs.",
        epilog=(
            "examples:\n"
            "  logsentinel fit access.log -o model.json\n"
            "  logsentinel score access.log --parser apache-common\n"
            "  logsentinel score error.log --model model.json --threshold 0.7\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fit = sub.add_parser("fit", help="fit a detector on a reference log file")
    fit.add_argument("logfile", help="log file with mostly-normal traffic")
    fit.add_argument("--parser", default="generic-iso", choices=sorted(PARSERS))
    fit.add_argument("--model", default="model.json", help="output model file")
    fit.add_argument("--trees", type=int, default=60)
    fit.add_argument("--sample-size", type=int, default=256)
    fit.add_argument("--seed", type=int, default=None)

    score = sub.add_parser("score", help="score log lines and print anomalies")
    score.add_argument("logfile", help="log file to inspect")
    score.add_argument("--parser", default="generic-iso", choices=sorted(PARSERS))
    score.add_argument("--model", default=None, help="model.json from 'fit' (optional)")
    score.add_argument("--threshold", type=float, default=0.6, help="anomaly threshold (0-1)")
    score.add_argument("--top", type=int, default=20, help="show only the N worst lines")
    score.add_argument("--quiet", action="store_true", help="only exit code, no output")

    parser.add_argument("--version", action="version", version=f"logsentinel {__version__}")
    return parser


def _read_lines(path: Path, parser_name: str):
    lines = []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            raw = raw.rstrip("\n")
            if raw.strip():
                lines.append(parse_line(raw, parser_name))
    return lines


def cmd_fit(args) -> int:
    lines = _read_lines(Path(args.logfile), args.parser)
    if not lines:
        print("logsentinel: no log lines found", file=sys.stderr)
        return 2
    detector = AnomalyDetector(
        n_trees=args.trees, sample_size=args.sample_size, seed=args.seed
    )
    detector.fit(lines)
    detector.save(Path(args.model))
    print(f"fitted on {len(lines)} lines -> {args.model}")
    return 0


def cmd_score(args) -> int:
    path = Path(args.logfile)
    lines = _read_lines(path, args.parser)
    if not lines:
        print("logsentinel: no log lines found", file=sys.stderr)
        return 2

    detector = AnomalyDetector()
    detector.fit(lines)  # unsupervised: fit on the file being scored

    results = sorted(detector.score(lines), key=lambda r: r.score, reverse=True)
    anomalies = [r for r in results if r.score >= args.threshold]

    if not args.quiet:
        if not anomalies:
            print("No anomalies detected.")
        else:
            print(f"{len(anomalies)} anomalous line(s) (threshold {args.threshold}):\n")
            for r in results[: args.top]:
                if r.score < args.threshold:
                    break
                print(f"  [{r.score:.2f}] {r.level:<8} {r.message[:140]}")
    return 1 if anomalies else 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "fit":
        return cmd_fit(args)
    return cmd_score(args)


if __name__ == "__main__":
    sys.exit(main())