"""Exercise human button/mouse actions, controller safety, and whole games."""

import random
from collections.abc import Callable, Iterator, Sequence
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLabel,
    QMessageBox,
    QPushButton,
)

from Ludo.core.board import Board
from Ludo.core.dice import Dice
from Ludo.core.game import GameEngine
from Ludo.core.pawn import Pawn
from Ludo.core.player import Player, PlayerColor, PlayerRole
from Ludo.core.state import GameState
from Ludo.gui.main_window import MainWindow

_WindowFactory = Callable[[GameEngine], MainWindow]


def _game(
    rolls: Sequence[int],
    positions: tuple[tuple[int, ...], ...] | None = None,
    colors: tuple[PlayerColor, ...] = (PlayerColor.RED, PlayerColor.BLUE),
    bot_colors: tuple[PlayerColor, ...] = (),
) -> GameEngine:
    """Create a validated GUI scenario with controlled dice results.

    Args:
        rolls: The sequence of results supplied by the injected random source.
        positions: Four pawn positions per player, or None for all bases.
        colors: The player colors in turn order.
        bot_colors: Selected colors controlled by the bot.

    Returns:
        An engine initialized with the requested scenario and dice source.
    """
    source = Mock()
    source.randint.side_effect = rolls
    if positions is None:
        return GameEngine(
            colors, bot_colors=bot_colors, dice=Dice(random_source=source)
        )
    players = tuple(
        Player(
            color,
            tuple(
                Pawn(pawn_id, progress) for pawn_id, progress in enumerate(row)
            ),
            role=PlayerRole.BOT if color in bot_colors else PlayerRole.HUMAN,
        )
        for color, row in zip(colors, positions, strict=True)
    )
    return GameEngine.from_state(
        GameState(players), dice=Dice(random_source=source)
    )


@pytest.fixture
def make_window(application: QApplication) -> Iterator[_WindowFactory]:
    """Open playable test windows and close any owned victory dialogs.

    Args:
        application: The shared offscreen QApplication fixture.

    Yields:
        A factory creating windows around injected game engines.
    """
    windows: list[MainWindow] = []

    def create(engine: GameEngine) -> MainWindow:
        """Show a playable window using a supplied engine.

        Args:
            engine: The controlled game for this window.

        Returns:
            The shown MainWindow after initial layout processing.
        """
        window = MainWindow(engine=engine)
        windows.append(window)
        window.show()
        application.processEvents()
        return window

    yield create
    for window in windows:
        # Also clean up when a timer-lifecycle regression assertion fails.
        for timer in window.findChildren(QTimer):
            timer.stop()
        window.close()
    application.processEvents()


def _button(window: MainWindow, name: str = "rollDiceButton") -> QPushButton:
    """Find a named game button through Qt's public object tree.

    Args:
        window: The game window to inspect.
        name: The Qt object name of the desired button.

    Returns:
        The existing QPushButton with that name.
    """
    button = window.findChild(QPushButton, name)
    assert button is not None
    return button


def _text(window: MainWindow, name: str) -> str:
    """Read a named label without depending on private widget attributes.

    Args:
        window: The game window to inspect.
        name: The label's Qt object name.

    Returns:
        The label's displayed text.
    """
    label = window.findChild(QLabel, name)
    assert label is not None
    return label.text()


def _roll(window: MainWindow) -> None:
    """Press Roll Dice with a real Qt mouse event and flush the repaint.

    Args:
        window: The playable window receiving the action.
    """
    QTest.mouseClick(_button(window), Qt.MouseButton.LeftButton)
    QApplication.processEvents()


def _click_pawn(
    window: MainWindow,
    color: PlayerColor,
    pawn_id: int,
    button: Qt.MouseButton = Qt.MouseButton.LeftButton,
) -> None:
    """Click a pawn at its current scaled position, including within stacks.

    Args:
        window: The game window receiving the action.
        color: The pawn owner's color.
        pawn_id: The owner's pawn ID to locate.
        button: The mouse button used for the selection attempt.
    """
    QApplication.processEvents()
    placement = next(
        pawn
        for pawn in window.board_widget.pawn_placements
        if pawn.color == color and pawn.pawn_id == pawn_id
    )
    QTest.mouseClick(
        window.board_widget,
        button,
        pos=QPoint(round(placement.center_x), round(placement.center_y)),
    )
    QApplication.processEvents()


