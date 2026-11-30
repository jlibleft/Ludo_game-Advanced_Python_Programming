from collections.abc import Sequence

from Ludo.core.board import Board
from Ludo.core.player import Player


class Bot:
    """Determine bot decisions."""

    @staticmethod
    def choose_pawn(player: Player, roll: int, legal_pawn_ids: Sequence[int]) -> int:
        if not legal_pawn_ids:
            raise ValueError("No legal moves available for bot.")
        best_id, best_score = legal_pawn_ids[0], float("-inf")
        for pawn_id in legal_pawn_ids:
            pawn = player.pawns[pawn_id]
            dest = Board.destination(pawn.progress, roll)
            score = float(pawn.progress)
            if pawn.progress < 0:
                score += 40.0
            if dest is not None:
                score += dest * 0.5
            if score > best_score:
                best_id, best_score = pawn_id, score
        return best_id