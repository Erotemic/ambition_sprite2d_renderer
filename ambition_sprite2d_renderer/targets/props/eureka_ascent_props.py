"""Roof landings and altitude markers on the Eureka tether ascent.

Signs remain level-authored text on blank display faces. The two landing
caps are exactly at the solid walk line (3184), and the shaft stays open.
"""
from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import Canvas, S
from .orbital_climb_props import PAL, _rect, _line, _poly, _ellipse
from .orbital_station import AMBER, CYAN, HULL, HULL_LIGHT, INK, STEEL, STEEL_DARK, STEEL_LIGHT, lamp

ROOF=3184
FLOOR=3200
SHAFT=(576,704)
SCREEN=(29,46,57)


def notice(c,left,right,top,bottom):
    """Beveled weatherproof display with narrow status lamps and glass."""
    _rect(c,left,top,right,bottom,INK)
    _rect(c,left+1,top+1,right-1,bottom-1,STEEL)
    _poly(c,[(left+1,top+1),(right-1,top+1),(right-5,top+5),(left+5,top+5)],STEEL_LIGHT)
    _poly(c,[(left+1,top+1),(left+5,top+5),(left+5,bottom-5),(left+1,bottom-1)],HULL)
    _poly(c,[(left+1,bottom-1),(left+5,bottom-5),(right-5,bottom-5),(right-1,bottom-1)],STEEL_DARK)
    _rect(c,left+5,top+5,right-5,bottom-5,INK)
    _rect(c,left+6,top+6,right-6,bottom-6,SCREEN)
    # Thin inner highlights leave the broad text region unobstructed.
    _rect(c,left+7,top+6,right-7,top+7,(61,90,107))
    _rect(c,left+7,bottom-7,right-7,bottom-6,(18,33,44))
    _rect(c,left+8,bottom-3,right-8,bottom-2,STEEL_LIGHT)
    # Sealed edges and recessed telemetry strip leave the runtime text clear.
    _rect(c,left+7,top+8,left+10,bottom-9,STEEL_DARK)
    _rect(c,right-10,top+8,right-7,bottom-9,STEEL_DARK)
    for i in range(5):
        _rect(c,left+16+i*7,bottom-10,left+20+i*7,bottom-8,CYAN if i<3 else STEEL_LIGHT)
    _rect(c,right-30,bottom-10,right-14,bottom-8,AMBER)
    for x in (left+3,right-3):
        for y in (top+3,bottom-3):
            _ellipse(c,x,y,.9,.9,INK)
    for x in (left+10,right-10):
        _ellipse(c,x,top+9,2,2,INK)
        _ellipse(c,x,top+9,1.15,1.15,AMBER)


def shelf(c,left,right,lip):
    """Steel landing cap, ribbed fascia and shaft-side hazard strip."""
    _rect(c,left,ROOF,right,FLOOR,STEEL_DARK)
    _rect(c,left,ROOF,right,ROOF+2,HULL_LIGHT)
    _rect(c,left,ROOF+2,right,ROOF+5,STEEL_LIGHT)
    _rect(c,left,ROOF+6,right,ROOF+8,INK)
    _rect(c,left,ROOF+8,right,FLOOR-2,STEEL)
    c.put(c.mask(lambda p:[p.rect(x,ROOF+9,x+2.1,FLOOR-2) for x in range(left+36,right-10,40)]),STEEL_DARK)
    c.put(c.mask(lambda p:[p.rect(x+2.1,ROOF+9,x+3.1,FLOOR-2) for x in range(left+36,right-10,40)]),STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.ellipse(x,ROOF+11,1.1) for x in range(left+17,right-6,40)]),HULL_LIGHT)
    # A heavier sill with actual attachment plates at the ends of each run.
    for x in range(left+8,right-12,80):
        _rect(c,x,ROOF+7,x+11,FLOOR-1,STEEL_DARK)
        _ellipse(c,x+5,ROOF+11,2.4,2.4,HULL_LIGHT)
        _ellipse(c,x+5,ROOF+11,1.1,1.1,STEEL_DARK)
    _rect(c,lip-24,ROOF,lip,ROOF+7,AMBER)
    c.put(c.mask(lambda p:[p.poly([(x,ROOF+7),(x+3,ROOF+7),(x+8,ROOF),(x+5,ROOF)])
                            for x in range(lip-24,lip-7,7)]),INK)


def _landing(c,left,right,lamp_x,lip,board):
    x0,x1=board
    for x in (x0+48,x1-47):
        _rect(c,x,3128,x+7,ROOF,STEEL_DARK)
        _rect(c,x+1,3128,x+3,ROOF,STEEL_LIGHT)
        _rect(c,x-3,ROOF-5,x+10,ROOF,STEEL)
    # Triangulated sign supports, entirely below the sign face and above
    # the existing walk line. Keep the central shaft unobstructed.
    for x in (x0+48,x1-47):
        for side in (-1,1):
            _line(c,[(x+3,3140),(x+3+side*15,ROOF-3)],2.6,STEEL_DARK)
            _line(c,[(x+3,3140),(x+3+side*15,ROOF-3)],.8,STEEL_LIGHT)
    notice(c,x0,x1,3092,3133)
    _rect(c,lamp_x-3,ROOF-17,lamp_x+4,ROOF,STEEL_DARK)
    _rect(c,lamp_x-2,ROOF-14,lamp_x,ROOF,STEEL_LIGHT)
    _rect(c,lamp_x-5,ROOF-22,lamp_x+6,ROOF-11,STEEL_DARK)
    _rect(c,lamp_x-4,ROOF-21,lamp_x+5,ROOF-19,STEEL_LIGHT)
    lamp(c,lamp_x,ROOF-17,AMBER,r=3,glow=7)
    shelf(c,left,right,lip)


def _window(c, bounds, fn, *args):
    """Paint a disjoint room-coordinate window with the same supersampling.

    Most of the tall ascent sprite is empty space. Each non-overlapping
    fixture can be painted on a small Canvas and copied into the room
    canvas without allocating a room-height mask for every rivet.
    """
    x0,y0,x1,y1=bounds
    tile=Canvas(c.tag,x1-x0,y1-y0,origin=(x0,y0),ppu=c.k/S)
    fn(tile,*args)
    ix,iy=int(round((x0-c.o[0])*c.k)),int(round((y0-c.o[1])*c.k))
    sl=(slice(iy,iy+tile.H),slice(ix,ix+tile.W))
    c.rgb[sl]=tile.rgb
    c.alpha[sl]=tile.alpha


def low_route(c,_):
    left,right=SHAFT
    _window(c,(16,3088,left,FLOOR),_landing,16,left,left-13,left,(300,546))
    _window(c,(right,3088,1264,FLOOR),_landing,right,1264,right+13,right+24,(734,980))
    _window(c,(711,2926,981,2967),notice,711,981,2926,2967)
    _window(c,(711,2219,981,2262),notice,711,981,2219,2262)


def high_route(c,_):
    _window(c,(711,1419,981,1461),notice,711,981,1419,1461)
    _window(c,(299,612,573,655),notice,299,573,612,655)


PIECES={
    'climb_route_lower':Piece((16,2200,1264,FLOOR),low_route),
    'climb_route_upper':Piece((288,600,992,1476),high_route),
}
TARGETS=targets(PIECES,PAL)
