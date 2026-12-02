# Development

Start with the [setup guide](getting-started.md), then run these checks from
the repository root.

```bash
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
```

Ruff checks imports, common bugs, naming, private-member access, annotations,
docstrings, pytest conventions, and unnamed numeric comparisons in production
code. Use descriptive names and name shared gameplay limits and UI dimensions.
Keep literal coordinates and test expectations readable. Use Google-style
function docstrings, with `Args` for parameters and `Returns` or `Yields` when
applicable. Mypy checks `src/` and `tools/` in strict mode for Python 3.11.

Use `uv add`, `uv add --dev`, or `uv remove` to change dependencies and commit
`pyproject.toml` and `uv.lock` together. The `--locked` flag requires the
existing lockfile to match the dependency declarations.

## Continuous integration

The workflow in `.github/workflows/ci.yml` runs the same four checks with
Python 3.11 on pushes and pull requests targeting `main` or `master`. The
runner installs `libegl1`, `libgl1`, and `libxkbcommon0` for offscreen Qt and
reports individual test names and native error output.

The lockfile uses PySide6 6.11.3. Repeated board paints can abort on Python
3.11 with PySide6 6.12.0. Run the full GUI suite on 3.11 before raising the
current upper bound.

## Build and caches

Open the project's `.venv` as the IDE interpreter. Run
`uv run --locked python tools/configure_cache.py` after creating or moving
that environment to redirect Python bytecode and pip caches under `.cache/`.
The project config puts the uv, pytest, Ruff, mypy, and optional coverage
caches there too. Keep any reports or presentation files you want to retain
when clearing generated files.

```bash
uv build --out-dir .cache/dist
```

The `uv_build` backend produces a wheel and source archive. A future
standalone executable can use the optional PyInstaller dependency in the
`build` extra.

[Back to the README](../README.md)
