"""What holds a ledge that stands out from a wall: two corbels under it.

A ledge of a room is a strip that a body stands on. Where no post, wall or
rope of the room's art is under it, it hangs from nothing. `district_kit.held`
puts a corbel near each end, in the material of the place:

- `shelf_corbel_oak`: a carved oak block with an iron strap.
- `shelf_corbel_stone`: a stepped stone block.
- `shelf_corbel_steel`: a riveted gusset plate.

Each is 22 wide and 30 high. Its top is the underside of the ledge.
"""
from __future__ import annotations

from ._district_props import Piece, targets
from ._furniture import INKY, OAK, OAK_DARK, OAK_LIGHT, T
from ._toon_pen import blend, box, oval

STONE, STONE_DARK, STONE_LIGHT = (134, 128, 118), (92, 88, 88), (178, 172, 156)
STEEL, STEEL_DARK, STEEL_LIGHT = (108, 124, 146), (66, 78, 102), (170, 188, 204)
IRON = (62, 58, 72)


def oak(p):
    p.shape("M 3,1.2 H 19 V 9 Q 18,13 15.4,16 Q 13.4,19 13.8,24 Q 13.8,28.6 11,28.8 Q 8.2,28.6 8.2,24 Q 8.6,19 6.6,16 Q 4,13 3,9 Z",
            OAK, ink=1.7, shade=(3, 0), lit=(1.2, 1.2), dark=OAK_DARK, light=OAK_LIGHT)
    p.line("M 11,10 V 21", 1.1, OAK_DARK)
    p.shape(box(1.6, 1.2, 20.4, 6, 1), IRON, ink=1.4, shade=0, lit=(0, 1), light=blend(IRON, (255, 255, 255), .4))
    for x in (6, 16):
        p.fill(oval(x, 3.7, 1), blend(IRON, (255, 255, 255), .55))


def stone(p):
    for x, y, w, h in ((6.6, 19, 8.8, 9.6), (4, 10.4, 14, 9.6), (1.4, 1.2, 19.2, 10.2)):
        p.shape(box(x, y, x + w, y + h, 1.6), STONE, ink=1.6, shade=(3, 1.4), lit=(1.2, 1.4), dark=STONE_DARK, light=STONE_LIGHT)


def steel(p):
    p.shape("M 2,1.2 H 20 V 7 L 13.6,27 Q 11,30 8.4,27 L 2,7 Z", STEEL, ink=1.7, shade=(3, 0), lit=(1.2, 1.4), dark=STEEL_DARK, light=STEEL_LIGHT)
    p.shape("M 7.6,10.6 H 14.4 L 11,20.6 Z", INKY, ink=0, shade=0, lit=0)
    for x, y in ((5.4, 4.6), (16.6, 4.6), (11, 25)):
        p.fill(oval(x, y, 1.3), INKY)
        p.fill(oval(x - .3, y - .3, .7), STEEL_LIGHT)


PIECES = {f"shelf_corbel_{name}": Piece.foreground((0, 0, 22, 30), T(draw), enlarged=2)
          for name, draw in (("oak", oak), ("stone", stone), ("steel", steel))}

TARGETS = targets(PIECES, {})

__all__ = ["PIECES", "TARGETS"]
