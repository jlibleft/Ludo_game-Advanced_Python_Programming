# Project review

This page records the Stage 4.5 review. See the [testing guide](testing.md)
for the current suite.

## Stage 4.5 review and professor feedback

The review used the feedback relayed in the project conversation, this guide,
`AGENTS.md`, the source/tests, and Git history. Commit `b355995` ("improvements
after consultations") records the relevant naming, imports, Ruff, and build
changes. No separate original professor rubric or instruction document was
found in the project; full compliance with an unseen rubric cannot be verified.

| Explicit feedback relayed by the student | Preserved implementation |
| --- | --- |
| Add more Ruff checks | Keep the expanded lint families in `pyproject.toml`; run lint and format checks. |
| Use descriptive names rather than `a` and `b` | Keep names such as `lower_bound`, `upper_bound`, and `pawn_id`; clarify stack dimensions as `column_count`, `row_count`, and `pawns_in_row`. |
| Reconsider `setup.py` with uv | Keep dependencies and build metadata in `pyproject.toml`, the `uv_build` backend, and `uv.lock`. `setup.py` remains absent. |
| Consider empty package markers, underscore names, and access | Keep package markers empty, explicit module imports, internal `_name` attributes/helpers, and read-only public properties. |

The specific choice of `__all__` tuples, a single leading underscore rather
than name mangling, frozen snapshots, Google-style docstrings, selected Ruff
families, and the exact class split are established project conventions.
They are preserved, but are not presented as verbatim professor instructions.
Function `Args` and `Returns` documentation, uv usage, and centralized caches
also follow the student's explicit earlier requests.

The changes are focused on reading the existing implementation:

- `core/game.py`: replace the nested capture expression with an ordinary
  loop, update the selected pawn through a copied list, and reuse
  `Board.MAX_DICE` rather than declaring another value of six.
- `core/state.py`: give the active index a short, descriptive local name so
  its type and range checks are easier to read. Validation is unchanged.
- `gui/game_controller.py`: use `_reset_feedback()` for initialization, reset,
  and scenario loading; count actual captures with explicit loops; combine
  two identical message branches.
- `gui/board_widget.py`: build star vertices and find clicked pawns with
  explicit loops. The drawing and click order are unchanged.
- `gui/board_geometry.py`: name stack dimensions and the occupied part of a
  row separately, without changing coordinates or token sizes.
- `gui/game_sidebar.py`: keep the New Game button as a local variable because
  no later method needs it. Retain the displayed-player-count field: it keeps
  turn refreshes from overwriting a selection for the next game.
- `config.py` and `tests/test_application.py`: correct the existing window
  title to the Stage 1 requirement, `Ludo - Chińczyk`, and check that exact text.
- `tests/test_game_interaction.py`: add a regression test for opening a
  playable pending roll while retaining the injected dice source.
- `README.md` and `AGENTS.md`: record the review, requirement sources, and
  student-oriented maintenance guidance.

No source files were removed or merged, and no public classes or APIs were
removed. Each existing module has a distinct role; merging them would mix
game data, rules, input routing, or drawing. The small `RandomSource` protocol
keeps test dice understandable, and the engine's separate roll validation
still protects against an overriding dice implementation. The `Game` alias
and existing snapshot APIs remain compatible. No future stage was implemented.

The Stage 4.5 baseline was **192 passed, 0 failed**. After refactoring it was
**193 passed, 0 failed**, with the existing suite retained. A separate
double-scaling run passed all **26** board/interaction cases. Native X11 startup,
rolling, pawn selection, a bonus roll, victory notification, and restart were
also exercised at a device pixel ratio of 2. The complete two-player game is
verified with simulated Qt input, not a claim that two people manually played
it. Ruff lint/format, compilation, and Git whitespace checks passed as well.

[Back to the README](../README.md)