def _bot_timer(window: MainWindow) -> QTimer:
    """Find the controller's action timer through Qt's public object tree.

    Args:
        window: The playable window whose timer should be inspected.

    Returns:
        The controller-owned single-shot bot timer.
    """
    timer = window.controller.findChild(QTimer)
    assert timer is not None
    return timer


def _advance_bot(window: MainWindow) -> None:
    """Dispatch one queued timer action without waiting for the UI delay.

    Args:
        window: The playable window receiving one automatic action.
    """
    timer = _bot_timer(window)
    assert timer.isActive()
    timer.stop()
    timer.timeout.emit()
    QApplication.processEvents()


def test_roll_move_bonus_and_turn_switch_stay_synchronized(
    make_window: _WindowFactory,
) -> None:
    """Verify controls, die ownership, highlighting, selection, and a bonus.

    Args:
        make_window: The fixture creating and cleaning up game windows.
    """
    engine = _game([6, 2])
    window = make_window(engine)
    controller = window.controller
    original = controller.state
    assert _button(window).isEnabled()
    assert _text(window, "diceResult") == "—"
    assert _text(window, "activePlayer") == "Red"
    _click_pawn(window, PlayerColor.RED, 0)
    assert controller.state is original
    _roll(window)
    assert controller.last_roll == 6
    assert _text(window, "diceResult") == "6"
    assert controller.state.pending_roll == 6
    assert window.board_widget.movable_pawn_ids == (0, 1, 2, 3)
    assert not _button(window).isEnabled()
    placement = window.board_widget.pawn_placements[0]
    image = window.board_widget.grab().toImage()
    ratio = image.devicePixelRatio()
    halo = image.pixelColor(
        round((placement.center_x + placement.radius * 1.12) * ratio),
        round(placement.center_y * ratio),
    )
    assert halo.red() > halo.blue() + 60
    assert halo.green() > halo.blue() + 40
    pending = controller.state
    _roll(window)
    assert controller.state is pending
    controller.roll_dice()
    assert controller.state is pending
    assert controller.last_roll == 6
    _click_pawn(window, PlayerColor.RED, 0)
    assert controller.state.players[0].pawns[0].progress == 0
    assert controller.state.active_player.color == PlayerColor.RED
    assert window.board_widget.selected_pawn == (PlayerColor.RED, 0)
    assert window.board_widget.movable_pawn_ids == ()
    assert "another roll" in _text(window, "gameStatus")
    assert _button(window).isEnabled()
    _roll(window)
    assert controller.last_roll == 2
    assert window.board_widget.movable_pawn_ids == (0,)
    _click_pawn(window, PlayerColor.RED, 0)
    assert controller.state.players[0].pawns[0].progress == 2
    assert controller.state.active_player.color == PlayerColor.BLUE
    assert _text(window, "activePlayer") == "Blue"
    assert _text(window, "diceOwner") == "Last roll · Red"
    assert window.board_widget.state is engine.state


