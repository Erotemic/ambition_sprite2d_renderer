"""A roll as a ball: he goes down, folds his knees to his chest, turns over his back and comes up. The cast rolls in this way.

Angles are in the frame of the trunk, as if it did not turn: 90 is along the legs, 0 is in front of the chest, -90 is to the head.
``Ball.lean`` says how far the trunk has turned.
"""
from __future__ import annotations

from dataclasses import dataclass, fields

from .figure import turned


@dataclass(frozen=True)
class Ball:
    lean: float                # the trunk, from upright: it turns to 360 in a forward roll
    thigh: float = -30         # the knees are at the chest
    shin: float = 112          # the heels are at the seat
    toes: float = 26           # how far the toes point, from a foot that is square to the shin
    chin: float = 26           # the head goes down to the chest
    upper: float = 58          # the arms hold the shins
    lower: float = 14
    fold: float = 1            # 0: he stands, 1: he is a ball. The cloth goes round him with it


STANDING = Ball(0, 92, 95, -5, 0, 100, 72, 0)
DOWN = Ball(34, -14, 98, -42, 6, 24, 14, .2)         # deep on both feet, with his hands to the floor in front
UP = Ball(352, 12, 132, -34, 4, 40, 0, .35)          # on his feet again, still folded
RISING = Ball(372, 34, 104, -26, 0, 66, 30, .1)
FORWARD = ((0, STANDING), (.16, DOWN), (.30, Ball(104)), (.44, Ball(190)), (.60, Ball(278)), (.74, UP), (.87, RISING), (1, Ball(360, 92, 95, -5, 0, 100, 72, 0)))
APART = (0, 7)                                        # the far leg is a little lower than the near one, so that both show


def at(t):
    """The ball at ``t`` of a forward roll. A backward roll is the same one from its end to its start."""
    t = max(0.0, min(1.0, t))
    for (a, p), (b, q) in zip(FORWARD, FORWARD[1:]):
        if t <= b: k = (t - a) / (b - a); return Ball(**{f.name: getattr(p, f.name) + (getattr(q, f.name) - getattr(p, f.name)) * k for f in fields(Ball)})
    return FORWARD[-1][1]


def pose(ball):
    """The fields of a ``Pose`` for ``ball``. The caller puts him on the floor."""
    lean = turned(ball.lean); leg = lambda o: (ball.thigh + o + lean, ball.shin + o * .5 + lean, turned(ball.shin + o * .5 + lean - 90 + ball.toes)); arm = lambda o: (ball.upper + o + lean, ball.lower + o + lean)
    return dict(lean=lean, head=lean * .65 + ball.chin, legs=tuple(leg(o * ball.fold) for o in APART), arms=(arm(0), arm(-8)), hands=("loose", "loose"), grounded=False, stance=None, lift=0)


def somersault(lean, start=25, whole=75):
    """The ball of a turn in the air, where another clip has the trunk at ``lean``, and how much of a ball he is there, 0 to 1."""
    k = max(0.0, min(1.0, (abs(turned(lean)) - start) / (whole - start))); return Ball(lean), k * k * (3 - 2 * k)
