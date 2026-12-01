"""The upper grow deck and its stairs in the orbital station.

The stair tread and gallery heights match the room's existing surfaces.
Paint the open steel structure in room coordinates, without adding routes.
"""

from ._district_props import Piece, targets
from ._town_kit import box
from .castle_godwin import lettering
from .orbital_station import AMBER, HULL, HULL_LIGHT, INK, STEEL, STEEL_DARK, STEEL_LIGHT, lamp

DECK = 512
FLOOR = 704
TEAL = (56, 99, 112)


def stairs(c, foot, rise):
    """Open steel stringer, tread plates, nosings and connected handrail."""
    def x(offset):
        return foot + rise * offset

    def y(offset):
        return FLOOR - offset * 2 / 3

    def points(coords):
        return [(x(a), y(a)+b) for a,b in coords]

    # Stringer web and continuous flanges. Open space below the stairs is
    # retained. Paint in batches: each mask is room-sized.
    c.put(c.mask(lambda p:p.poly(points([(0,0),(288,0),(288,18),(22,22)]))), INK)
    c.put(c.mask(lambda p:p.poly(points([(10,2),(288,2),(288,14),(27,17)]))), STEEL)
    c.put(c.mask(lambda p:p.line(points([(17,15),(288,14)]),2.4)), STEEL_LIGHT)
    # Keep the original tread top and depth, but give each tread a folded
    # lip, tread grooves, and a visible connection to the stringer.
    for colour, top, bottom, inset in ((STEEL_DARK,-6,9,0),(STEEL,-4,5,1.4),(HULL_LIGHT,-6,-4.5,0),(TEAL,5.5,8,2)):
        c.put(c.mask(lambda p:[p.rect(min(x(i*18),x((i+1)*18))+inset,FLOOR-i*12+top,
                                    max(x(i*18),x((i+1)*18))-inset,FLOOR-i*12+bottom) for i in range(16)]),colour)
    c.put(c.mask(lambda p:[p.ellipse(x(i*18+9),FLOOR-i*12+2,1.25) for i in range(16)]),INK)
    c.put(c.mask(lambda p:[p.ellipse(x(i*18+9)-.3,FLOOR-i*12+1.6,.55) for i in range(16)]),HULL_LIGHT)
    # The existing rail is scenery, behind the walk line. Each upright
    # meets its tread rather than terminating in midair.
    c.put(c.mask(lambda p:[p.line(points([(i*48,0),(i*48,-32)]),4.5) for i in range(7)]),STEEL_DARK)
    c.put(c.mask(lambda p:[p.line(points([(i*48-1,-1),(i*48-1,-31)]),1.4) for i in range(7)]),STEEL_LIGHT)
    c.put(c.mask(lambda p:p.line(points([(0,-32),(288,-32)]),4.2)),STEEL_DARK)
    c.put(c.mask(lambda p:p.line(points([(0,-32),(288,-32)]),2.1)),HULL)
    c.put(c.mask(lambda p:p.line(points([(3,-18),(285,-18)]),2.1)),STEEL)
    c.put(c.mask(lambda p:[p.ellipse(x(i*48),y(i*48)-32,1.7) for i in range(7)]),HULL_LIGHT)


def boarding_mark(c, x):
    """Back-wall sign with a bolted frame and original boarding arrow."""
    c.put(c.mask(box(x-18,FLOOR-54,x+18,FLOOR-35)),INK)
    c.put(c.mask(box(x-16,FLOOR-52,x+16,FLOOR-37)),TEAL)
    c.put(c.mask(lambda p:p.poly([(x,FLOOR-51),(x-7,FLOOR-44),(x-3,FLOOR-44),(x-3,FLOOR-38),
                                  (x+3,FLOOR-38),(x+3,FLOOR-44),(x+7,FLOOR-44)])),AMBER)
    c.put(c.mask(lambda p:[p.ellipse(x+d,FLOOR-44,.9) for d in (-13,13)]),HULL_LIGHT)


