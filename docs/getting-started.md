# Getting started

## Requirements and installation

Use **Python 3.11 or newer** and [uv](https://docs.astral.sh/uv/getting-started/installation/).
The runtime uses PySide6 (Qt 6). Development tools are pytest, Ruff, and mypy.
Dependencies and tool settings are declared in `pyproject.toml`. The committed
`uv.lock` records exact dependency versions for reproducible environments.

From the repository root, on Linux, macOS, or Windows:

```bash
uv sync --locked
uv run --locked python tools/configure_cache.py
uv run --locked ludo
```

`uv sync` creates `.venv`, installs the project in editable mode, and includes
the `dev` dependency group containing pytest, Ruff, and mypy. `uv run` runs a command
in that environment, so manual activation is unnecessary. The alternative
application entry point is `uv run --locked python -m Ludo.main`.

The `--locked` flag rejects outdated lockfiles instead of silently changing
them. After intentionally changing dependencies, run `uv lock` and
`uv sync --locked`, then commit both `pyproject.toml` and `uv.lock`.

## Playing a game

1. The application starts with Red as a human and three bot opponents.
   Select one to four humans under **Players for New Game**, then press
   **New Game**. The first selected colors are human; bots fill the remaining
   seats, so GUI-created games always have four players.
2. The right sidebar shows the active player, player colors, finished-pawn
   counts, the last dice result and its owner, and the current action prompt.
3. Press **Roll Dice**, then left-click a pawn with a gold ring. The button
   remains disabled until the required move is completed. Even if only one
   pawn can move, choose it by clicking.
4. The board updates immediately. A dark outline marks the pawn just moved.
   Captures, bonus rolls, and player changes are explained in the status text.
   An unplayable roll automatically passes the turn, or keeps the extra roll
   after a six.
5. The first player to finish four pawns receives a victory notification.
   Dismiss it with **OK**, then use **New Game** to play again. New Game can
   also immediately restart an unfinished game.

Changing the human count takes effect only when New Game is pressed. New
rosters use Red, Blue, Green, Yellow in that order. The selector displays the
human count rather than the total number of seats. Smaller windows provide
a scrollable sidebar so all controls remain accessible. Manual rolls and pawn
selection are disabled while a bot is playing.

## Linux environment troubleshooting

Qt's X11 backend needs native libraries in addition to the Python wheels.
If startup reports that the `xcb` plugin cannot load and
`libxcb-cursor.so.0` is missing, install the distribution's cursor library.
On Debian/Ubuntu:

```bash
sudo apt install libxcb-cursor0
```

[Back to the README](../README.md)
