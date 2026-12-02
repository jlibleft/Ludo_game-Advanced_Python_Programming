# Application architecture

## Project structure

```text
.
├── pyproject.toml        # Metadata, dependencies, packaging, pytest config
├── uv.lock               # Exact dependency versions; commit this file
├── tools/
│   └── configure_cache.py # One-time cache configuration for the project venv
├── .cache/               # Generated files; ignored by Git
├── README.md
├── AGENTS.md             # Architecture, conventions, and stage boundaries
├── docs/                 # Setup, rules, architecture, development, and review
├── .github/workflows/ci.yml
├── .gitignore
├── src/
│   └── Ludo/               # Main module
│       ├── __init__.py         # Empty package marker
│       ├── main.py             # Startup, window lifetime, Qt event loop
│       ├── application.py      # QApplication creation and application styling
│       ├── config.py           # Qt-independent application configuration
│       ├── core/
│       │   ├── __init__.py     # Empty package marker
│       │   ├── board.py        # Logical routes, safe squares, move destinations
│       │   ├── bot.py          # Deterministic heuristic for legal pawn choices
│       │   ├── dice.py         # Dice with an injectable random source
│       │   ├── exceptions.py   # Domain errors for invalid operations
│       │   ├── game.py         # GameEngine and legacy Game alias
│       │   ├── pawn.py         # Immutable pawn identity and logical progress
│       │   ├── player.py       # Colors, starting offsets, and pawn ownership
│       │   └── state.py        # Validated immutable game snapshot
│       ├── gui/
│       │   ├── __init__.py     # Empty package marker
│       │   ├── main_window.py  # Layout, signal wiring, victory notification
│       │   ├── game_controller.py # Engine actions and presentation feedback
│       │   ├── game_sidebar.py # Turn information and control intent signals
│       │   ├── board_widget.py # QPainter board and legal pawn hit testing
│       │   ├── board_geometry.py # Grid mapping, transforms, pawn placement
│       │   ├── pawn_renderer.py # Numbered token artwork
│       │   └── styles.py       # Shared palette and Qt stylesheet
│       └── ai/
│           └── __init__.py     # Reserved; the existing bot lives in core/bot.py
├── assets/
│   ├── images/.gitkeep
│   ├── sounds/.gitkeep
│   └── icons/.gitkeep
├── tests/
│   ├── conftest.py
│   ├── test_application.py
│   ├── test_board_geometry.py
│   ├── test_board_widget.py
│   ├── test_bot.py
│   ├── test_dice.py
│   ├── test_engine.py
│   ├── test_game_interaction.py
│   └── test_models.py
```

## Graphical board

The board uses a 15 × 15 logical grid. Four 6 × 6 bases surround a three-cell
wide cross with 56 shared cells, 20 private home-stretch cells, and the
central 3 × 3 finishing area. Colored stars mark the four safe starting cells;
arrows point down each player's home stretch toward the finish.
Four of the shared cells sit along the edges of the central area.

`board_geometry.py` centralizes coordinates independently of Qt. Grid cells
are `(row, column)` pairs; continuous drawing points are `(column, row)`.
`BoardGeometry(width, height)` computes a centered square viewport and converts
grid coordinates into pixels. Logical progress maps through the engine's
`Board.shared_position()`, so each player's offset and wraparound stay aligned
with the rules.

The zero-based starting cells and private routes are:

| Color | Base | Offset | Start cell | Home stretch, in order |
| --- | --- | --- | --- | --- |
| Red | Upper-left | 0 | `(6, 0)` | `(7, 1)` through `(7, 5)` |
| Blue | Upper-right | 14 | `(0, 8)` | `(1, 7)` through `(5, 7)` |
| Green | Lower-right | 28 | `(8, 14)` | `(7, 13)` through `(7, 9)` |
| Yellow | Lower-left | 42 | `(14, 6)` | `(13, 7)` through `(9, 7)` |

Starts occupy the outer entry corners of the cross. This lets a pawn visit
all 56 shared cells and then enter its five-cell home stretch from an adjacent
cell, preserving the engine's progress range without skipping a shared cell.
Base pawns use four dedicated stations per color. Finished pawns use separate
slots inside their color's central triangle.

`BoardWidget` renders a snapshot with QPainter and anti-aliasing. It draws
rounded bases and cells, safe stars, lane arrows, and the finish; `PawnRenderer`
adds numbered tokens, subtle shadows, and highlights. All player colors and
pastel tints are shared through `styles.py`.

Startup creates a `GameEngine` and passes that engine to
`MainWindow(engine=engine)`. Only participating players' pawns are drawn;
all four board quadrants remain visible.

