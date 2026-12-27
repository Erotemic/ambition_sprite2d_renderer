"""Things to hold, in the cartoon pen: one drawing for the item of the game
(``targets/props/hand_items.py``) and for a thing painted in a fist (``gear``).

A drawing gets the pen, ``at(s, w)`` and the size of a centimetre. ``at`` is
the place ``s`` cm along the thing from the middle of the fist, and ``w`` cm
across it. The far end is at positive ``s``.
"""

from __future__ import annotations

from ...authoring.toon_pen import oval, path, poly
from .stage import FINE, IN, LIT, shade_of

BRASS, LEATHER = (240, 190, 84), (134, 84, 52)


def laser_sword(p, at, k: float) -> None:
    """A bar of light on a steel tube, that a smith of the valley fitted with a
    brass guard, a leather grip and a pommel."""
    p.fill(poly([at(9, 5.4), at(80, 4.8), at(84, 3.0), at(86, 0), at(84, -3.0), at(80, -4.8), at(9, -5.4)]), (110, 226, 255), .42)
    blade = poly([at(9, 2.6), at(79, 2.3), at(82.5, 0), at(79, -2.3), at(9, -2.6)])
    p.shape(blade, (110, 226, 255), 0, 0, 0, lambda: p.line("M {},{} L {},{}".format(*at(9, 0), *at(79, 0)), 2.3 * k, (250, 255, 255)))
    # Light has no ink: its line is a deeper colour of the light.
    p.line(blade, IN * .8, (24, 122, 168))
    p.shape(poly([at(-9, 2.0), at(8, 2.2), at(8, -2.2), at(-9, -2.0)]), LEATHER, IN, 0, 0)
    p.shape(path([at(7, 8), at(10, 7.4), at(10.4, 0), at(10, -7.4), at(7, -8), at(6.6, 0)], True), BRASS, IN, 0, 0)
    p.shape(oval(*at(-10.5, 0), 3.0 * k), BRASS, IN, 0, 0)


def flashlight(p, at, k: float) -> None:
    """A yellow flashlight, lit, with a flat beam. It came through the gate; no
    one in this world has a smartphone (``tech.no_smartphones`` in the story
    repository), and a light on a tube is not read as one."""
    glow = (255, 238, 150)
    p.fill(poly([at(24, 6.0), at(60, 17), at(63, 9), at(64, 0), at(63, -9), at(60, -17), at(24, -6.0)]), glow, .30)
    p.fill(poly([at(24, 3.6), at(50, 9), at(52, 0), at(50, -9), at(24, -3.6)]), (255, 250, 214), .42)
    yellow, dark = (250, 196, 52), (62, 64, 80)

    def ribs():
        for s in (-7.0, -4.4, -1.8, .8, 3.4):
            p.line("M {},{} L {},{}".format(*at(s, 4), *at(s, -4)), .9 * k, (206, 140, 36))
    p.shape(path([at(24, 5.6), at(26.4, 2.6), at(26.4, -2.6), at(24, -5.6)], True), (255, 252, 226), IN, 0, 0)
    p.shape(poly([at(-11, 3.5), at(12, 3.5), at(12, -3.5), at(-11, -3.5)]), yellow, IN, shade_of(7 * k), LIT, ribs)
    p.shape(poly([at(-13.6, 3.0), at(-10.6, 3.7), at(-10.6, -3.7), at(-13.6, -3.0)]), dark, IN, 0, 0)
    p.shape(poly([at(11, 3.7), at(20, 6.8), at(20, -6.8), at(11, -3.7)]), yellow, IN, shade_of(12 * k), LIT)
    p.shape(poly([at(19.4, 7.4), at(24, 7.4), at(24, -7.4), at(19.4, -7.4)]), dark, IN, 0, LIT)
    p.shape(oval(*at(7.4, -3.4), 1.9 * k), (232, 84, 60), FINE, 0, 0)


THINGS = {"laser_sword": laser_sword, "flashlight": flashlight}

__all__ = ["THINGS"]
