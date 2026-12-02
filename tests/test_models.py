"""Validate pawn/player models and immutable game snapshots."""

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
from Ludo.core.player import Player, PlayerColor, PlayerRole
from Ludo.core.state import GameState


@pytest.mark.parametrize("progress", [-2, True])
def test_invalid_progress_is_rejected(progress: object) -> None:
    """Verify that a pawn rejects out-of-range or wrong-type progress.

    Args:
        progress: The parametrized invalid logical pawn position.
    """
    with pytest.raises(InvalidMoveError):
        Pawn(0, progress)


def test_player_needs_four_ordered_pawns_and_an_immutable_color() -> None:
    """Verify player color, pawn ordering, and immutability checks."""
    with pytest.raises(InvalidSetupError):
        Player(PlayerColor.RED, (Pawn(0),))
    with pytest.raises(InvalidSetupError):
        Player(PlayerColor.RED, (Pawn(0), Pawn(0), Pawn(2), Pawn(3)))
    with pytest.raises(InvalidSetupError):
        Player("red")
    player = Player(PlayerColor.RED)
    assert player.role == PlayerRole.HUMAN
    with pytest.raises(FrozenInstanceError):
        player.color = PlayerColor.BLUE


def test_invalid_active_player_index_is_rejected() -> None:
    """Verify that snapshots reject invalid active-player indices."""
    index = 2
    players = (Player(PlayerColor.RED), Player(PlayerColor.BLUE))
    with pytest.raises(InvalidSetupError):
        GameState(players, active_player_index=index)


def test_rosters_require_immutable_collections_and_two_distinct_players() -> (
    None
):
    """Verify roster size, immutable collections, and unique colors."""
    red = Player(PlayerColor.RED)
    blue = Player(PlayerColor.BLUE)
    with pytest.raises(InvalidSetupError):
        GameState([red, blue])
    with pytest.raises(InvalidSetupError, match="2 to 4 players"):
        GameState((red,))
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