Co-occupying pawns are laid out as distinct smaller circles inside their cell,
including mixed-color safe-square stacks of up to 16 pawns. Resizing recomputes
the transform and token radii together. `cell_at()` and `PawnPlacement.contains()`
provide the same geometry for painting and mouse hit testing. Only an active
player's engine-approved pawn circles emit clicks. Available pawns have gold
rings and a pointing cursor; the last accepted selection has a dark outline.

## GUI integration

`GameController` owns the engine and routes roll, move, and new-game actions
through its public methods. The engine alone decides legal moves, captures,
extra rolls, turn changes, and winners. The controller compares accepted
snapshots to describe captures, retains the last die result and its owner,
and emits `updated` and `game_won` Qt signals. Rejected actions leave the
snapshot and displayed die unchanged and produce a readable status message.

`GameSidebar` displays controller data and emits control intents.
`BoardWidget` displays an immutable snapshot, highlights the legal IDs supplied
by the controller, and emits `pawn_clicked(color, pawn_id)`. It never moves
pawns itself. `MainWindow` connects these signals and refreshes the board,
sidebar, and input permissions together after every action. A non-blocking,
window-modal Qt message box announces victory, and rolling stays disabled
until a new game is started.

For normal play, use `window.controller.roll_dice()`,
`window.controller.move_pawn("red", pawn_id)`, or
`window.controller.new_game()`. Tests can inject an engine with a scripted die
using `MainWindow(engine=engine)`. The existing `MainWindow(state=snapshot)`
and `window.set_state(snapshot)` APIs load a validated snapshot as the playable
game with a fresh default die; they update controls and board together.
`BoardWidget.set_state()` remains a rendering-only API for standalone boards.

### Bot turns

`PlayerRole` distinguishes human and bot ownership. Programmatic games still
select their own two-to-four-player roster; pass `bot_colors` to mark some or
all of those colors as bots. Bot colors outside that roster are rejected
without replacing the existing snapshot. `reset()` retains roles and the die.

`Bot.choose_pawn()` receives only engine-approved IDs. It scores pawn progress,
the destination, and a bonus for leaving base. Equal scores keep the first
supplied ID. It does not modify models or provide separate movement rules.

`GameEngine.step_bot()` performs one roll or one move; callers can use it
without Qt. `GameController` uses a single-shot Qt timer to publish each bot
action separately, with the same engine roll/move methods. Its public
`stop()` cancels the queued action. Restarting, loading a scenario, closing
the window, reaching a human turn, or winning cannot leave an obsolete bot
action queued. The configured delay is 1.5 seconds per automatic action.

## Game engine

- Package `__init__.py` files are empty. Import directly from the module
  defining a class, for example `from Ludo.core.game import GameEngine` or
  `from Ludo.core.player import PlayerColor`. Importing `Ludo.core` by itself
  does not load the engine or Qt.
- `GameEngine` owns the current snapshot and orchestrates rolls, legal moves,
  captures, automatic turn changes, bonus rolls, victory, and reset.
  Its read-only `can_roll` property exposes the current rolling permission.
- `GameState`, `Player`, and `Pawn` are frozen dataclasses. Rosters and pawn
  collections are tuples, so callers cannot change live state through them.
  Each successful action replaces the snapshot; previous snapshots remain valid.
- `Board` centralizes logical destinations and shared-track coordinate mapping.
  It contains no graphical geometry. Legal-move discovery and actual moves
  use the same destination calculation.
- `Dice` accepts a `RandomSource` with
  `randint(lower_bound, upper_bound, /)`. The `/` declares positional-only
  bounds, allowing generators such as `random.Random` to use their own
  parameter names. By default Dice creates its own random generator; tests
  can inject one with `Dice(random_source=source)`.
- `exceptions.py` defines `GameError` and specific errors for invalid setup,
  moves, rolls, turn phases, and actions after victory.

### Public and internal names

Each implementation module declares a tuple named `__all__` listing its
intended public names. For example, `Ludo.core.dice` exposes `Dice` and
`RandomSource`. Use explicit imports instead of wildcard imports.

A single leading underscore marks an internal detail: `GameEngine._state`,
`Dice._random_source`, validation helpers, and test-only helpers. External
callers should use `engine.state`, `engine.active_player`, and the public
roll/move methods. Internal winner-validation data is private; the public
`winner` field/property reports the actual winner.

These conventions are not enforced access permissions: `__all__` controls
wildcard exports, and `_name` asks callers to treat a name as internal.
Frozen dataclasses, tuple collections, and read-only engine properties prevent
ordinary direct mutation of the live game snapshot. Double-leading-underscore
name mangling is unnecessary here. Player colors use Python 3.11's `StrEnum`,
whose string values are the lowercase color names.

### Understanding the source files and classes

Start reading with `src/Ludo/main.py`. Its `main()` function creates the Qt
application, creates the engine, shows `MainWindow`, and starts the event loop.
The event loop waits for input and paint requests until the last window closes.

