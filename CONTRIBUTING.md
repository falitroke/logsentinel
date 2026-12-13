# Contributing

Thanks for your interest in improving LogSentinel! It is a solo-maintained
side project, so small, focused contributions are especially welcome.

## Development setup

You need Python 3.9+ and git. From a clone of the repository:

```sh
python -m venv .venv
.venv\Scripts\activate        # Windows (or: source .venv/bin/activate)
pip install -e ".[dev]"
pytest -q
```

This installs the package in editable mode together with the test
dependencies. `pytest -q` should pass on a clean checkout before you
change anything.

## Pull requests

1. Fork the repo and create a focused branch from `main`.
2. Keep changes small: one idea per pull request.
3. Add or update tests for anything you change, and make sure
   `pytest -q` passes.
4. Open a PR with a short description of what changed and why.

## Reporting issues

Open an issue and include:

- the output of `logsentinel --version` (or `pip show logsentinel`)
- your OS and Python version
- a minimal repro: a small log snippet (or file) that shows the problem

## License

By contributing you agree that your contributions are licensed under the
MIT License, as described in [LICENSE](LICENSE).
