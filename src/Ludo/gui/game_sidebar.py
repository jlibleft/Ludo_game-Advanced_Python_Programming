"""Presentation and intent signals for local-human game controls."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from Ludo.core.board import Board
from Ludo.core.player import PlayerColor, PlayerRole
from Ludo.core.state import GameState
from Ludo.gui.styles import PLAYER_TEXT_COLORS

__all__ = ("GameSidebar",)

_SIDEBAR_PADDING = 16
_CONTROL_SPACING = 6
_STATUS_MINIMUM_HEIGHT = 52
_MIN_HUMAN_PLAYERS = 1


class GameSidebar(QFrame):
    """Display turn information and emit human intentions without game rules."""

    roll_requested = Signal()
    pawn_requested = Signal(int)
    new_game_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build turn, roster, dice, feedback, and new-game controls.

        Args:
            parent: The owning Qt widget.
        """
        super().__init__(parent)
        self.setObjectName("gameSidebar")
        layout = QVBoxLayout(self)
        padding = _SIDEBAR_PADDING
        layout.setContentsMargins(padding, padding, padding, padding)
        layout.setSpacing(_CONTROL_SPACING)
        heading = QLabel("CURRENT PLAYER", self)
        heading.setProperty("role", "sectionHeading")
        layout.addWidget(heading)
        self._active_player = QLabel(self)
        self._active_player.setObjectName("activePlayer")
        layout.addWidget(self._active_player)

        self._player_rows: dict[PlayerColor, QWidget] = {}
        self._player_names: dict[PlayerColor, QLabel] = {}
        self._finish_counts: dict[PlayerColor, QLabel] = {}
        for color in PlayerColor:
            row = QWidget(self)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            name = QLabel(f"●  {color.value.title()}", row)
            name.setProperty("role", "legend")
            name.setProperty("playerColor", color.value)
            row_layout.addWidget(name)
            row_layout.addStretch()
            finish_label = QLabel(f"0/{Board.PAWNS_PER_PLAYER} finished", row)
            finish_label.setObjectName(f"{color.value}FinishCount")
            finish_label.setProperty("role", "muted")
            row_layout.addWidget(finish_label)
            self._player_rows[color] = row
            self._player_names[color] = name
            self._finish_counts[color] = finish_label
            layout.addWidget(row)

        self._dice_result = QLabel("—", self)
        self._dice_result.setObjectName("diceResult")
        self._dice_result.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._dice_result)
        self._dice_owner = QLabel("Waiting for the first roll", self)
        self._dice_owner.setObjectName("diceOwner")
        self._dice_owner.setProperty("role", "muted")
        self._dice_owner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._dice_owner)
        self._roll_button = QPushButton("Roll Dice", self)
        self._roll_button.setObjectName("rollDiceButton")
        self._roll_button.setToolTip(
            "Roll once, then choose a pawn on the board or in the sidebar."
        )
        self._roll_button.clicked.connect(self.roll_requested)
        layout.addWidget(self._roll_button)

        self._pawn_choices = QWidget(self)
        choices_layout = QVBoxLayout(self._pawn_choices)
        choices_layout.setContentsMargins(0, 0, 0, 0)
        choices_layout.setSpacing(_CONTROL_SPACING)
        pawn_heading = QLabel("MOVE PAWN", self._pawn_choices)
        pawn_heading.setProperty("role", "sectionHeading")
        choices_layout.addWidget(pawn_heading)
        pawn_row = QHBoxLayout()
        choices_layout.addLayout(pawn_row)
        self._pawn_buttons = QButtonGroup(self._pawn_choices)
        self._pawn_buttons.idClicked.connect(self.pawn_requested)
        for pawn_id in range(Board.PAWNS_PER_PLAYER):
            number = pawn_id + 1
            button = QPushButton(str(number), self._pawn_choices)
            button.setObjectName(f"movePawn{number}Button")
            button.setProperty("role", "pawnChoice")
            self._pawn_buttons.addButton(button, pawn_id)
            pawn_row.addWidget(button)
        self._pawn_choices.hide()
        layout.addWidget(self._pawn_choices)

        status_heading = QLabel("GAME STATUS", self)
        status_heading.setProperty("role", "sectionHeading")
        layout.addWidget(status_heading)
        self._status = QLabel(self)
        self._status.setObjectName("gameStatus")
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        self._status.setMinimumHeight(_STATUS_MINIMUM_HEIGHT)
        layout.addWidget(self._status)
        layout.addStretch()

        players_heading = QLabel("PLAYERS FOR NEW GAME", self)
        players_heading.setProperty("role", "sectionHeading")
        layout.addWidget(players_heading)
        self._player_count = QComboBox(self)
        self._player_count.setObjectName("playerCount")
        self._player_count.setAccessibleName("Human players for new game")
        for count in range(_MIN_HUMAN_PLAYERS, GameState.MAX_PLAYERS + 1):
            noun = "player" if count == 1 else "players"
            self._player_count.addItem(f"{count} human {noun}", count)
        layout.addWidget(self._player_count)
        new_game_button = QPushButton("New Game", self)
        new_game_button.setObjectName("newGameButton")
        new_game_button.clicked.connect(self.new_game_requested)
        layout.addWidget(new_game_button)
        self._displayed_human_count: int | None = None

    @property
    def selected_player_count(self) -> int:
        """Read the number of humans chosen for the next new game.

        Returns:
            The selected number of humans, from one to four.
        """
        return int(self._player_count.currentData())

    def set_turn(
        self,
        state: GameState,
        last_roll: int | None,
        last_roller: PlayerColor | None,
        message: str,
        can_roll: bool,
        *,
        legal_moves: tuple[int, ...] = (),
    ) -> None:
        """Refresh the controls from controller-supplied presentation data.

        Args:
            state: The current immutable game snapshot.
            last_roll: The most recently rolled value, or None.
            last_roller: Who produced the last dice result, or None.
            message: Feedback and the next-action prompt.
            can_roll: The engine's authoritative permission to roll.
            legal_moves: The controller's currently selectable pawn IDs.
        """
        color = state.active_player.color
        name = color.value.title()
        self._active_player.setText(f"{name} wins!" if state.winner else name)
        self._active_player.setStyleSheet(
            f"color: {PLAYER_TEXT_COLORS[color]};"
        )
        self._active_player.setAccessibleName(
            f"{name} wins!" if state.winner else f"Active player: {name}"
        )
        self._dice_result.setText(
            str(last_roll) if last_roll is not None else "—"
        )
        self._dice_result.setAccessibleName(
            f"Dice result: {last_roll}"
            if last_roll is not None
            else "Die not rolled yet"
        )
        self._dice_owner.setText(
            f"Last roll · {last_roller.value.title()}"
            if last_roller is not None
            else "Waiting for the first roll"
        )
        self._refresh_action_buttons(state, can_roll, legal_moves)
        self._status.setText(message)
        players = {player.color: player for player in state.players}
        for player_color, row in self._player_rows.items():
            row.setVisible(player_color in players)
            if player_color in players:
                player = players[player_color]
                player_name = player_color.value.title()
                if player.role == PlayerRole.BOT:
                    player_name += " (bot)"
                self._player_names[player_color].setText(f"●  {player_name}")
                finished = sum(pawn.finished for pawn in player.pawns)
                finish_label = self._finish_counts[player_color]
                finish_label.setText(
                    f"{finished}/{Board.PAWNS_PER_PLAYER} finished"
                )
                finish_label.setAccessibleName(
                    f"{player_name}: {finish_label.text()}"
                )
        human_count = sum(
            player.role == PlayerRole.HUMAN for player in state.players
        )
        if self._displayed_human_count != human_count:
            # Keep the next game's selection while the current game advances.
            self._player_count.setCurrentIndex(
                self._player_count.findData(
                    max(_MIN_HUMAN_PLAYERS, human_count)
                )
            )
            self._displayed_human_count = human_count

    def _refresh_action_buttons(
        self, state: GameState, can_roll: bool, legal_moves: tuple[int, ...]
    ) -> None:
        """Enable available actions and keep focus on the next playable control.

        Args:
            state: The game snapshot supplying the active pawn descriptions.
            can_roll: Whether a human can roll now.
            legal_moves: The active human's selectable pawn IDs.
        """
        buttons = self._pawn_buttons.buttons()
        was_rolling = self._roll_button.hasFocus()
        was_choosing = any(button.hasFocus() for button in buttons)
        name = state.active_player.color.value.title()
        for button in buttons:
            pawn_id = self._pawn_buttons.id(button)
            pawn = state.active_player.pawns[pawn_id]
            button.setEnabled(pawn_id in legal_moves)
            button.setAccessibleName(f"Move {name} pawn {pawn_id + 1}")
            if pawn.in_base:
                position = "In base"
            elif pawn.finished:
                position = "Finished"
            elif pawn.progress >= Board.HOME_STRETCH_START:
                position = "In home stretch"
            else:
                position = (
                    f"Track step {pawn.progress + 1} of {Board.TRACK_LENGTH}"
                )
            button.setAccessibleDescription(position)
            button.setToolTip(position)

        self._pawn_choices.setVisible(bool(legal_moves))
        self._roll_button.setEnabled(can_roll)
        if was_rolling and legal_moves:
            first_choice = self._pawn_buttons.button(legal_moves[0])
            if first_choice is not None:
                first_choice.setFocus()
        elif was_choosing and can_roll:
            self._roll_button.setFocus()
