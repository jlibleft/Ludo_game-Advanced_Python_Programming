# Getting started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and clone
or extract the project. Open a terminal in the folder containing
`pyproject.toml`. Follow the [README quick start](../README.md). uv creates
`.venv` and can download Python 3.11 automatically. You can also use an
existing Python 3.11+ installation by leaving out `--python 3.11`.

Use `uv run --locked ludo` each time you want to play. The equivalent module
entry point is `uv run --locked python -m Ludo.main`. For IDE runs, select the
project's `.venv` interpreter.

## Play

1. Red starts as a human against three bots. To change the number of humans,
   choose **Players for New Game** and then **New Game**. Bots fill the
   remaining seats.
2. Select **Roll Dice**. Click a pawn with a gold ring, or choose its number
   under **Move Pawn** in the sidebar. The sidebar only enables legal choices.
3. The sidebar shows the current player, the last die result and its owner,
   and what happened. If there are no moves, the game resolves the turn
   automatically.
4. Finish all four pawns to win. Dismiss the victory dialog with **OK** and
   select **New Game** to restart.

Use **Tab** or **Shift+Tab** to move between controls and **Space** to press
a focused button. After rolling, focus moves to the first legal pawn button.
Use the arrow keys to change the player-count selector. Pawn buttons expose
the owner's name, pawn number, and position to assistive technology.

## Linux startup errors

If the error names `libEGL.so.1`, `libGL.so.1`, or `libxkbcommon.so.0`,
install the runtime libraries on Debian or Ubuntu.

```bash
sudo apt install libegl1 libgl1 libxkbcommon0
```

If Qt's X11 `xcb` plugin reports a missing cursor library, install
`libxcb-cursor0`. Qt lists the other system dependencies in its
[Linux requirements](https://doc.qt.io/qt-6/linux-requirements.html).

[Back to the README](../README.md)
