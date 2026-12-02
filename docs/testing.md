# Testing

```bash
uv run --locked pytest
```

The suite uses representative cases rather than repeating every input variant
at every layer. Engine tests cover movement, captures, safe squares, home entry,
exact finishing, bonuses, turn changes, victory, and rejected-action atomicity.
Model and dice tests check the main validation boundaries and immutability.

Geometry tests check the shared route against the engine's track length,
all four starts and home lanes, wraparound, base/finish slots, viewport round
trips, and representative stacks of 2, 5, and 16 pawns. Offscreen GUI tests
check actual board pixels, engine-driven painting, resizing and hit testing,
both launch entry points, human controls, highlights, and victory/restart.

Bot tests focus on move preferences, stable ties, roles, rejected setup,
automatic roll/move phases, bonuses, exact victory, and reset. GUI checks add
human-input guards, human-count selection, and timer cancellation on load,
close, human turns, and victory. Timer signals drive most automatic actions
without waiting for the production delay; one test checks real event-loop
delivery. These tests use Qt's public API rather than controller internals.

Seeded end-to-end tests retain one full human-only GUI game, one mixed
human/bot GUI game, and one four-bot engine game. These exercise complete
matches without duplicating the rule tests across additional player counts.

Native desktop startup and visual previews are checked separately from the
offscreen tests. Generated previews stay under `.cache/previews/`.

Each test file has one area to explain:

| Python file | What it checks and uses |
| --- | --- |
| `tests/conftest.py` | Provides the shared `application` fixture. It imports Qt only when a GUI test requests that fixture. |
| `tests/test_application.py` | Checks window defaults, layout, shutdown, and both real launch entry points. |
| `tests/test_dice.py` | Uses an injected source to check results, inclusive bounds, and representative invalid values. |
| `tests/test_bot.py` | Tests bot choices, roles, atomic setup, automatic engine turns, and one complete bot-only game without Qt. |
| `tests/test_models.py` | Checks `Pawn`, `Player`, and `GameState` validation and immutable snapshots. |
| `tests/test_engine.py` | Checks rules, turns, captures, roster boundaries, snapshot immutability, and invalid-action preservation. Its internal `_ScriptedDice` deliberately bypasses Dice validation to test the engine's own guard. |
| `tests/test_board_geometry.py` | Checks track cells, all color routes, viewport conversion, and small/mixed/full safe-square stacks. |
| `tests/test_board_widget.py` | Samples actual QPainter output and checks that engine moves update the painted board. |
| `tests/test_game_interaction.py` | Exercises human clicks and bot timer signals, role-aware controls, restart/load/close lifecycle, and complete human-only and mixed games. |

On a ROS-configured shell, clear inherited system packages for the test command:

```bash
env -u PYTHONPATH uv run --locked pytest
```

[Back to the README](../README.md)
