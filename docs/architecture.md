# Application architecture

The project uses a `src/` layout. The application lives in `src/Ludo/`, the
tests in `tests/`, and environment and build settings in `pyproject.toml` and
`uv.lock`. GitHub Actions runs the checks described in the
[development guide](development.md).

## Where to start reading

| File in `src/Ludo/` | Responsibility |
| --- | --- |
| `main.py` | `main()` is the installed `ludo` entry point. It creates the application and engine, shows the window, and starts the Qt event loop. |
| `application.py` | Creates the `QApplication` and applies the shared stylesheet. |
| `config.py` | Stores the window title and size defaults in `ApplicationConfig`. |
| `core/board.py` | Owns track offsets, safe squares, and the movement calculation in `Board.destination()`. |
| `core/pawn.py`, `core/player.py` | Define pawn identity and progress, player colors and roles, and pawn ownership. |
| `core/state.py` | `GameState` is one validated snapshot of the players, turn, pending roll, and winner. |
| `core/dice.py` | `Dice` uses its own random generator by default and accepts a `RandomSource` for controlled rolls. |
| `core/game.py` | `GameEngine` owns the current snapshot and applies validated rolls, moves, captures, resets, and bot steps. `Game` is a compatibility alias. |
| `core/bot.py` | `Bot.choose_pawn()` scores engine-approved choices using progress, destination, and a bonus for leaving base. Ties keep the first supplied ID. |
| `core/exceptions.py` | Defines `GameError` and the specific errors for rejected operations. |
| `gui/main_window.py` | Connects the controller, board, and sidebar, refreshes the views, and shows the victory dialog. |
| `gui/game_controller.py` | Routes input to the engine, manages the bot timer, and reports accepted actions or errors through Qt signals. |
| `gui/game_sidebar.py` | Displays turn and dice information and offers native buttons for rolling and choosing a pawn. |
| `gui/board_geometry.py` | Converts progress to coordinates on a resizable 15 × 15 grid. It also lays out stacked pawns and converts widget pixels back to cells. |
| `gui/board_widget.py` | Paints the board and uses the same pawn circles for drawing and hit testing. |
| `gui/pawn_renderer.py`, `gui/styles.py` | Draw the tokens and define the shared palette and stylesheet. |

Core modules use the standard library and each other. The GUI reads
snapshots and requests actions through the engine. Imports do not create
widgets or start the application.

## Follow one turn

1. **Roll.** Roll Dice emits a signal to `GameController.roll_dice()`. The
   controller asks `GameEngine.roll_dice()` to roll once. The engine uses
   `Board.destination()` to find legal moves. A playable roll becomes
   `pending_roll`. An unplayable roll resolves the turn immediately.
2. **Choose.** A board click or sidebar button sends the selected pawn ID to
   the same controller action. The board and sidebar use the controller's
   legal IDs. The engine checks the move again before applying it.
3. **Move.** The engine replaces the moved pawn, returns any captured
   opponents to base, and builds the next snapshot. A six keeps the same
   player unless the move wins the game. Other rolls pass the turn.
4. **Refresh.** The controller compares the before and after snapshots to
   report captures and emits `updated`. The window refreshes both views.
   A win disables play and opens a dialog.

Humans and bots share the controller's roll and move feedback. A single-shot
Qt timer triggers one bot action, then the state update schedules the next
action if needed. Resetting, loading, closing, reaching a human turn, or
winning cancels the queued action. Tests can also call `GameEngine.step_bot()`
without Qt.

## Coordinates and snapshots

`Board` defines the logical positions and shared-track offsets described in
the [rules guide](rules.md). `BoardGeometry` places the four starts at
`(6, 0)`, `(0, 8)`, `(8, 14)`, and `(14, 6)` in row and column order.
It recalculates the pixel transform from the widget size on each paint or
hit test. A resize changes the picture while keeping the same progress.

`GameState`, `Player`, and `Pawn` are frozen dataclasses. Collections are
tuples. The engine uses `dataclasses.replace()` to produce the next snapshot,
so a previous snapshot can still be inspected after a move. Public properties
such as `engine.state` allow reading the snapshot.

Package markers are empty. Import classes from their defining modules.
`__all__` lists public exports and a leading underscore marks implementation
details. For example, read `engine.state` instead of accessing `engine._state`.

Use `MainWindow(engine=engine)` to inject a controlled die or load a game
with `MainWindow(state=snapshot)` or `window.set_state(snapshot)`. Loading a
snapshot creates a fresh die. `BoardWidget.set_state()` only changes the
standalone widget's display.

[Back to the README](../README.md)
