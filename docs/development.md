# Development guide

## Development commands

```bash
uv run --locked pytest
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
```

[Ruff](https://docs.astral.sh/ruff/configuration/) checks more than formatting.
The selected rule families are:

| Rules | What they check |
| --- | --- |
| `E4`, `E7`, `E9`, `F` | Essential style, invalid syntax, undefined and unused names |
| `I` | Import ordering |
| `B` | Common bugs and suspicious constructs |
| `UP` | Modern syntax supported by Python 3.11 |
| `SIM`, `C4`, `RET` | Simplifications, comprehensions, and return statements |
| `N`, `A` | Naming conventions and shadowing Python builtins |
| `SLF` | Access to another object's private members |
| `D`, `ANN` | Google-style docstrings and function type annotations |
| `PT` | Consistent pytest usage |
| `RUF` | Additional Ruff-specific checks |
| `PLR2004` | Unnamed numeric thresholds in comparisons outside tests |

The formatter uses double quotes, spaces, and a 79-character line length.
Generated files under `.cache` are excluded. Narrow naming exceptions preserve
the existing `Ludo` package path and Qt's required `sizeHint`/`paintEvent` names.
Empty package markers do not require package docstrings.

Use descriptive names such as `lower_bound`, `upper_bound`, and `pawn_id`.
Put rules and limits in named constants, reuse them in checks and messages,
and label UI dimensions with names that describe what they control. Literal
coordinates in board tables, fixture inputs, and arithmetic such as dividing
a diameter by two are directly readable and can stay as numbers.

Apply supported lint fixes and formatting with:

```bash
uv run --locked ruff check --fix .
uv run --locked ruff format .
```

Review automatic changes before committing. To add dependencies:

```bash
uv add RUNTIME_DEPENDENCY
uv add --dev DEVELOPMENT_TOOL
```

Replace the placeholders with actual package names. These commands update
the project configuration, lockfile, and environment.
Use the Ruff extension in your editor if you want lint feedback and formatting
on save, and select this project's `.venv` as the Python interpreter.

## Type checking and function documentation

Mypy checks the types in `src/` and `tools/` in strict mode with Python 3.11
as the target. For example, it checks that a pending die value is an integer
before the code passes it to the bot. Pytest covers runtime behavior,
including cases that intentionally pass invalid types to validate errors.

Use Google-style docstrings on functions and methods. Include `Args` for
parameters other than `self` and `cls`, and `Returns` for functions that
return a value. Use `Yields` for a generator and omit `Returns` for a
function returning `None`.

## Continuous integration

The [GitHub Actions workflow](../.github/workflows/ci.yml) runs on pushes
to `main` or `master` and on pull requests targeting those branches. It
uses Python 3.11 with the uv lockfile and runs Ruff linting, the format
check, mypy, and pytest. Before pytest, it installs the Ubuntu libraries
`libegl1`, `libgl1`, and `libxkbcommon0` needed to load PySide6 with the
offscreen backend.

CI prints individual test names and keeps native Qt error output visible.
The lockfile uses PySide6 6.11.3 because 6.12.0 can abort Python 3.11 during
repeated board paints. Verify the full GUI suite on Python 3.11 when
revisiting the PySide6 upper bound.

## Generated files

Generated files have one ignored home: `.cache/`.

```text
.cache/
├── python/       # Python bytecode, with source-path subdirectories
├── pytest/       # pytest cache
├── mypy/         # Static type-checking cache
├── pip/          # Cache for optional direct pip usage
├── uv/           # uv download and build cache
├── dist/         # Source archives and wheels built with the command below
├── coverage/     # Coverage data and reports, if coverage is used
└── ruff/         # Ruff cache
```

Run `uv run --locked python tools/configure_cache.py` after creating the project's
virtual environment. It installs a small startup configuration inside it
so subsequent Python processes automatically write bytecode to `.cache/python`.
It also configures that environment's pip cache. It can be run again safely;
repeat it if the environment is recreated or the checkout is moved. Restart
any already-running Python console or debug session to pick up the setting.

Select this project's `.venv` interpreter in the IDE so editor runs use the
same configuration. A different interpreter needs its own configuration, or
the `PYTHONPYCACHEPREFIX` environment variable pointing to `.cache/python`.

The pytest, Ruff, mypy, uv, and optional coverage paths are configured in
`pyproject.toml`. Package builds use the
[uv build backend](https://docs.astral.sh/uv/concepts/build-backend/), declared
in `[build-system]`; there is no `setup.py` or setuptools customization.
The backend's module configuration preserves the `src/Ludo` layout.
Choose an output directory explicitly for tools that accept one, for example:

```bash
uv build --out-dir .cache/dist
```

This builds a Python source archive and wheel, not a standalone desktop
executable. uv keeps build work in its cache. Source distributions include
the guides, tests, cache configuration helper, and lockfile. Generated cache and
environment directories are excluded. Old `.cache/packaging` or `.cache/build`
folders from earlier setuptools builds can be deleted.

The entire `.cache` directory is disposable; tools recreate what they need.
The virtual environment remains in `.venv`, and Git/editor settings retain
their normal locations. These are environment and project settings rather
than disposable tool caches.

[Back to the README](../README.md)
