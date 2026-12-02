"""Check the board route, progress mapping, scaling, and shared-square layout."""

from dataclasses import replace
from itertools import combinations
from math import hypot

import pytest

from Ludo.core.board import Board
from Ludo.core.pawn import Pawn
from Ludo.core.player import Player, PlayerColor
from Ludo.core.state import GameState
from Ludo.gui.board_geometry import BoardGeometry, GridCell


def _stack_state(count: int) -> GameState:
    """Create a valid snapshot with selected pawns on the red safe square.

    Args:
        count: Number of pawns to place on the shared safe square, up to 16.

    Returns:
        A four-player snapshot, with remaining pawns in their bases.
    """
    players = []
    for player_index, color in enumerate(PlayerColor):
        player = Player(color)
        progress = (-player.starting_offset) % Board.TRACK_LENGTH
        players.append(
            replace(
                player,
                pawns=tuple(
                    replace(pawn, progress=progress)
                    if player_index * Board.PAWNS_PER_PLAYER + pawn.id < count
                    else pawn
                    for pawn in player.pawns
                ),
            )
        )
    return GameState(tuple(players))


def test_shared_track_has_unique_connected_grid_cells() -> None:
    """Verify a complete closed route within the cross matching the engine."""
    track = BoardGeometry.SHARED_TRACK
    assert len(track) == len(set(track)) == Board.TRACK_LENGTH
    assert all(0 <= row < 15 and 0 <= column < 15 for row, column in track)
    for current, following in zip(track, (*track[1:], track[0]), strict=True):
        assert (
            max(abs(current[0] - following[0]), abs(current[1] - following[1]))
            == 1
        )


@pytest.mark.parametrize(
    ("color", "expected"),
    [
        (PlayerColor.RED, ((7, 1), (7, 2), (7, 3), (7, 4), (7, 5))),
        (PlayerColor.BLUE, ((1, 7), (2, 7), (3, 7), (4, 7), (5, 7))),
        (PlayerColor.GREEN, ((7, 13), (7, 12), (7, 11), (7, 10), (7, 9))),
        (PlayerColor.YELLOW, ((13, 7), (12, 7), (11, 7), (10, 7), (9, 7))),
    ],
)
def test_private_home_stretches_follow_the_complete_shared_route(
    color: PlayerColor, expected: tuple[GridCell, ...]
) -> None:
    """Verify every home cell and continuity from the last track cell.

    Args:
        color: The parametrized player color.
        expected: Five expected home cells in movement order.
    """
    geometry = BoardGeometry(750, 750)
    player = Player(color)
    expected_start = {
        PlayerColor.RED: (6, 0),
        PlayerColor.BLUE: (0, 8),
        PlayerColor.GREEN: (8, 14),
        PlayerColor.YELLOW: (14, 6),
    }[color]
    assert geometry.cell_for(player, Pawn(0, 0)) == expected_start
    assert geometry.START_COLORS[player.starting_offset] == color
    assert set(geometry.START_COLORS) == Board.SAFE_SQUARES
    wrap_progress = (-player.starting_offset) % Board.TRACK_LENGTH
    assert geometry.cell_for(player, Pawn(0, wrap_progress)) == (6, 0)
    assert geometry.HOME_STRETCHES[color] == expected
    assert (
        tuple(
            geometry.cell_for(player, Pawn(0, progress))
            for progress in range(Board.HOME_STRETCH_START, Board.FINISH)
        )
        == expected
    )
    last_shared_cell = geometry.cell_for(
        player, Pawn(0, Board.HOME_STRETCH_START - 1)
    )
    assert last_shared_cell is not None
    assert (
        sum(
            abs(previous - following)
            for previous, following in zip(
                last_shared_cell, expected[0], strict=True
            )
        )
        == 1
    )


def test_base_and_finish_pawns_have_separate_dedicated_slots() -> None:
    """Verify that each of 16 pawns has distinct base and finish locations."""
    geometry = BoardGeometry(750, 750)
    finish_cells = {
        PlayerColor.RED: (7, 6),
        PlayerColor.BLUE: (6, 7),
        PlayerColor.GREEN: (7, 8),
        PlayerColor.YELLOW: (8, 7),
    }
    bases, finishes = set(), set()
    for color in PlayerColor:
        player = Player(color)
        for pawn_id in range(4):
            base = Pawn(pawn_id)
            finished = Pawn(pawn_id, Board.FINISH)
            assert geometry.cell_for(player, base) is None
            assert geometry.cell_for(player, finished) is None
            bases.add(geometry.pawn_center(player, base))
            finish = geometry.pawn_center(player, finished)
            finishes.add(finish)
            assert geometry.cell_at(*finish) == finish_cells[color]
    assert len(bases) == len(finishes) == 16
    assert bases.isdisjoint(finishes)


@pytest.mark.parametrize(
    ("width", "height"),
    [(1100, 800), (400, 900)],
)
def test_square_viewport_and_inverse_mapping_survive_resizing(
    width: int, height: int
) -> None:
    """Verify centered bounds and all shared-cell pixel round trips.

    Args:
        width: The parametrized widget width.
        height: The parametrized widget height.
    """
    geometry = BoardGeometry(width, height)
    origin_x, origin_y = geometry.origin
    assert geometry.side == min(width, height) - 2 * geometry.padding
    assert origin_x + geometry.side / 2 == width / 2
    assert origin_y + geometry.side / 2 == height / 2
    for cell in geometry.SHARED_TRACK:
        assert geometry.cell_at(*geometry.cell_center(cell)) == cell
    assert geometry.cell_at(origin_x - 1, origin_y) is None
    assert geometry.cell_at(origin_x + geometry.side, origin_y) is None


@pytest.mark.parametrize("count", [2, 5, 16])
def test_stacks_remain_distinguishable_and_fit_inside_the_shared_square(
    count: int,
) -> None:
    """Verify small, mixed-color, and maximum safe-square stacks.

    Args:
        count: The parametrized number of pawns sharing a safe square.
    """
    geometry = BoardGeometry(900, 900)
    placements = geometry.pawn_placements(_stack_state(count))
    target = geometry.SHARED_TRACK[0]
    stacked = [
        pawn
        for pawn in placements
        if geometry.cell_at(pawn.center_x, pawn.center_y) == target
    ]
    assert len(placements) == 16
    assert len(stacked) == count
    assert len({(pawn.center_x, pawn.center_y) for pawn in stacked}) == count
    center_x, center_y = geometry.cell_center(target)
    for pawn in stacked:
        assert (
            abs(pawn.center_x - center_x) + pawn.radius
            < geometry.cell_size / 2
        )
        assert (
            abs(pawn.center_y - center_y) + pawn.radius
            < geometry.cell_size / 2
        )
        assert pawn.contains(pawn.center_x, pawn.center_y)
        assert not pawn.contains(
            pawn.center_x + 2 * pawn.radius, pawn.center_y
        )
    for first, second in combinations(stacked, 2):
        assert (
            hypot(
                first.center_x - second.center_x,
                first.center_y - second.center_y,
            )
            >= first.radius + second.radius
        )
