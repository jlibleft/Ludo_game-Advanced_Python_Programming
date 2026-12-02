"""Heuristic move selection for automated Ludo players."""

from collections.abc import Sequence

from Ludo.core.board import Board
from Ludo.core.player import Player

__all__ = ("Bot",)


class Bot:
    """Determine bot decisions."""

    SPAWN_BONUS = 40.0
    DESTINATION_WEIGHT = 0.5

    @staticmethod
    def choose_pawn(
        player: Player, roll: int, legal_pawn_ids: Sequence[int]
    ) -> int:
        """Select the highest-scoring legal pawn for a bot turn.

        Args:
            player: Player whose pawns are being evaluated.
            roll: Dice roll value applied to determine each pawn's destination.
            legal_pawn_ids: Non-empty sequence of valid pawn IDs that can move.

        Returns:
            ID of the highest-scoring pawn; ties use the first supplied ID.
        """
        if not legal_pawn_ids:
            raise ValueError("No legal moves available for bot.")
        best_id, best_score = legal_pawn_ids[0], float("-inf")
        for pawn_id in legal_pawn_ids:
            pawn = player.pawns[pawn_id]
            destination = Board.destination(pawn.progress, roll)
            score = float(pawn.progress)
            if pawn.progress < 0:
                score += Bot.SPAWN_BONUS
            if destination is not None:
                score += destination * Bot.DESTINATION_WEIGHT
            if score > best_score:
                best_id, best_score = pawn_id, score
        return best_id
