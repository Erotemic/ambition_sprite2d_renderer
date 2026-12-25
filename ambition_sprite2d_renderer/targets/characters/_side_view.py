"""The side view of a drawn machine: a paper cut-out, not a model.

A part is drawn one time, facing right. ``SideScene.turn`` gives the width and
the side that it shows, so a turn is the cut-out going narrow and then showing
the other way.
"""
from __future__ import annotations

import math

from ...authoring.part_ink import fill, shape, smooth, stroke
from ...authoring.part_scene import PartScene

INK = '#283039'
DARK = '#414e56'


class SideScene(PartScene):
    """A scene whose parts are drawn facing right. ``turn`` is the width and the
    side that the part shows: 1 is the right profile and -1 the left one."""

    turn = 1.

    def _pt(self, p):
        return super()._pt((p[0] * self.turn, p[1]))

    def oval(self, p, rx, ry, *args, **kwargs):
        super().oval(p, rx * abs(self.turn), ry, *args, **kwargs)

    def disk(self, p, r, *args, **kwargs):
        self.oval(p, r, r, *args, **kwargs)


def ink(c, outline, *args, **kwargs):
    """A curved plate."""
    shape(c, smooth(outline), *args, **kwargs)


def lens(c, p, radius, r, *, blink, lit=True, lid=None, lash=INK):
    """One big round eye: a dark rim, a lamp and a highlight."""
    x, y = p
    c.disk(p, radius, '#17242c', INK, 1.4)
    if blink:
        # A lid comes down: a closed eye is content, not a visor.
        c.disk(p, radius*.86, lid or r.shell, None)
        c.spline_line([(x - radius*.58, y - radius*.02), (x, y + radius*.38), (x + radius*.58, y - radius*.02)], lash, 1.9, steps=6)
        return
    c.disk((x + radius*.08, y), radius*.70, r.lamp if lit else DARK, None)
    if lit:
        c.disk((x + radius*.26, y + radius*.04), radius*.34, '#17242c', None)
        c.disk((x - radius*.22, y - radius*.30), radius*.24, '#ffffff', None)


def paper_turn(yaw, full):
    """The side that a cut-out shows at ``yaw`` and its width there, where
    ``full`` is the yaw of a complete profile."""
    return (1. if yaw >= 0 else -1.), min(1., abs(math.sin(math.radians(90*yaw/full))))


def limb(c, name, a, b, length, key, art):
    dx, dy = b[0]-a[0], b[1]-a[1]
    with c.part(name, at=a, key=key, degrees=math.degrees(math.atan2(-dx, dy)),
                scale_y=max(.015, math.hypot(dx, dy)/length)):
        if not c.cached:
            art(c)
