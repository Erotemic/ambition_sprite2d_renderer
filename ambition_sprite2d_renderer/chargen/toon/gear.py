"""What a target adds to a person (``extras.using``), in the cartoon look.

A thing in a fist or on a strap needs only the place of the grip, so its own
drawing is good here with a bolder line. A thing on the head must fit the
cartoon head, so it has a drawing here. What is on the clothes is in
``details``. Gear that has none of these is an error: a
resident must not lose what it carries when it moves to this look.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable, Dict, List

from ...authoring.toon_pen import oval, path, poly
from .. import extras
from ..draw import ITEM_REST_ANGLE, grip_point
from ..drawkit import Part, make_ctx
from ..family import family_of
from ..svgout import using
from . import details, hair
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, shade_of

#: The gear drawings that need only a grip or a strap.
HELD = frozenset({"calculator", "workshop_wrench", "band_guitar", "band_bass", "sticks_parts", "triangle_parts"})
#: How much bolder their lines are here than in the look they were drawn for.
BOLDER = 2.4


def head_torch(st: Stage) -> None:
    """A strap over the hair, and a lamp on the brow."""
    h = st.head
    hh, q = h.hh, hair.on_band(h, ((h.edge(.300)[0] - .075, .300), (h.edge(.235)[1] + .040, .235)))
    sag = hh * (.05 if st.front else .02)

    def strap(p):
        line = hair.bow(q(-1, 0), q(1, 0), sag)
        p.line(line, hh * .075 + 2.2)
        p.line(line, hh * .075, (62, 84, 58))
        if st.front:
            u = lerp(0, .98, h.t)
            x, y = q(u, 0)
            y += sag * (1 - u * u) * .5
            p.shape(oval(x, y, hh * .110 * lerp(1, .70, st.turn), hh * .110), (74, 78, 92), OUT * .9, 0, 0)
            p.shape(oval(x + hh * .012 * h.t, y, hh * .066 * lerp(1, .70, st.turn), hh * .066), (255, 244, 176), IN * .7, 0, 0)
    st.part("head_torch", "head", 58.5, strap)


def _in_fist(st: Stage, angle: float):
    """A place ``s`` cm along a thing in the right fist, and ``w`` cm across it."""
    g, a, k = st.p(grip_point(st.fig, "right")), math.radians(-angle), st.k
    ux, uy = math.cos(a), math.sin(a)
    return lambda s, w: (g[0] + (ux * s - uy * w) * k, g[1] + (uy * s + ux * w) * k)


def _held(st: Stage, name: str, draw) -> None:
    """In the fist: the fingers are over it (``details.settle``)."""
    st.part(name, "near_grip", 48.0, draw)
    st.over[name] = ("near_hand", -.02)


def laser_sword(st: Stage) -> None:
    """A bar of light on a steel tube, that a smith of the valley fitted with a
    brass guard, a leather grip and a pommel."""
    at, k = _in_fist(st, ITEM_REST_ANGLE), st.k

    def draw(p):
        p.fill(poly([at(9, 5.4), at(80, 4.8), at(84, 3.0), at(86, 0), at(84, -3.0), at(80, -4.8), at(9, -5.4)]), (110, 226, 255), .42)
        blade = poly([at(9, 2.6), at(79, 2.3), at(82.5, 0), at(79, -2.3), at(9, -2.6)])
        p.shape(blade, (110, 226, 255), 0, 0, 0, lambda: p.line("M {},{} L {},{}".format(*at(9, 0), *at(79, 0)), 2.3 * k, (250, 255, 255)))
        # Light has no ink: its line is a deeper colour of the light.
        p.line(blade, IN * .8, (24, 122, 168))
        p.shape(poly([at(-9, 2.0), at(8, 2.2), at(8, -2.2), at(-9, -2.0)]), (134, 84, 52), IN, 0, 0)
        p.shape(path([at(7, 8), at(10, 7.4), at(10.4, 0), at(10, -7.4), at(7, -8), at(6.6, 0)], True), (240, 190, 84), IN, 0, 0)
        p.shape(oval(*at(-10.5, 0), 3.0 * k), (240, 190, 84), IN, 0, 0)
    _held(st, "laser_sword", draw)


def field_radio(st: Stage) -> None:
    """A two-way radio of the Gate Authority: a thick case with an orange
    stripe, a speaker, a knob, a lamp and a long aerial. No one in this world
    has a smartphone (``tech.no_smartphones`` in the story repository), and
    this must not be read as one."""
    at, k = _in_fist(st, 74.0), st.k

    def draw(p):
        line = lambda a, b, width, tone=INK: p.line("M {},{} L {},{}".format(*a, *b), width, tone)
        line(at(20, 3.8), at(47, 3.2), 3.0 * k + 2.2)
        line(at(20, 3.8), at(47, 3.2), 3.0 * k - .6, (92, 98, 116))
        p.shape(oval(*at(48, 3.2), 2.3 * k), (92, 98, 116), IN, 0, 0)
        p.shape(poly([at(19, -1.4), at(23.5, -1.4), at(23.5, -5.4), at(19, -5.4)]), (206, 210, 220), IN, 0, 0)

        def face():
            p.fill(poly([at(15, 9), at(18, 9), at(18, -9), at(15, -9)]), (240, 138, 60))
            for i in range(4):
                line(at(6.2 + 2.2 * i, 3.8), at(6.2 + 2.2 * i, -3.8), 1.1 * k, (58, 62, 78))
        p.shape(poly([at(-7, 6.2), at(20, 6.2), at(20, -6.2), at(-7, -6.2)]), (138, 150, 170), OUT, shade_of(12 * k), LIT, face)
        p.shape(oval(*at(16.5, -3.6), 1.7 * k), (150, 255, 160), FINE, 0, 0)
    _held(st, "field_radio", draw)


#: Gear with a drawing of its own here, other than a hat (``hair.HATS_OF_GEAR``), by the name of its function.
WORN: Dict[str, Callable[[Stage], None]] = {"head_torch": head_torch, "laser_sword": laser_sword, "field_radio": field_radio}


def draw(st: Stage, zmap) -> List[Part]:
    parts: List[Part] = []
    for fn in extras.gear():
        name = fn.__name__
        if name in hair.HATS_OF_GEAR:
            continue
        if name in WORN:
            WORN[name](st)
        elif name in details.DETAILS:
            details.DETAILS[name](st, st.clothes)
        elif name in HELD:
            style = family_of(st.spec).style
            with using(replace(style, outline=style.outline * BOLDER)):
                parts += fn(make_ctx(st.fig, st.view, st.cv), zmap)
        else:
            raise ValueError(f"{st.spec.name}: the toon look has no drawing for the gear {name!r}")
    return parts


__all__ = ["HELD", "WORN", "draw"]
