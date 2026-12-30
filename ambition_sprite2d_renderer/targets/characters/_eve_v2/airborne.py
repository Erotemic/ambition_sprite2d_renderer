"""What Eve does off the floor: each attack in the air has its own body shape.

``KEYS`` maps a row to its (time, shape) keys. The times are parts of the row; the strike frames of the old rig are between ``hits``.
Angles are on the screen: 0 is forward, 90 is down, -90 is up, 180 is behind her. An arm is (upper, lower), a leg is (thigh, shin,
foot) and a foot at 0 is flat. Near is first.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .._cast.figure import turned


@dataclass(frozen=True)
class Shape:
    legs: tuple
    arms: tuple
    view: str = "quarter"
    lean: float = 0
    head: float = 0
    root: tuple = (0, 0)
    stream: float = 0          # how far the cloak streams back, in degrees. 90 is level
    flare: float = 0           # how far both edges of the cloak go out, in degrees
    feet: tuple = None         # on the floor: for each foot, how far its ankle is from the middle of her hips. ``legs`` is not used then
    dip: float = 0             # how much lower her hips are, with ``feet``
    wrap: float = 0            # how far the cloak is closed round her


toes = lambda thigh, shin, down=0: (thigh, shin, shin - 90 + down)       # a foot with its toes ``down`` degrees from square

HANG = Shape(((66, 122, 26), (42, 108, 14)), ((114, 50), (50, -22)), lean=5, stream=12, flare=8)
GATHER = Shape(((18, 128, 30), (4, 118, 22)), ((96, -20), (74, -40)), lean=16, head=4, root=(0, 10), flare=-6)      # small, before she opens
# neutral: a star, seen from the front
STAR = Shape((toes(128, 118, 20), toes(52, 62, -20)), ((184, 176), (-4, 4)), "front", root=(0, 24), flare=44)
# forward: she flies behind her palm, long and nearly level
REACH_BACK = Shape(((60, 140, 40), (20, 116, 20)), ((160, 60), (24, -30)), "side", lean=-8, stream=10)
FLIGHT = Shape((toes(152, 160, 50), toes(48, 146, 40)), ((3, 1), (166, 178)), "side", lean=44, head=-30, root=(-40, 40), stream=66)
# back: she lies back on the strike, with her knees in front of her
COIL = Shape(((52, 122, 20), (36, 118, 16)), ((70, -20), (40, -60)), "side", lean=22, head=6)
LIE_BACK = Shape((toes(-12, 62, 0), toes(16, 88, 10)), ((16, -8), (176, 180)), "side", lean=-44, head=18, root=(56, 30), stream=-6)
# up: one long line from her palms to her toes
SPRING = Shape(((14, 130, 34), (30, 134, 38)), ((150, 112), (70, 70)), lean=10, head=-8, root=(0, 20))
ARROW = Shape((toes(94, 98, 58), toes(70, 122, 48)), ((-99, -93), (-80, -86)), lean=-4, head=-20, root=(0, -44), stream=-4, flare=-4)
# down: all on one straight leg, and the cloak and her arms go up
KNEES_UP = Shape(((-20, 92, 8), (-4, 112, 24)), ((80, 52), (-10, -60)), lean=4, root=(0, -20), stream=20, flare=20)
STOMP = Shape(((88, 90, 0), (-22, 104, 24)), ((198, 226), (-24, -52)), lean=-4, head=14, root=(0, 0), stream=54, flare=58)

KEYS = dict(
    air_neutral=((0, HANG), (.09, GATHER), (.155, STAR), (.40, replace(STAR, flare=30, root=(0, 14))), (.56, replace(HANG, legs=(toes(92, 118, 40), toes(74, 104, 34)), arms=((132, 96), (40, 62)), flare=24, stream=22)), (1, HANG)),
    air_forward=((0, HANG), (.13, REACH_BACK), (.21, FLIGHT), (.38, replace(FLIGHT, root=(-30, 46), stream=54)), (.60, replace(HANG, view="side", legs=(toes(122, 158, 44), toes(40, 132, 34)), arms=((118, 74), (36, 4)), lean=24, stream=44)), (1, HANG)),
    air_back=((0, HANG), (.11, COIL), (.185, LIE_BACK), (.36, replace(LIE_BACK, lean=-38, stream=4)), (.58, replace(HANG, view="side", legs=(toes(20, 104, 20), toes(44, 120, 26)), arms=((52, -4), (150, 132)), lean=-18, head=8)), (1, HANG)),
    air_up=((0, HANG), (.10, SPRING), (.165, ARROW), (.35, replace(ARROW, root=(0, -30), stream=6)), (.47, replace(HANG, arms=((186, 160), (-30, -60)), root=(0, -14), flare=12, stream=14)), (.62, replace(HANG, legs=(toes(98, 108, 50), toes(78, 112, 44)), arms=((158, 142), (16, 34)), flare=26, stream=30)), (1, HANG)),
    air_down=((0, HANG), (.14, KNEES_UP), (.245, STOMP), (.41, replace(STOMP, stream=40, flare=40)), (.62, replace(HANG, legs=(toes(30, 128, 24), toes(12, 116, 20)), arms=((140, 118), (28, 50)), lean=12, flare=34, stream=36)), (1, HANG)))

#: She falls on her back foot, with her arms out and the cloak over her. The two ends of the loop, and back.
FALL = Shape((toes(104, 150, 44), toes(26, 98, 20)), ((206, 236), (-14, -50)), "quarter", lean=10, head=6, root=(0, -20), stream=66, flare=26)
SWAY = replace(FALL, legs=(toes(98, 140, 40), toes(34, 110, 24)), arms=((198, 224), (-6, -36)), lean=7, stream=60)
KEYS["fall"] = ((0, FALL), (.5, SWAY), (1, FALL))


#: Slip Past, on the floor and in the air: she sweeps the cloak shut in front of her face and is gone, and comes out of it behind
#: one long straight palm. She is out of sight from the start to 0.32 s of the move's 0.8 s, and the palm lands at 0.36 s.
READY = Shape(HANG.legs, ((104, 14), (58, -34)), "quarter", lean=4, feet=(-46, 40), dip=8)
VEIL = replace(READY, arms=((52, -58), (30, -112)), lean=15, head=10, feet=(-60, 34), dip=46, wrap=1, flare=-4)
PALM = Shape(HANG.legs, ((2, -3), (158, 186)), "side", lean=17, head=-10, feet=(-132, 112), dip=44, stream=52)
KEYS["special_side"] = ((0, READY), (.09, VEIL), (.38, replace(VEIL, dip=54, lean=19)), (.445, PALM), (.58, replace(PALM, lean=14, stream=34, dip=40)), (.78, replace(READY, arms=((70, 0), (90, 10)), feet=(-70, 60), dip=20, stream=12)), (1, READY))


def _mix(a, b, k, angle=False):
    if a is None or b is None: return a if k < .5 else b
    if isinstance(a, str): return a if k < .5 else b
    if isinstance(a, tuple): return tuple(_mix(x, y, k, angle) for x, y in zip(a, b))
    return a + (turned(b - a) if angle else b - a) * k


def at(row, t):
    """The shape at ``t``. She opens fast and closes slowly."""
    keys = KEYS[row]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b + 1e-9:
            k = max(0.0, (t - a) / (b - a)); k = k * k * (3 - 2 * k)
            return Shape(**{n: _mix(getattr(p, n), getattr(q, n), k, n in ("arms", "legs")) for n in vars(p)})
    return keys[-1][1]
