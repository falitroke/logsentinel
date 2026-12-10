# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-12

First usable release.

### Added

- Log parsers for regular-expression patterns, key=value pairs and
  Apache common/combined access logs
- Streaming feature extraction: per-template rates, error ratios, token
  entropy and template rarity
- Anomaly detection on rate and error features using EWMA z-scores with
  configurable sensitivity
- Command line interface with `tail`, `watch` and one-shot modes