def test_human_can_roll_and_move_using_the_keyboard(
    make_window: _WindowFactory,
) -> None:
    """Use native keyboard controls to roll, select, and move a pawn.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(_game([6, 2]))
    roll_button = _button(window)
    first_pawn = _button(window, "movePawn1Button")
    second_pawn = _button(window, "movePawn2Button")
    assert not first_pawn.isVisible()
    roll_button.setFocus()

    QTest.keyClick(roll_button, Qt.Key.Key_Space)
    assert first_pawn.hasFocus()
    assert second_pawn.accessibleName() == "Move Red pawn 2"
    assert second_pawn.accessibleDescription() == "In base"
    QTest.keyClick(first_pawn, Qt.Key.Key_Tab)
    assert second_pawn.hasFocus()
    QTest.keyClick(second_pawn, Qt.Key.Key_Space)
    assert window.controller.state.active_player.pawns[1].progress == 0
    assert roll_button.hasFocus()

    QTest.keyClick(roll_button, Qt.Key.Key_Space)
    assert second_pawn.hasFocus()
    assert not first_pawn.isEnabled()
    QTest.keyClick(second_pawn, Qt.Key.Key_Space)
    assert window.controller.state.players[0].pawns[1].progress == 2
    assert window.controller.state.active_player.color == PlayerColor.BLUE
    assert roll_button.hasFocus()


def test_invalid_mouse_and_forged_controller_selections_preserve_the_turn(
    make_window: _WindowFactory,
) -> None:
    """Reject base, finished, opposing, right-clicked, and invalid pawn IDs.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(_game([3], ((61, 10, -1, -1), (10, -1, -1, -1))))
    _roll(window)
    before = window.controller.state
    clicks = QSignalSpy(window.board_widget.pawn_clicked)
    for color, pawn_id in (
        (PlayerColor.RED, 0),
        (PlayerColor.RED, 2),
        (PlayerColor.BLUE, 0),
    ):
        _click_pawn(window, color, pawn_id)
        assert window.controller.state is before
    _click_pawn(window, PlayerColor.RED, 1, Qt.MouseButton.RightButton)
    QTest.mouseClick(
        window.board_widget, Qt.MouseButton.LeftButton, pos=QPoint(0, 0)
    )
    assert clicks.count() == 0
    window.controller.move_pawn("blue", 1)
    window.controller.move_pawn("red", 4)
    assert window.controller.state is before
    assert window.board_widget.movable_pawn_ids == (1,)
    assert not _button(window).isEnabled()
    _click_pawn(window, PlayerColor.RED, 1)
    assert clicks.count() == 1
    assert window.controller.state.players[0].pawns[1].progress == 13


def test_victory_disables_play_notifies_once_and_new_game_resets_everything(
    make_window: _WindowFactory,
) -> None:
    """Verify the winning click, notification, terminal guards, and restart.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(_game([1], ((61, 61, 61, 60), (-1, -1, -1, -1))))
    wins = QSignalSpy(window.controller.game_won)
    _roll(window)
    _click_pawn(window, PlayerColor.RED, 3)
    assert window.controller.state.winner == PlayerColor.RED
    assert not _button(window).isEnabled()
    assert window.board_widget.movable_pawn_ids == ()
    assert _text(window, "activePlayer") == "Red wins!"
    assert _text(window, "redFinishCount") == "4/4 finished"
    assert wins.count() == 1
    dialog = window.findChild(QMessageBox, "victoryDialog")
    assert dialog is not None
    assert dialog.isVisible()
    assert dialog.text() == "Red wins!"
    finished = window.controller.state
    window.controller.roll_dice()
    window.controller.move_pawn("red", 3)
    assert window.controller.state is finished
    assert wins.count() == 1
    QTest.mouseClick(
        dialog.button(QMessageBox.StandardButton.Ok), Qt.MouseButton.LeftButton
    )
    QTest.mouseClick(
        _button(window, "newGameButton"), Qt.MouseButton.LeftButton
    )
    QApplication.processEvents()
    assert window.controller.state.winner is None
    assert all(
        pawn.in_base
        for player in window.controller.state.players
        for pawn in player.pawns
    )
    assert window.controller.state.active_player.color == PlayerColor.RED
    assert window.controller.last_roll is None
    assert window.board_widget.selected_pawn is None
    assert _text(window, "diceResult") == "—"
    assert _button(window).isEnabled()
    assert not dialog.isVisible()


def test_hover_and_selection_use_fresh_coordinates_after_resizing(
    make_window: _WindowFactory,
) -> None:
    """Verify pointing feedback and hit testing after a viewport change.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(_game([6]))
    _roll(window)
    window.resize(1300, 900)
    QApplication.processEvents()
    placement = next(
        pawn
        for pawn in window.board_widget.pawn_placements
        if pawn.color == PlayerColor.RED and pawn.pawn_id == 2
    )
    QTest.mouseMove(
        window.board_widget,
        QPoint(round(placement.center_x), round(placement.center_y)),
    )
    QApplication.processEvents()
    assert (
        window.board_widget.cursor().shape()
        == Qt.CursorShape.PointingHandCursor
    )
    assert "red pawn 3" in window.board_widget.toolTip()
    QTest.mouseMove(window.board_widget, QPoint(2, 2))
    QApplication.processEvents()
    assert window.board_widget.cursor().shape() == Qt.CursorShape.ArrowCursor
    _click_pawn(window, PlayerColor.RED, 2)
    assert window.controller.state.players[0].pawns[2].progress == 0
    assert window.controller.state.players[0].pawns[0].in_base


