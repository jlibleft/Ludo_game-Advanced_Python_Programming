"""Check real QPainter output, state updates, and resizable board integration."""

import random

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from Ludo.core.dice import Dice
from Ludo.core.game import GameEngine
from Ludo.core.player import PlayerColor
from Ludo.gui.board_geometry import Point
from Ludo.gui.board_widget import BoardWidget
from Ludo.gui.styles import PLAYER_COLORS, PLAYER_TINTS


def _pixel_color(image: QImage, point: Point) -> QColor:
    """Sample a logical widget coordinate from a possibly high-DPI image.

    Args:
        image: The widget's captured image, preserving its pixel ratio.
        point: The logical (horizontal, vertical) widget coordinate.

    Returns:
        The color of the corresponding physical image pixel.
    """
    ratio = image.devicePixelRatio()
    return image.pixelColor(round(point[0] * ratio), round(point[1] * ratio))


def test_route_cells_and_bases_are_painted(
    application: QApplication,
) -> None:
    """Verify actual pixels across all shared cells, home lanes, and bases.

    Args:
        application: The shared offscreen QApplication fixture.
    """
    board = BoardWidget()
    try:
        board.resize(800, 800)
        board.show()
        application.processEvents()
        image = board.grab().toImage()
        assert not image.isNull()
        geometry = board.board_geometry
        assert len(board.pawn_placements) == 16
        for square, (row, column) in enumerate(geometry.SHARED_TRACK):
            color = geometry.START_COLORS.get(square)
            expected = PLAYER_COLORS[color] if color else "#ffffff"
            point = geometry.point(column + 0.2, row + 0.2)
            assert _pixel_color(image, point) == QColor(expected)
        for color, cells in geometry.HOME_STRETCHES.items():
            for row, column in cells:
                point = geometry.point(column + 0.2, row + 0.2)
                assert _pixel_color(image, point) == QColor(
                    PLAYER_TINTS[color]
                )
            row, column = geometry.BASE_ORIGINS[color]
            point = geometry.point(column + 0.65, row + 0.65)
            assert _pixel_color(image, point) == QColor(PLAYER_COLORS[color])
    finally:
        board.close()


def test_engine_moves_update_the_painted_pawn_without_changing_old_snapshots(
    application: QApplication,
) -> None:
    """Verify that a real engine move changes token placement and pixels.

    Args:
        application: The shared offscreen QApplication fixture.
    """
    engine = GameEngine(dice=Dice(random_source=random.Random(42)))
    board = BoardWidget(state=engine.state)
    try:
        board.resize(800, 800)
        board.show()
        application.processEvents()
        original = board.state
        original_pawn = next(
            pawn
            for pawn in board.pawn_placements
            if pawn.color == PlayerColor.RED and pawn.pawn_id == 0
        )
        sample = (
            round(original_pawn.center_x + original_pawn.radius * 0.65),
            round(original_pawn.center_y + original_pawn.radius * 0.2),
        )
        before = _pixel_color(board.grab().toImage(), sample)
        assert before.red() > before.green() + 30
        assert engine.roll_dice() == 6
        engine.move_pawn(0)
        board.set_state(engine.state)
        application.processEvents()
        moved_pawn = next(
            pawn
            for pawn in board.pawn_placements
            if pawn.color == PlayerColor.RED and pawn.pawn_id == 0
        )
        assert (moved_pawn.center_x, moved_pawn.center_y) == (
            board.board_geometry.cell_center(
                board.board_geometry.SHARED_TRACK[0]
            )
        )
        assert _pixel_color(board.grab().toImage(), sample) == QColor(
            "#ffffff"
        )
        assert original.players[0].pawns[0].in_base
        assert board.state is engine.state
    finally:
        board.close()
