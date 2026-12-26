"""The walks of Capital's districts: one short piece for each trade, that a
room lays end to end under a walk line (`_put.walk` of the Business
generator). The top of the frame is the walk line.
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import _steps
from ._district_props import targets

WIDTH = 64


def girder(top, web, rivet):
    """A flat top on an open girder."""
    def draw(b):
        b.rect(0, 0, WIDTH, 18, INKY); b.rect(0, 1.6, WIDTH, 6, top); b.rect(0, 1.6, WIDTH, 3, mix(top, (255, 252, 240), .55)); b.rect(0, 14, WIDTH, 16.6, web)
        b.lines([[(x, 14), (x + 8, 6)] for x in (0, 16, 32, 48)] + [[(x + 8, 6), (x + 16, 14)] for x in (0, 16, 32, 48)], 2.2, web); b.ovals([(x, 3.8, 1.1, 1.1) for x in (8, 24, 40, 56)], rivet)
    return draw


def board(top, front, dark):
    """A moulded shelf of wood, with brackets under it."""
    def draw(b):
        b.rect(0, 0, WIDTH, 15, INKY); b.rect(0, 1.6, WIDTH, 6, top); b.rect(0, 1.6, WIDTH, 3, mix(top, (255, 250, 230), .5)); b.rect(0, 7.4, WIDTH, 13.4, front)
        b.rects([(x, 9, x + 11, 12) for x in _steps(2.5, WIDTH, 16)], dark)
    return draw


def grating(b):
    """A fire escape's landing: bars, and a rail of rust."""
    b.rect(0, 0, WIDTH, 5.6, INKY); b.rect(0, 1.4, WIDTH, 4.2, (176, 92, 62)); b.rects([(x, 5, x + 3, 13) for x in _steps(2.5, WIDTH, 8)], INKY); b.rect(0, 12, WIDTH, 16, INKY); b.rect(0, 13, WIDTH, 15, (114, 58, 50))


STYLES = {
    "slop": girder((198, 184, 236), (186, 88, 204), (64, 42, 118)), "supply": girder((232, 132, 48), (170, 80, 34), (110, 52, 30)),
    "wood": board((188, 132, 88), (110, 66, 44), (64, 38, 28)), "gilt": board((226, 178, 84), (112, 30, 62), (226, 178, 84)), "iron": grating,
}
PIECES = {f"business_walk_{name}": thing(WIDTH, 18, draw, px=4, ink=0) for name, draw in STYLES.items()}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
