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

from ...authoring.toon_pen import oval
from .. import extras
from ..draw import ITEM_REST_ANGLE, grip_point
from ..drawkit import Part, make_ctx
from ..family import family_of
from ..svgout import using
from . import details, hair, held
from .stage import IN, OUT, RIM, Stage, lerp

#: The gear drawings that need only a grip or a strap.
HELD = frozenset({"calculator", "workshop_wrench", "band_guitar", "band_bass", "sticks_parts", "triangle_parts",
                  "fireplace_guitar", "beacon_bass", "twin_guitar", "twin_bass"})
#: How much bolder their lines are here than in the look they were drawn for.
BOLDER = 1.4


def head_torch(st: Stage) -> None:
    """A strap over the hair, and a lamp on the brow."""
    h = st.head
    hh, q = h.hh, hair.on_band(h, ((h.edge(.300)[0] - .075, .300), (h.edge(.235)[1] + .040, .235)))
    sag = hh * (.05 if st.front else .02)

    def strap(p):
        line = hair.bow(q(-1, 0), q(1, 0), sag)
        p.line(line, hh * .075 + RIM)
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


def _thing(name: str) -> Callable[[Stage], None]:
    """An item of the game (``held``), painted in the fist of a picture. A
    character of the game that carries one has it as an item, not as gear."""
    def gear(st: Stage) -> None:
        at = _in_fist(st, ITEM_REST_ANGLE)
        _held(st, name, lambda p: held.THINGS[name](p, at, st.k))
    return gear


#: Gear with a drawing of its own here, other than a hat (``hair.HATS_OF_GEAR``), by the name of its function.
WORN: Dict[str, Callable[[Stage], None]] = {"head_torch": head_torch, **{name: _thing(name) for name in held.THINGS}}


def draw(st: Stage, zmap) -> List[Part]:
    parts: List[Part] = []
    for fn in extras.gear():
        name = getattr(fn, "gear", "")
        if name not in details.DETAILS:
            name = getattr(fn, "__name__", name)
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
