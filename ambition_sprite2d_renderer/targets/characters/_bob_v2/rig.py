"""Bob's joints: the shared solver on his own landmarks."""
from .._alice_v3.body import far_along
from .._cast import rig
from .._cast.rig import Pose
from .drawing import VIEWS

HIPS = 238                     # the height of his hips as he stands


class Placed(rig.Placed):
    VIEWS = VIEWS
    HIPS = HIPS


GRIP, APART = Placed.GRIP, Placed.APART
__all__ = ["APART", "GRIP", "HIPS", "Placed", "Pose", "far_along"]
