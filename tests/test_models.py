"""Coordinate mapping and validation of immutable game snapshots."""

from dataclasses import FrozenInstanceError, replace

import pytest

from Ludo.core.board import Board
from Ludo.core.exceptions import (
    InvalidMoveError,
    InvalidRollError,
    InvalidSetupError,
)
from Ludo.core.game import GameEngine
from Ludo.core.pawn import Pawn
from Ludo.core.player import Player, PlayerColor
from Ludo.core.state import GameState


@pytest.mark.parametrize(
    ("progress", "offset", "expected"),
    [
        (0, 0, 0),
        (0, 14, 14),
        (0, 28, 28),
        (0, 42, 42),
        (55, 0, 55),
        (41, 14, 55),
        (42, 14, 0),
        (55, 42, 41),
        (-1, 0, None),
        (56, 14, None),
        (60, 28, None),
        (61, 42, None),
    ],
)
def test_shared_track_coordinates(
    progress: int, offset: int, expected: int | None
) -> None:
    """Verify logical-to-absolute track mapping and private positions.

    Args:
        progress: The parametrized logical pawn position.
        offset: The player's parametrized starting offset.
        expected: The expected absolute square, or None off the shared
            track.
    """
    assert Board.shared_position(progress, offset) == expected


@pytest.mark.parametrize("offset", [1, -13, 52, True, 0.0])
def test_invalid_starting_offsets_are_rejected(offset: object) -> None:
    """Verify that invalid starting offsets raise a move error.

    Args:
        offset: A parametrized unsupported starting offset or wrong-
            type value.
    """
    with pytest.raises(InvalidMoveError):
        Board.shared_position(0, offset)


@pytest.mark.parametrize("progress", [-2, 62, True, 0.0, "0"])
def test_invalid_progress_is_rejected(progress: object) -> None:
    """Verify that a pawn rejects out-of-range or wrong-type progress.

    Args:
        progress: The parametrized invalid logical pawn position.
    """
    with pytest.raises(InvalidMoveError):
        Pawn(0, progress)


@pytest.mark.parametrize("pawn_id", [-1, 4, True, 0.0])
def test_invalid_pawn_identity_is_rejected(pawn_id: object) -> None:
    """Verify that a pawn rejects invalid IDs.

    Args:
        pawn_id: A parametrized out-of-range or wrong-type pawn ID.
    """
    with pytest.raises(InvalidSetupError):
        Pawn(pawn_id)


def test_player_needs_four_ordered_pawns_and_an_immutable_color() -> None:
    """Verify player color, pawn ordering, and immutability checks."""
    with pytest.raises(InvalidSetupError):
        Player(PlayerColor.RED, (Pawn(0),))
    with pytest.raises(InvalidSetupError):
        Player(PlayerColor.RED, (Pawn(0), Pawn(0), Pawn(2), Pawn(3)))
    with pytest.raises(InvalidSetupError):
        Player("red")
    player = Player(PlayerColor.RED)
    with pytest.raises(FrozenInstanceError):
        player.color = PlayerColor.BLUE


@pytest.mark.parametrize("index", [-1, 2, True, 0.0])
def test_invalid_active_player_index_is_rejected(index: object) -> None:
    """Verify that snapshots reject invalid active-player indices.

    Args:
        index: A parametrized out-of-range or wrong-type active-player
            index.
    """
    players = (Player(PlayerColor.RED), Player(PlayerColor.BLUE))
    with pytest.raises(InvalidSetupError):
        GameState(players, active_player_index=index)


def test_states_reject_mutable_collections_and_duplicate_colors() -> None:
    """Verify immutable roster requirements and unique player colors."""
    red = Player(PlayerColor.RED)
    blue = Player(PlayerColor.BLUE)
    with pytest.raises(InvalidSetupError):
        GameState([red, blue])
    with pytest.raises(InvalidSetupError):
        Player(PlayerColor.RED, list(red.pawns))
    with pytest.raises(InvalidSetupError):
        GameState((red, red))


def test_opponents_cannot_share_unsafe_track_squares_in_a_snapshot() -> None:
    """Verify that snapshots reject opposing pawns on an unsafe square."""
    red = Player(PlayerColor.RED, (Pawn(0, 15), Pawn(1), Pawn(2), Pawn(3)))
    blue = Player(PlayerColor.BLUE, (Pawn(0, 1), Pawn(1), Pawn(2), Pawn(3)))
    with pytest.raises(InvalidSetupError):
        GameState((red, blue))


def test_snapshot_cannot_have_an_unplayable_pending_roll() -> None:
    """Verify that a pending roll must be valid and have a legal move."""
    players = (Player(PlayerColor.RED), Player(PlayerColor.BLUE))
    with pytest.raises(InvalidSetupError):
        GameState(players, pending_roll=1)
    with pytest.raises(InvalidRollError):
        GameState(players, pending_roll=7)


def test_winner_flag_requires_four_finished_pawns_and_a_closed_turn() -> None:
    """Verify that winner flags agree with finished pawns and turn state."""
    red = Player(PlayerColor.RED)
    blue = Player(PlayerColor.BLUE)
    with pytest.raises(InvalidSetupError):
        GameState((red, blue), winner=PlayerColor.RED)
    winner = replace(
        red, pawns=tuple(Pawn(pawn_id, Board.FINISH) for pawn_id in range(4))
    )
    with pytest.raises(InvalidSetupError):
        GameState((winner, blue))
    with pytest.raises(InvalidSetupError):
        GameState(
            (winner, blue), active_player_index=1, winner=PlayerColor.RED
        )
    with pytest.raises(InvalidSetupError):
        GameState((winner, blue), pending_roll=6, winner=PlayerColor.RED)
    finished = GameState((winner, blue), winner=PlayerColor.RED)
    assert GameEngine.from_state(finished).winner == winner


def test_snapshot_rejects_multiple_winners() -> None:
    """Verify that snapshots cannot declare more than one winner."""
    pawns = tuple(Pawn(pawn_id, Board.FINISH) for pawn_id in range(4))
    players = (Player(PlayerColor.RED, pawns), Player(PlayerColor.BLUE, pawns))
    with pytest.raises(InvalidSetupError):
        GameState(players, winner=PlayerColor.RED)


def test_engine_rejects_objects_that_are_not_state_snapshots() -> None:
    """Verify that scenario construction requires a GameState object."""
    with pytest.raises(InvalidSetupError):
        GameEngine.from_state(None)
