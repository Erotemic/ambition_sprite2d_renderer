"""Oiler changes between his two forms. Each form's sheet has its own ``transform`` row, which ends in that form.

To full power: he draws in his arms, white light covers him, the big body comes out of the light with its arms up.
Back again: the big body draws in, light covers it, it shrinks, and the thin man straightens his coat.
"""
from .._cast.rig import Pose
from .._cast.target import breathe

#: How tall the thin man is on the sheet of the big one: 185 cm and 227 cm in the game, and the two drawings are about as tall.
THIN_TO_BUFF = 185 / 227
LIGHT = (232, 251, 255)
GATHER = Pose(head=8, arms=((62, -62), (118, -118)), hands=("fist", "fist"), stance=((-70, 0, 0), (70, 0, 0)))
ROAR = Pose(head=-6, arms=((-160, -100), (-20, -80)), hands=("fist", "fist"), stance=((-120, 0, 0), (120, 0, 0)))
COLLAR = Pose(arms=((70, -70), (110, -110)), hands=("fist", "fist"))


def ramp(t, a, b):
    k = max(0.0, min(1.0, (t - a) / (b - a))); return k * k * (3 - 2 * k)


def to_buff(thin, buff):
    """The row on the sheet of ``buff``. ``thin`` and ``buff`` give the two actors."""
    def frames(actor, t):
        other = thin(); small = THIN_TO_BUFF
        if t < .08: return [(*other.posed("idle", 0.0), small, None)]
        if t < .42:
            light = ramp(t, .22, .40); body = other.figure(other.look("determined"), "front", GATHER); return [(*body, small * (1 + .18 * light), LIGHT + (light,) if light else None)]
        if t < .84:
            grow = ramp(t, .40, .56); light = 1 - ramp(t, .48, .66); return [(*actor.figure(actor.look("angry"), "front", ROAR), .84 + .16 * grow, LIGHT + (light,) if light else None)]
        return [(*actor.posed("idle", 0.0), 1.0, None)]
    return frames


def to_thin(thin, buff):
    """The row on the sheet of ``thin``."""
    def frames(actor, t):
        other = buff(); big = 1 / THIN_TO_BUFF
        if t < .08: return [(*other.posed("idle", 0.0), big, None)]
        if t < .52:
            light = ramp(t, .20, .36); shrink = ramp(t, .30, .52); body = other.figure(other.look("calm"), "front", GATHER); return [(*body, big * (1 - .2 * shrink), LIGHT + (light,) if light else None)]
        if t < .92:
            light = 1 - ramp(t, .54, .74); return [(*actor.figure(actor.look("calm"), "front", COLLAR), 1.0, LIGHT + (light,) if light else None)]
        return [(*actor.posed("idle", 0.0), 1.0, None)]
    return frames


__all__ = ["breathe", "to_buff", "to_thin"]
