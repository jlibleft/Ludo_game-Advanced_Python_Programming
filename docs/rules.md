# Ludo rules

## Coordinates and rules

Every pawn has a zero-based ID (0–3) within its owner and a `progress` value:

| Progress | Meaning |
| --- | --- |
| -1 | In the player's base |
| 0–55 | Moving on the shared track |
| 56–60 | In the player's private home stretch |
| 61 | Finished, with no further moves |

The engine creates games with two to four distinct colors and four pawns per
player, initially in base. The desktop controls use all four colors and fill
seats without a human player with bots.
The first listed color starts. A 6 releases a base pawn to progress 0; otherwise
an unfinished pawn advances by the rolled number. Progress 55 leads into the
private home stretch. Reaching 61 requires an exact roll. An overshoot is illegal.

A pawn on the shared track occupies `(starting_offset + progress) % 56`.
The offsets are Red 0, Blue 14, Green 28, and Yellow 42. These four squares
are always safe, even if a color is absent from the game.

Landing on an unsafe square sends **all opposing pawns on that square** back
to base. Passing over pawns does not capture them. Safe squares allow opposing
pawns to coexist, friendly pawns may stack anywhere, and stacks never block
movement. Captures and finishing individual pawns do not give bonus rolls.

Rolling a 6 gives another roll after the chosen move, with no penalty for
repeated sixes. An unplayable non-six automatically passes the turn; an
unplayable six leaves the same player ready to roll again. A pending playable
roll must be used before rolling again. The first player to finish all four
pawns wins, immediately ending the game even if the winning roll was a 6.

[Back to the README](../README.md)