def grow_deck(c, _kit):
    # Upright I-section columns, welded knee braces and bolted footplates.
    # No additional horizontal ledges in the space below the gallery.
    for x in (1328,1776):
        direction=1 if x==1328 else -1
        c.put(c.mask(box(x-6,DECK+16,x+6,FLOOR)),INK)
        c.put(c.mask(box(x-4,DECK+16,x+4,FLOOR)),STEEL)
        c.put(c.mask(box(x-4,DECK+19,x-1,FLOOR-9)),STEEL_LIGHT)
        c.put(c.mask(box(x+2,DECK+19,x+4,FLOOR-9)),STEEL_DARK)
        c.put(c.mask(lambda p:p.poly([(x-4,DECK+19),(x+4,DECK+19),(x+direction*34,DECK+19),
                                      (x+direction*30,DECK+27),(x+direction*4,DECK+65),(x-4,DECK+65)])),STEEL_DARK)
        c.put(c.mask(lambda p:p.line([(x+direction*2,DECK+59),(x+direction*28,DECK+23)],3)),STEEL_LIGHT)
        c.put(c.mask(box(x-12,FLOOR-9,x+12,FLOOR)),INK)
        c.put(c.mask(box(x-11,FLOOR-9,x+11,FLOOR-5)),STEEL)
        c.put(c.mask(lambda p:[p.ellipse(x+d,FLOOR-7,1.4) for d in (-8,8)]),HULL_LIGHT)
    stairs(c,1024,1)
    stairs(c,2080,-1)
    # Same gallery top. Metal channel with dark recesses between short web
    # stiffeners, not disconnected black boxes.
    c.put(c.mask(box(1312,DECK,1792,DECK+19)),INK)
    c.put(c.mask(box(1313,DECK+7,1791,DECK+17)),STEEL)
    c.put(c.mask(lambda p:[p.rect(x,DECK+8,x+32,DECK+15) for x in range(1328,1760,44)]),STEEL_DARK)
    c.put(c.mask(lambda p:[p.line([(x,DECK+8),(x,DECK+15)],1.7) for x in range(1325,1790,44)]),STEEL_LIGHT)
    c.put(c.mask(box(1312,DECK,1792,DECK+7)),HULL)
    c.put(c.mask(box(1312,DECK,1792,DECK+2)),HULL_LIGHT)
    c.put(c.mask(box(1312,DECK+17,1792,DECK+19)),STEEL_LIGHT)
    # Matching handrail, with a secondary rail behind the actor.
    c.put(c.mask(lambda p:[p.rect(x,DECK-32,x+4,DECK) for x in range(1312,1792,48)]),STEEL_DARK)
    c.put(c.mask(lambda p:[p.rect(x+.5,DECK-31,x+1.8,DECK-3) for x in range(1312,1792,48)]),STEEL_LIGHT)
    c.put(c.mask(box(1312,DECK-33,1792,DECK-30)),HULL)
    c.put(c.mask(box(1312,DECK-18,1792,DECK-16)),STEEL)
    c.put(c.mask(lambda p:[p.ellipse(x+2,DECK-3,1.15) for x in range(1312,1792,48)]),HULL_LIGHT)
    for x in (1335,1456,1584,1768):
        c.put(c.mask(box(x-5,DECK+16,x+5,DECK+21)),INK)
        lamp(c,x,DECK+20,AMBER,r=2,glow=6,k=.7)
    # The original highest artwork is the suspended sign at y=439.
    c.put(c.mask(box(1652,439,1768,464)),STEEL_DARK)
    c.put(c.mask(box(1654,441,1766,462)),TEAL)
    c.put(c.mask(box(1656,443,1764,460)),INK)
    lettering(c,"GROW DECK",1710,446,11,HULL_LIGHT)
    c.put(c.mask(lambda p:p.line([(1710,464),(1710,DECK-33)],3)),STEEL_DARK)
    c.put(c.mask(lambda p:p.line([(1710,465),(1710,DECK-33)],1)),STEEL_LIGHT)
    boarding_mark(c,1024)
    boarding_mark(c,2080)


TARGETS = targets({"orbital_grow_deck": Piece((992,434,2112,704),grow_deck)}, {})
