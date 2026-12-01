"""The service walks from Bell's Livery to the water tower."""

from __future__ import annotations

from ._district_props import Piece, targets
from .frontier_props import (HULL_ORANGE, PAL, PLANK, PLANK_LIGHT, STEEL_DARK,
                             STEEL_LIGHT, MACHINE_INK, machine_bolts,
                             machine_panel, machine_valve, crate, deck_edge)
from ._town_kit import box


def tower_pump_pipe(canvas, _kit):
    """The pump pipe down from the water tower's walks: the walks are the
    room's cells, and their posts and railings are Structure cells."""
    pipe = [(1440, 419), (1484, 423), (1560, 423), (1578, 442),
            (1578, 518), (1606, 542), (1606, 608)]
    canvas.put(canvas.mask(lambda pen: pen.line(pipe, 10)), MACHINE_INK)
    canvas.put(canvas.mask(lambda pen: pen.line(pipe, 7)), HULL_ORANGE)
    canvas.put(canvas.mask(lambda pen: pen.line([(x-1,y-1) for x,y in pipe], 1.6)), (220,150,87))
    # Clamped joints and a valve on the vertical run; preserve the exact route.
    for x,y in ((1465,421),(1532,423)):
        canvas.put(canvas.mask(box(x-3,y-6,x+3,y+6)),STEEL_DARK)
        canvas.put(canvas.mask(box(x-2,y-6,x,y+6)),STEEL_LIGHT)
    for y in (456,506):
        canvas.put(canvas.mask(box(1571,y-3,1585,y+3)),STEEL_DARK)
        canvas.put(canvas.mask(box(1572,y-3,1584,y-1)),STEEL_LIGHT)
    machine_valve(canvas,1578,481,7)
    canvas.put(canvas.mask(box(1598,602,1613,608)),STEEL_DARK)
    machine_bolts(canvas,[(1601,605),(1610,605)],1.0)


def boardwalk_crate(canvas, _kit):
    """The crate on the boardwalk under the water tower: its top is a walk."""
    crate(canvas, 1620, 544, 1708, 608, PLANK)
    # Heavy shipping crate with fitted steel corner straps and manifest.
    for x in (1621,1699):
        canvas.put(canvas.mask(box(x,546,x+8,608)),STEEL_DARK)
        canvas.put(canvas.mask(box(x+1,547,x+3,606)),STEEL_LIGHT)
        machine_bolts(canvas,[(x+4,y) for y in (553,579,601)],1.1)
    machine_panel(canvas,1651,562,1677,577,(206,196,161),bolts=False)
    canvas.put(canvas.mask(lambda p:[p.rect(1655,y,1673-(y%3)*3,y+1) for y in (566,569,572)]),MACHINE_INK)
    deck_edge(canvas, 1616, 1712, 544, PLANK_LIGHT)


TARGETS = targets({
    "frontier_water_tower_pump_pipe": Piece((1432, 412, 1614, 612), tower_pump_pipe),
    "frontier_boardwalk_crate": Piece((1612, 538, 1716, 612), boardwalk_crate),
}, PAL)