def test_two_local_players_can_complete_a_game_using_only_buttons_and_pawn_clicks(
    make_window: _WindowFactory,
) -> None:
    """Play from all bases to victory through the same inputs as two humans.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(
        GameEngine(
            (PlayerColor.RED, PlayerColor.BLUE),
            dice=Dice(random_source=random.Random(42)),
        )
    )
    played_colors = set()
    for _ in range(2000):
        assert _button(window).isEnabled()
        color = window.controller.state.active_player.color
        played_colors.add(color)
        _roll(window)
        legal = window.controller.legal_moves
        if legal:
            assert not _button(window).isEnabled()
            pawn_id = max(
                legal,
                key=lambda item: (
                    window.controller.state.active_player.pawns[item].progress
                ),
            )
            _click_pawn(window, color, pawn_id)
        assert window.board_widget.state is window.controller.state
        if window.controller.state.winner is not None:
            break
    else:
        pytest.fail(
            "The seeded two-player GUI game did not finish in 2000 rolls."
        )
    assert played_colors == {PlayerColor.RED, PlayerColor.BLUE}
    assert window.controller.state.active_player.has_won
    assert not _button(window).isEnabled()
    dialog = window.findChild(QMessageBox, "victoryDialog")
    assert dialog is not None
    assert dialog.isVisible()


def test_bot_turns_disable_manual_rolls_and_pawn_selection(
    make_window: _WindowFactory,
) -> None:
    """Prevent human commands from consuming a bot's roll or chosen move.

    Args:
        make_window: The game-window factory fixture.
    """
    engine = _game([6], bot_colors=(PlayerColor.RED,))
    window = make_window(engine)
    before = engine.state
    assert window.controller.is_bot_turn
    assert "(bot)" in window.controller.message
    assert not _button(window).isEnabled()
    clicks = QSignalSpy(window.board_widget.pawn_clicked)
    window.controller.roll_dice()
    window.controller.move_pawn("red", 0)
    _click_pawn(window, PlayerColor.RED, 0)
    assert engine.state is before
    assert window.controller.last_roll is None
    _advance_bot(window)
    pending = engine.state
    assert engine.legal_moves() == (0, 1, 2, 3)
    assert window.controller.legal_moves == ()
    assert window.board_widget.movable_pawn_ids == ()
    assert not _button(window, "movePawn1Button").isVisible()
    window.controller.move_pawn("red", 0)
    _click_pawn(window, PlayerColor.RED, 0)
    assert engine.state is pending
    assert clicks.count() == 0
    _advance_bot(window)
    assert engine.state.players[0].pawns[0].progress == 0


def test_bot_timer_really_dispatches_an_automatic_roll(
    make_window: _WindowFactory,
) -> None:
    """Exercise Qt's event loop in addition to the deterministic timeout helper.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(_game([1], bot_colors=(PlayerColor.RED,)))
    updates = QSignalSpy(window.controller.updated)
    _bot_timer(window).setInterval(0)
    assert updates.wait(1000)
    assert window.controller.last_roll == 1
    assert window.controller.last_roller == PlayerColor.RED
    assert _text(window, "activePlayer") == "Blue"
    assert _button(window).isEnabled()
    assert not _bot_timer(window).isActive()


def test_bot_victory_notifies_once_and_stops_automatic_actions(
    make_window: _WindowFactory,
) -> None:
    """Stop bot play at victory and allow New Game after dismissing the dialog.

    Args:
        make_window: The game-window factory fixture.
    """
    roll = 6
    engine = _game(
        [roll],
        ((Board.FINISH,) * 3 + (Board.FINISH - roll,), (-1,) * 4),
        bot_colors=(PlayerColor.RED,),
    )
    window = make_window(engine)
    wins = QSignalSpy(window.controller.game_won)
    _advance_bot(window)
    _advance_bot(window)
    assert engine.state.winner == PlayerColor.RED
    assert wins.count() == 1
    assert not _bot_timer(window).isActive()
    assert not _button(window).isEnabled()
    assert window.board_widget.movable_pawn_ids == ()
    dialog = window.findChild(QMessageBox, "victoryDialog")
    assert dialog is not None
    assert dialog.isVisible()
    assert dialog.text() == "Red wins!"
    QTest.mouseClick(
        dialog.button(QMessageBox.StandardButton.Ok), Qt.MouseButton.LeftButton
    )
    QTest.mouseClick(
        _button(window, "newGameButton"), Qt.MouseButton.LeftButton
    )
    assert engine.state.winner is None
    assert engine.active_player.role == PlayerRole.HUMAN
    assert window.controller.last_roll is None
    assert _button(window).isEnabled()


