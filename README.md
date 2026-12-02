# Ludo (Chińczyk) desktop

A Python and PySide6 desktop game for the Advanced Python Programming course.
Play locally with one to four humans. Bot opponents fill the remaining seats.

With Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/),
run these commands from the repository root:

```bash
uv sync --locked
uv run --locked python tools/configure_cache.py
uv run --locked ludo
```

On later runs, use `uv run --locked ludo`.

- [Getting started](docs/getting-started.md) covers setup, game controls, and Qt troubleshooting.
- [Game rules](docs/rules.md) explains turns, captures, finishing, and pawn positions.
- [Architecture](docs/architecture.md) walks through the files, classes, and a complete turn.
- [Development](docs/development.md) explains Ruff, mypy, CI, packaging, and caches.
- [Testing](docs/testing.md) explains the test suite and how to run it.
- [Project review](docs/project-review.md) records the Stage 4.5 review and professor feedback.