`application.py` contains `create_application(argv)`. It creates the single
`QApplication` and applies the Fusion theme and stylesheet from `gui/styles.py`.
It does not start a game or construct a board. `config.py` contains
`ApplicationConfig`, a small dataclass storing the title and window sizes;
`APP_CONFIG` is the shared instance. These settings do not depend on Qt.

The core files contain the game data and rules:

| File and class | Main data | Responsibility and important methods |
| --- | --- | --- |
| `core/pawn.py`: `Pawn` | `id`, `progress` | Represents one token. `in_base` and `finished` report its position. `Board` validates progress. It does not move itself. |
| `core/player.py`: `PlayerColor` | Red, Blue, Green, Yellow string values | Keeps the four color names and their order consistent across the engine and GUI. |
| `core/player.py`: `Player` | `color`, `role`, four `pawns` | Owns a tuple of pawns. `starting_offset` identifies its track entrance; `has_won` checks whether all four pawns finished. Uses `Pawn` and `Board`. |
| `core/bot.py`: `Bot` | Spawn bonus and destination weight | `choose_pawn()` scores engine-approved moves for an automated player. |
| `core/state.py`: `GameState` | `players`, `active_player_index`, `pending_roll`, `winner` | Stores one complete game snapshot. `active_player` reads the current player. `__post_init__()` rejects invalid rosters, turn phases, winners, and unsafe opposing stacks using `Board` and the models. |
| `core/board.py`: `Board` | Constants such as `BASE`, `TRACK_LENGTH`, `FINISH`, and `SAFE_SQUARES` | Centralizes movement calculations. `destination()` returns the allowed progress or None; `shared_position()` converts progress to an absolute square. The engine and geometry reuse these calculations. |
| `core/dice.py`: `Dice` | Internal `_random_source` | `roll()` asks the source for an integer from 1 to 6 and validates it through `Board`. Each ordinary die owns a `random.Random` instance. |
| `core/dice.py`: `RandomSource` | No stored data | A `Protocol` describing the one method a dice source must provide: `randint()`. It lets tests supply known results. It is a type description, not another random generator. |
| `core/game.py`: `GameEngine` | Internal `_state` and `_dice` | Owns the current snapshot. `roll_dice()`, `legal_moves()`, and `move_pawn()` handle a turn. `new_game()` changes the roster; `reset()` retains it. `from_state()` starts from a validated scenario. `state`, `active_player`, `winner`, and `can_roll` are read-only properties. |
| `core/exceptions.py`: domain exceptions | Error messages | `GameError` is the common base. `InvalidSetupError`, `InvalidMoveError`, `InvalidRollError`, and `InvalidTurnError` identify rejected operations. `GameOverError` is an `InvalidTurnError` for actions after victory. The controller catches `GameError` to display feedback. |

`Game` in `core/game.py` is an older name for `GameEngine`, not a second
implementation. Keeping the alias preserves the existing public import.

The GUI files turn input into engine calls and snapshots into pictures:

| File and class | Main data | Responsibility and important methods |
| --- | --- | --- |
| `gui/game_controller.py`: `GameController(QObject)` | `_engine`, `_last_roll`, `_last_roller`, `_selected_pawn`, `_message` | Handles `roll_dice()`, `move_pawn()`, `new_game()`, and `load_state()`. Calls the engine and prepares feedback. `updated` tells the window to refresh; `game_won` requests the victory dialog. |
| `gui/main_window.py`: `MainWindow(QMainWindow)` | Controller, `board_widget`, sidebar, victory dialog | Builds the layout and connects signals. `_refresh_view()` updates all views together; `_start_new_game()` applies the selected count; `_announce_winner()` opens the dialog. `set_state()` loads a playable scenario through the controller. |
| `gui/game_sidebar.py`: `GameSidebar(QFrame)` | Labels, buttons, human-count selector | `set_turn()` displays controller data and enables the die button. `selected_player_count` reads the number of humans for the next game. Button presses emit `roll_requested` or `new_game_requested`; this widget does not change game data. |
| `gui/board_widget.py`: `BoardWidget(QWidget)` | `_state`, allowed pawn IDs, last selected pawn, renderer | `paintEvent()` paints the board. `mousePressEvent()` checks pawn circles and emits `pawn_clicked`. `mouseMoveEvent()` updates the cursor and tooltip. `set_state()`, `set_available_moves()`, and `set_selected_pawn()` supply display data. |
| `gui/board_geometry.py`: `BoardGeometry` | Viewport `width`, `height`, `padding`; fixed grid coordinates | Converts grid cells to pixels using `point()` and `cell_center()`. `cell_for()` maps logical progress; `pawn_placements()` lays out all tokens, including stacks. `cell_at()` performs the inverse pixel-to-cell conversion. No Qt or move decisions are involved. |
| `gui/board_geometry.py`: `PawnPlacement` | Owner color, pawn ID, center, radius | Records one visible pawn circle. `contains()` checks a mouse point against that same circle, keeping drawing and selection aligned. |
| `gui/pawn_renderer.py`: `PawnRenderer` | No persistent data | `paint()` draws numbered tokens and their move/selection outlines at the supplied placements. It knows how to draw tokens, not how they move. |