def test_loading_a_human_snapshot_cancels_the_queued_bot_action(
    make_window: _WindowFactory,
) -> None:
    """Cancel obsolete scheduled work when a different scenario is loaded.

    Args:
        make_window: The game-window factory fixture.
    """
    engine = _game([6], bot_colors=(PlayerColor.RED,))
    window = make_window(engine)
    original = engine.state
    assert _bot_timer(window).isActive()
    loaded = GameEngine((PlayerColor.GREEN, PlayerColor.YELLOW)).state
    window.set_state(loaded)
    assert window.controller.state is loaded
    assert not _bot_timer(window).isActive()
    assert _button(window).isEnabled()
    assert engine.state is original


def test_closing_the_window_cancels_its_queued_bot_action(
    make_window: _WindowFactory,
) -> None:
    """Prevent hidden bot games from continuing after their window closes.

    Args:
        make_window: The game-window factory fixture.
    """
    window = make_window(_game([6], bot_colors=(PlayerColor.RED,)))
    before = window.controller.state
    assert _bot_timer(window).isActive()
    window.close()
    assert not _bot_timer(window).isActive()
    QApplication.processEvents()
    assert window.controller.state is before


@pytest.mark.parametrize("count", [1, 4])
def test_new_game_preserves_the_selected_human_count_when_bots_fill_the_roster(
    make_window: _WindowFactory, count: int
) -> None:
    """Display humans rather than the total roster after a bot game starts.

    Args:
        make_window: The game-window factory fixture.
        count: The desired human count in the four-seat GUI game.
    """
    window = make_window(_game([6]))
    selector = window.findChild(QComboBox, "playerCount")
    assert selector is not None
    selected_index = selector.findData(count)
    assert selected_index >= 0
    selector.setCurrentIndex(selected_index)
    QTest.mouseClick(
        _button(window, "newGameButton"), Qt.MouseButton.LeftButton
    )
    assert selector.currentData() == count
    assert tuple(
        player.role for player in window.controller.state.players
    ) == ((PlayerRole.HUMAN,) * count + (PlayerRole.BOT,) * (4 - count))
    _roll(window)
    assert selector.currentData() == count


def test_a_human_and_three_bots_can_finish_a_game_through_gui_events(
    make_window: _WindowFactory,
) -> None:
    """Integrate actual human clicks and bot timer signals through victory.

    Args:
        make_window: The game-window factory fixture.
    """
    colors = tuple(PlayerColor)
    engine = GameEngine(
        colors, bot_colors=colors[1:], dice=Dice(random.Random(42))
    )
    window = make_window(engine)
    _bot_timer(window).setInterval(60000)
    played_colors = set()
    for _ in range(6000):
        played_colors.add(engine.active_player.color)
        if window.controller.is_bot_turn:
            assert not _button(window).isEnabled()
            assert window.board_widget.movable_pawn_ids == ()
            _advance_bot(window)
        elif engine.can_roll:
            _roll(window)
        else:
            pawn_id = max(
                engine.legal_moves(),
                key=lambda item: engine.active_player.pawns[item].progress,
            )
            _click_pawn(window, engine.active_player.color, pawn_id)
        assert window.board_widget.state is engine.state
        if engine.winner is not None:
            break
    else:
        pytest.fail("The mixed GUI game did not finish in 6,000 actions.")
    assert played_colors == set(PlayerColor)
    assert engine.winner.has_won
    assert not _bot_timer(window).isActive()
    assert not _button(window).isEnabled()
    dialog = window.findChild(QMessageBox, "victoryDialog")
    assert dialog is not None
    assert dialog.isVisible()
