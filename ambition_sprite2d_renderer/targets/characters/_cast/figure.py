"""Puts the drawn parts of a character on its joints, back to front.

One order holds for all poses: the far arm is behind all of the body and the near arm is in front of all of it. From the front
and from behind, both arms are beside the body, and the character says where they go.
"""
from __future__ import annotations

import math

from .._alice_v3.parts import Part, _step
from .drawing import INK, Pen, smooth, turn
from .rig import way

NAMES = ("near", "far")
FOOT_STEP = 3                                       # degrees: a foot turns inside its picture in small steps
#: How far the picture of a part can go from its pivot: x, y, width, height.
REACH = dict(limb=(-170, -170, 560, 340), hang=(-170, -170, 340, 560), foot=(-260, -60, 520, 460), trunk=(-420, -480, 840, 960), wide=(-540, -480, 1080, 1080), head=(-190, -260, 340, 340), hair=(-260, -360, 520, 620))


def turned(d):
    return (d + 180) % 360 - 180


def drawn(look, draw, pivot=(0, 0), size=1.0):
    """The SVG that ``draw(pen)`` makes, with ``pivot`` at the origin. A look can have its own ``pen``. Equal drawings are equal text."""
    before, Pen.count = Pen.count, 0
    p = look.pen() if hasattr(look, "pen") else Pen(look.line, look.fine)
    try:
        draw(p)
    finally:
        Pen.count = before
    body = "".join(p.out)
    if body and size != 1: return f'<g transform="scale({size:g}) translate({-pivot[0]:g} {-pivot[1]:g})">{body}</g>'
    return body if not body or pivot == (0, 0) else f'<g transform="translate({-pivot[0]:g} {-pivot[1]:g})">{body}</g>'


class Figure:
    """``parts`` fills up as the character adds them. ``v`` is the solved pose."""

    def __init__(self, look, v, neck):
        self.look, self.v, self.q, self.parts, self.neck = look, v, v.pose, [], neck
        self.size = getattr(look, "head_size", 1.0); v.on_head = self.head_point     # how much larger than its drawing the head is

    def head_point(self, p):
        """Where a point of the drawn head is on the character."""
        (nx, ny), k = self.neck, self.size; return self.v.move((nx + (p[0] - nx) * k, ny + (p[1] - ny) * k))

    def add(self, track, draw, point, angle=0.0, reach="limb", pivot=(0, 0), size=1.0):
        svg = drawn(self.look, draw, pivot, size); room = REACH[reach] if isinstance(reach, str) else reach
        if svg: self.parts.append(Part(track, svg, point, angle, room if size <= 1 else tuple(round(n * size) for n in room)))

    def trunk(self, track, draw, pivot=None, swing=0.0, reach="trunk"):
        """A part that leans with the body, drawn in the space of the whole character. A coat skirt swings about its ``pivot``."""
        at = pivot or self.v.middle
        self.add(track, draw, self.v.move(at), self.q.lean + swing, reach, at)

    def head(self, track, draw, reach="head"):
        self.add(track, draw, self.v.move(self.neck), self.q.lean * .35 + self.q.head, reach, self.neck, self.size)

    def on_head(self, track, draw, pivot, swing=0.0):
        """What hangs from the head, for example a ponytail: it goes with the head and swings about ``pivot``."""
        g = self.q.lean * .35 + self.q.head; k = self.size; at = tuple(n + (m - n) * k for n, m in zip(self.neck, pivot)); x, y = turn(at, self.neck, math.radians(g)); a, b = self.v.move(self.neck)
        self.add(track, draw, (x + a - self.neck[0], y + b - self.neck[1]), g + swing, "hair", pivot, k)

    def ink(self, track, outline, point, angle):
        """The line round a limb. All the ink of a limb goes behind all its colour, so a joint has no line across it."""
        width = self.look.line * 2
        self.add(track, lambda p: p.out.append(f'<path d="{smooth(outline)}" fill="{INK}" stroke="{INK}" stroke-width="{width}"/>'), point, angle)

    def leg(self, i):
        """The joints of leg ``i``, its two lengths and its two angles."""
        J, R = self.v.legs[i], self.v.rest_legs[i]
        return J, (math.dist(R["hip"], R["knee"]), math.dist(R["knee"], R["ankle"])), (way(J["hip"], J["knee"]), way(J["knee"], J["ankle"]))

    def arm(self, i):
        """The joints of arm ``i``, its two lengths and its two angles from straight down."""
        J, R = self.v.arms[i], self.v.rest_arms[i]
        return J, (math.dist(R["shoulder"], R["elbow"]), math.dist(R["elbow"], R["wrist"])), (way(J["shoulder"], J["elbow"]) - 90, way(J["elbow"], J["wrist"]) - 90)

    def shoe(self, i, draw):
        """The shoe of leg ``i``: it turns about the ankle. ``draw(p, v, i, pitch)`` draws it where the character stands."""
        A = self.v.rest_legs[i]["ankle"]; pitch = self.v.legs[i]["pitch"]
        self.add(f"{NAMES[i]}_shoe", lambda p: draw(p, self.v, i, 0), self.v.legs[i]["ankle"], _step(turned(pitch), FOOT_STEP), "foot", A)
