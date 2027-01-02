"""The chair rows of the redrawn cast: sit down, sit, talk and stand up.

The feet stay on the floor while the hips go back and down to the seat. The lengths are parts of the leg, so that the same rows
fit each body of the cast.
"""
import math

from .rig import Pose

#: row: (frames, milliseconds of a frame, if it repeats)
ROWS = {"chair_sit_down": (8, 75, False), "chair_sit_idle": (12, 150, True), "chair_talk": (8, 110, True), "chair_stand_up": (8, 75, False)}
#: How far the hips go back and down, and where the near and the far ankle are in front of the standing middle.
BACK, DOWN, FEET = .33, .41, ((-.06, .22), (.06, .15))
LEANS = ((0, 0), (.18, 5), (.46, 15), (.75, 13), (1, 3))


def _between(keys, x):
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return keys[-1][1]


def _sat(down, leg, *, lean=0.0, head=0.0, shrug=0.0, lift=0.0):
    """The body when it is ``down`` of the way to the seat. ``lift`` opens the near hand to speak."""
    mix = lambda a, b: a + (b - a) * down
    return Pose(seated=down, root=(-BACK * leg * down, DOWN * leg * down), lean=_between(LEANS, down) + lean, head=_between(LEANS, down) * -.3 + head, shrug=shrug,
                stance=tuple((leg * (a + b * down), 0, 0) for a, b in FEET),
                arms=((mix(104, 80), mix(88, 24 - lift)), (mix(80, 74), mix(74, 30))))


def pose(row, t, leg):
    """``leg``: how long the leg is, from the hip to the ankle."""
    if row in ("chair_sit_down", "chair_stand_up"):
        u = t if row == "chair_sit_down" else 1 - t
        return _sat(u * u * (3 - 2 * u), leg)
    breath = math.sin(math.tau * t)
    talk = math.sin(math.tau * t) ** 2 if row == "chair_talk" else 0
    return _sat(1, leg, lean=.6 * breath, head=1.2 * breath - 2 * talk, shrug=1.5 * breath, lift=38 * talk)


def contact(v):
    """Where the seat is: under the hips of a body that sits."""
    return v.middle[0] + v.root[0], v.middle[1] + v.root[1] + 46


def leg_of(legs):
    J = legs[0]
    return math.dist(J["hip"], J["knee"]) + math.dist(J["knee"], J["ankle"])
