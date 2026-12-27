"""Draw metal fittings in a local profile."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Callable

INK = "#211d24"
BLACK = "#302e35"
IRON = "#48454d"
STEEL = "#727079"
STEEL_L = "#b7b0aa"
RED = "#962f36"
RED_D = "#57252e"
RED_L = "#d25d52"
BRASS = "#b68a4d"
BRASS_D = "#775538"
GOLD = "#e0bb73"
GOLD_L = "#ffe2a0"


@dataclass(frozen=True, eq=False)
class Livery:
    """What makes one locomotive another person: its paint, and the fittings
    that are drawn in place of the outlaw's (`_locomotive_liveries.py`)."""

    name: str
    colours: dict = field(default_factory=dict)
    ramps: dict = field(default_factory=dict)
    stack: Callable | None = None
    load: Callable | None = None
    badge: Callable | None = None
    brim: Callable | None = None
    crown: Callable | None = None
    solid_plow: bool = False
    #: How much more, or less, than the outlaw it narrows its eye.
    squint: float = 0.
    #: The height of the chimney's mouth over its saddle.
    mouth: float = 70.


#: The outlaw's own paint.
PLAIN = Livery('plain')
_worn = PLAIN


def worn() -> Livery:
    return _worn


@contextmanager
def wearing(livery):
    """Draw all parts in `livery`."""
    global _worn
    before, _worn = _worn, livery
    try:
        yield livery
    finally:
        _worn = before


class Profile:
    """Reflect local art for the other facing."""

    def __init__(self, c, face):
        self.c = c
        self.face = face
        self.paint = _worn.colours

    def ink(self, colour):
        return self.paint.get(colour, colour) if self.paint else colour

    def pt(self, p):
        return (p[0] * self.face, p[1])

    def poly(self, pts, fill, edge=INK, w=1.8):
        self.c.poly([self.pt(p) for p in pts], self.ink(fill), self.ink(edge), w)

    def line(self, pts, fill, w=1.5):
        self.c.line([self.pt(p) for p in pts], self.ink(fill), w)

    def oval(self, p, rx, ry, fill, edge=INK, w=1.5, angle=0):
        self.c.oval(self.pt(p), rx, ry, self.ink(fill), self.ink(edge), w, angle * self.face)

    def disk(self, p, r, fill, edge=INK, w=1.5):
        self.oval(p, r, r, fill, edge, w)


def paint_part(scene, name, at, key, paint, face, angle=0., anchor=(0., 0.), *, parent=None):
    """Paint this facing about a named part frame."""
    if _worn is not PLAIN:
        key = (key, _worn.name)
    scene.bind(name, at, degrees=angle, parent=parent)
    with scene.part(name, anchor=anchor, key=key):
        if not scene.cached:
            paint(Profile(scene, face))


def box(c, x0, y0, x1, y1, fill, edge=INK, w=1.6, bevel=2):
    b = min(bevel, (x1 - x0) / 2, (y1 - y0) / 2)
    c.poly([(x0 + b, y0), (x1 - b, y0), (x1, y0 + b), (x1, y1 - b),
            (x1 - b, y1), (x0 + b, y1), (x0, y1 - b), (x0, y0 + b)],
           fill, edge, w)


def rivet(c, x, y, r=1.7, fill=STEEL_L):
    c.disk((x, y), r, fill, INK, .7)
    c.line([(x - r * .40, y - r * .40), (x + r * .30, y + r * .05)], IRON, .65)


def beam(c, length, r, fill=IRON):
    box(c, 0, -r, length, r, fill, INK, 1.6, bevel=min(3., r))
    c.line([(3, -r + 2), (length - 3, -r + 2)], STEEL_L, 1.5)
