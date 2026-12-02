# Ludo (Chińczyk) desktop

A desktop implementation of Ludo built with Python and PySide6. Play locally
with one to four people. Bot opponents fill the remaining seats.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run
these commands from the repository root. uv can install Python 3.11 for you.

```bash
uv sync --locked --python 3.11
uv run --locked python tools/configure_cache.py
uv run --locked ludo
```

On later runs, use `uv run --locked ludo`.

- [Getting started](docs/getting-started.md) covers setup, game controls, and Qt troubleshooting.
- [Game rules](docs/rules.md) explains turns, captures, finishing, and pawn positions.
- [Architecture](docs/architecture.md) walks through the files, classes, and a complete turn.
- [Development](docs/development.md) explains Ruff, mypy, CI, packaging, and caches.
- [Testing](docs/testing.md) explains the test suite and how to run it.
