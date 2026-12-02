"""Check bot decisions and automatic engine actions without importing Qt."""

import random
from collections.abc import Sequence
from dataclasses import replace
from unittest.mock import Mock

import pytest

from Ludo.core.board import Board
from Ludo.core.bot import Bot
from Ludo.core.dice import Dice
from Ludo.core.exceptions import InvalidSetupError
from Ludo.core.game import GameEngine
from Ludo.core.pawn import Pawn
from Ludo.core.player import Player, PlayerColor, PlayerRole
from Ludo.core.state import GameState

_BASE_PAWNS = (Board.BASE,) * Board.PAWNS_PER_PLAYER


def _game(
    rolls: Sequence[object],
    positions: tuple[tuple[int, ...], ...] = (_BASE_PAWNS, _BASE_PAWNS),
    roles: tuple[PlayerRole, ...] = (PlayerRole.BOT, PlayerRole.HUMAN),
) -> GameEngine:
    """Prepare a validated bot scenario with a finite dice sequence.

    Args:
        rolls: Dice results to supply in order.
        positions: Four logical pawn positions for each selected player.
        roles: Human or bot ownership in the same order as positions.

    Returns:
        The initialized engine with a controlled dice source.
    """
    source = Mock()
    source.randint.side_effect = rolls
    players = tuple(
        Player(
            color,
            tuple(
                Pawn(pawn_id, progress) for pawn_id, progress in enumerate(row)
            ),
            role=role,
        )
        for color, row, role in zip(
            tuple(PlayerColor)[: len(positions)], positions, roles, strict=True
        )
    )
    return GameEngine.from_state(
        GameState(players), dice=Dice(random_source=source)
    )


@pytest.mark.parametrize(
    ("positions", "roll", "legal_ids", "expected"),
    [
        ((-1, 10, 20, Board.FINISH), 6, (0, 1, 2), 0),
        ((-1, 10, 30, Board.FINISH), 6, (0, 1, 2), 2),
        ((10, Board.FINISH, 10, Board.FINISH), 2, (2, 0), 2),
    ],
)
def test_bot_selects_a_legal_pawn_without_mutating_the_player(
    positions: tuple[int, ...],
    roll: int,
    legal_ids: tuple[int, ...],
    expected: int,
) -> None:
    """Cover release preference, progress preference, and stable legal ties.

    Args:
        positions: Initial pawn progress for the decision.
        roll: The playable dice result.
        legal_ids: The engine-approved choices, including their tie order.
        expected: The expected pawn ID for this scenario.
    """
    player = Player(
        PlayerColor.RED,
        tuple(
            Pawn(pawn_id, progress)
            for pawn_id, progress in enumerate(positions)
        ),
        role=PlayerRole.BOT,
    )
    original_pawns = player.pawns
    assert Bot.choose_pawn(player, roll, legal_ids) == expected
    assert player.pawns is original_pawns
    assert tuple(pawn.progress for pawn in player.pawns) == positions


def test_bot_rejects_an_empty_move_list() -> None:
    """Require the caller to provide at least one legal pawn."""
    with pytest.raises(ValueError, match="No legal moves"):
        Bot.choose_pawn(Player(PlayerColor.RED), 6, ())


def test_new_game_assigns_roles_without_changing_the_selected_roster() -> None:
    """Accept string and enum colors and default other players to human."""
    count = 2
    colors = tuple(PlayerColor)[:count]
    game = GameEngine(colors, bot_colors=(colors[-1].value,))
    assert tuple(player.color for player in game.state.players) == colors
    assert tuple(player.role for player in game.state.players) == (
        (PlayerRole.HUMAN,) * (count - 1) + (PlayerRole.BOT,)
    )
    assert all(
        pawn.in_base for player in game.state.players for pawn in player.pawns
    )


def test_invalid_bot_configuration_preserves_the_pending_game() -> None:
    """Reject a bot color outside the roster before replacing live state."""
    bot_colors = ("green",)
    game = _game([6, 1])
    game.roll_dice()
    before = game.state
    with pytest.raises(InvalidSetupError):
        game.new_game(("red", "blue"), bot_colors=bot_colors)
    assert game.state is before
    game.move_pawn(0)
    assert game.roll_dice() == 1


def test_step_bot_does_not_consume_a_human_turn_or_its_die() -> None:
    """Ignore bot steps both before and after a human has rolled."""
    game = _game([6], roles=(PlayerRole.HUMAN, PlayerRole.BOT))
    before = game.state
    assert not game.is_bot_turn
    assert not game.step_bot()
    assert game.state is before
    assert game.roll_dice() == 6
    pending = game.state
    assert not game.step_bot()
    assert game.state is pending


def test_bot_takes_one_action_per_step_and_consumes_its_bonus_correctly() -> (
    None
):
    """Separate rolling from movement and retain a six's additional roll."""
    game = _game([6, 2])
    initial = game.state
    assert game.step_bot()
    assert game.state.pending_roll == 6
    assert all(pawn.in_base for pawn in game.active_player.pawns)
    assert game.step_bot()
    assert game.active_player.pawns[0].progress == 0
    assert game.state.pending_roll is None
    assert game.is_bot_turn
    assert game.step_bot()
    assert game.state.pending_roll == 2
    assert game.active_player.pawns[0].progress == 0
    assert game.step_bot()
    assert game.state.players[0].pawns[0].progress == 2
    assert game.active_player.color == PlayerColor.BLUE
    assert not game.step_bot()
    assert initial.players[0].pawns[0].in_base


def test_bot_wins_with_an_exact_roll_and_stops_immediately() -> None:
    """End a bot game even when its winning result would normally give a bonus."""
    roll = 6
    game = _game(
        [roll],
        ((Board.FINISH,) * 3 + (Board.FINISH - roll,), _BASE_PAWNS),
    )
    assert game.step_bot()
    assert game.step_bot()
    assert game.winner is not None
    assert game.winner.has_won
    assert game.state.pending_roll is None
    finished = game.state
    assert not game.is_bot_turn
    assert not game.step_bot()
    assert game.state is finished


def test_loading_and_resetting_a_snapshot_preserve_roles_and_the_die() -> None:
    """Retain bot ownership through loaded turns, moves, and a reset."""
    game = _game([6, 2])
    loaded = replace(game.state, active_player_index=1)
    resumed = GameEngine.from_state(loaded)
    assert resumed.state is loaded
    assert not resumed.is_bot_turn
    assert resumed.state.players[0].role == PlayerRole.BOT
    assert game.step_bot()
    assert game.step_bot()
    game.reset()
    assert tuple(player.role for player in game.state.players) == (
        PlayerRole.BOT,
        PlayerRole.HUMAN,
    )
    assert game.state.active_player_index == 0
    assert all(
        pawn.in_base for player in game.state.players for pawn in player.pawns
    )
    assert game.step_bot()
    assert game.active_player.color == PlayerColor.BLUE


def test_seeded_bot_game_finishes_without_human_or_gui_actions() -> None:
    """Play a complete four-bot game through the engine's bot API."""
    colors = tuple(PlayerColor)
    game = GameEngine(colors, bot_colors=colors, dice=Dice(random.Random(42)))
    for _ in range(5000):
        assert game.step_bot()
        if game.winner is not None:
            break
    else:
        pytest.fail("The seeded bot game did not finish in 5,000 actions.")
    assert sum(player.has_won for player in game.state.players) == 1
    assert game.winner.has_won
    assert all(player.role == PlayerRole.BOT for player in game.state.players)
    assert game.state.pending_roll is None
    assert not game.step_bot()
