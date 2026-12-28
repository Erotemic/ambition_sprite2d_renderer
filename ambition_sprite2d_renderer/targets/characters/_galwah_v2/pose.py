"""The pose of Galwah: the joints that the cast share, with his coat, his chalk and his watch."""
from __future__ import annotations

from dataclasses import dataclass

from .._alice_v3 import hands
from .._cast import rig

#: The hands that only he makes. ``one`` to ``five`` are how he counts.
_M = hands.M.HandPose
for _name, _hand in dict(point=_M((.02, 1, 1, 1), .95, spread=-.4, thumb_cross=1), two=_M((.02, .02, 1, 1), .95, spread=-.6, thumb_cross=1), count_two=_M((.02, .02, 1, 1), .95, spread=.9, thumb_cross=1),
                         count_three=_M((.02, .02, .02, 1), .95, spread=.7, thumb_cross=1), count_four=_M((.02, .02, .02, .02), .95, spread=.7, thumb_cross=1), count_five=_M((.0, .0, .0, .0), .0, spread=1.0)).items():
    hands.HANDS.setdefault(_name, _hand)


@dataclass(frozen=True)
class Pose(rig.Pose):
    """``tool`` is "pistol" while the pistol is in his near hand. If it is not, the pistol is in the holster.
    An entry of ``stance`` can be None: that leg has the angles of ``legs`` and the other foot stands."""
    sweep: float = 0           # how far a hand holds the near side of the coat back, in degrees
    flare: float = 0           # how far the skirt goes out on both sides, in degrees. Less than 0: it goes round his thighs
    ripple: float = None       # where the wave is that runs down a coat that streams, 0 to 1. None: no wave
    chalk: float = 0           # how much of the proof is written, 0 to 1
    crossed: float = 0         # how much of its third line is crossed out, 0 to 1
    lying: bool = False        # he is on the floor: the coat lies with him and does not hang
    watch: bool = False        # his watch is in his near hand
