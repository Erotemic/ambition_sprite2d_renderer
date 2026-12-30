"""Animated models for the walk-in reconstruction of 8e0efb6e09.

The figures are exhibits. Keep their loops independent of actor state.
"""

from ..targets.characters.robot_side import SideRobotGenerator
from ..targets.characters.robot25d import BotSpec
from . import cart, creator


def scout(_row, i, n):
    """Use the classic scout and leave space for the antenna."""
    frame = SideRobotGenerator().render_animation_frame(BotSpec(), "idle", i, n)
    return frame.crop((16, 0, 112, 112))


EXHIBITS = {
    "museum_wake_cart": (
        "Diagnostic Cart", 8, 95, tuple(v * cart.SUPER for v in cart.FRAME_SIZE),
        lambda _, i, n: cart.render_frame("roll", i, n),
    ),
    "museum_wake_creator": (
        "The Creator at Work", 6, 145, tuple(v * creator.SUPER for v in creator.FRAME_SIZE),
        lambda _, i, n: creator.render_frame("idle", i, n),
    ),
    "museum_wake_scout": ("First Scout", 8, 120, (96, 112), scout),
}