`gui/styles.py` contains the shared player palettes and Qt stylesheet. The
board, renderer, sidebar, and application all read those definitions, so they
use the same colors and fonts.

The four `__init__.py` files in `Ludo/`, `core/`, `gui/`, and `ai/` are empty
package markers. They perform no imports or initialization.
The `ai` package contains no opponent implementation.

`tools/configure_cache.py` is a setup script, not part of a game turn.
`configure_cache()` writes a small `.pth` startup file into this project's
virtual environment and configures its pip cache. Python then sends bytecode
to `.cache/python` in subsequent processes. Its `main()` function just runs
that setup and prints the cache location. This mechanism exists because the
project explicitly keeps generated files under one directory.

### Following a complete turn

1. **Start:** the installed `ludo` command calls `main.main()`.
   `application.create_application()` creates Qt before any widgets exist.
2. **Create the game:** `GameEngine.__init__()` calls `new_game()` to create
   `Player` and `Pawn` objects, then a validated `GameState`. Every pawn
   initially has progress -1. The engine retains the chosen die.
3. **Show the board:** `MainWindow` creates its controller, sidebar, and board,
   then calls `_refresh_view()`. Qt calls `BoardWidget.paintEvent()`, which
   paints the board and asks `BoardGeometry` for token positions and
   `PawnRenderer` to paint them. Resizing repeats this calculation at the new
   widget size; it never changes pawn progress.
4. **Roll:** the sidebar's Roll Dice button emits `roll_requested`, connected
   to `GameController.roll_dice()`. That calls `GameEngine.roll_dice()`, which
   checks the turn phase before asking `Dice.roll()` for a value.
5. **Find moves:** the engine's `_movable_pawns()` calls `Board.destination()`
   for each active pawn. A playable roll becomes `pending_roll`; an unplayable
   roll automatically resolves the turn. The controller emits `updated`,
   and `_refresh_view()` displays the result, legal rings, and button state.
6. **Choose a pawn:** `BoardWidget.mousePressEvent()` checks the current pawn
   circles, allowed IDs, and active color. A legal circle emits
   `pawn_clicked(color, pawn_id)`, connected to the controller's `move_pawn()`.
   The controller calls the engine, which independently checks legality.
7. **Apply the move:** `GameEngine.move_pawn()` calculates the destination
   through `Board`, copies the active pawn collection, replaces the selected
   pawn, and calls `_players_after_capture()`. Captured opponents are copied
   back to base. A validated new snapshot replaces `_state` only at the end.
8. **Resolve the turn:** `_next_player_index()` keeps the same player after a
   six; otherwise it advances one position and wraps to the first player.
   The pending roll is consumed. The controller describes the accepted move
   and emits `updated`, so the new snapshot is drawn immediately.
9. **Finish:** if `moved_player.has_won` is true, the engine records the winner
   and ends the turn immediately. The controller emits `game_won`, and
   `MainWindow._announce_winner()` opens the notification. `can_roll` is false
   until New Game creates a fresh snapshot.

### Python features worth recognizing

- `@dataclass` generates ordinary initialization and comparison methods.
  `frozen=True` prevents normal attribute assignment; tuples prevent changes
  to player and pawn collections. `slots=True` limits those data objects to
  their declared fields.
- `replace(old_object, field=new_value)` creates another dataclass object.
  The engine uses it to preserve old snapshots rather than edit them. A local
  list used while building a move is converted back to a tuple before it is
  stored; the live snapshot never contains that mutable list.
- `@property` allows reads such as `engine.state` and `pawn.finished`.
  Without a setter, callers cannot normally assign to those properties.
  Controller properties also let the window read data without reaching into
  the controller's internal engine.
- `@classmethod` supplies `cls`, used by constructors such as `from_state()`
  and board calculations using class constants. `@staticmethod` marks a helper
  that needs neither `self` nor `cls`, such as capture feedback counting.
- A Qt `Signal` announces an event; `.connect(handler)` names the method to
  call for it. `@Slot` marks a Qt handler. These are direct connections between
  the existing objects, with no additional event framework.
- `MappingProxyType` makes the shared coordinate and color dictionaries
  read-only. Board rotations define the repeated quadrants once rather than
  maintaining four independently copied routes.

[Back to the README](../README.md)
