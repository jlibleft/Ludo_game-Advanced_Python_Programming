# Testing

Run the suite with `uv run --locked pytest` from the repository root.
On shells that inherit ROS Python packages, use
`env -u PYTHONPATH uv run --locked pytest`.

| Test area | Coverage |
| --- | --- |
| `test_engine.py`, `test_models.py`, `test_dice.py` | Core rules, valid and rejected turns, roster limits, immutable snapshots, and repeatable dice. |
| `test_bot.py` | Bot choices, roles, atomic setup, automatic turns, reset, and a complete four-bot game. |
| `test_board_geometry.py`, `test_board_widget.py` | Route and coordinate mappings, resizing, stack placement, and rendered pixels. |
| `test_application.py`, `test_game_interaction.py` | Both launcher entry points, roll and move controls, keyboard and mouse input, victory, restart, and bot timer cleanup. |

`conftest.py` creates a shared offscreen QApplication only for UI tests.
The complete human-only and mixed GUI games use actual Qt input and controlled
dice. Most bot timer tests drive the timeout signal directly. One waits for
a real Qt timer event. These checks cover app behavior in a headless session.
Native window appearance and screen reader behavior need a desktop session.

Keep new cases focused on a distinct rule, integration point, or regression.
The [development guide](development.md) lists the CI checks.

[Back to the README](../README.md)
