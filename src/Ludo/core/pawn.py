"""Immutable player-relative pawn positions."""

from dataclasses import dataclass

from Ludo.core.board import Board
from Ludo.core.exceptions import InvalidSetupError

__all__ = ("Pawn",)


@dataclass(frozen=True, slots=True)
class Pawn:
    """One of a player's pawns, with logical progress defined by Board."""

    id: int
    progress: int = Board.BASE

    def __post_init__(self) -> None:
        """Validate the initialized pawn ID and logical progress."""
        if (
            type(self.id) is not int
            or not 0 <= self.id < Board.PAWNS_PER_PLAYER
        ):
            raise InvalidSetupError(
                f"Pawn IDs must be integers from 0 to {Board.PAWNS_PER_PLAYER - 1}."
            )
        Board.validate_progress(self.progress)

    @property
    def in_base(self) -> bool:
        """Check whether the pawn is in its home base.

        Returns:
            True when progress is -1; otherwise False.
        """
        return self.progress == Board.BASE

    @property
    def finished(self) -> bool:
        """Check whether the pawn has reached the finish.

        Returns:
            True when progress is Board.FINISH; otherwise False.
        """
        return self.progress == Board.FINISH
