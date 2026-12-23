"""Draw the gallery signs and stonework of the Noodly Nave."""

from ._noodly_detail import noodle_band
from ._town_kit import mix
from ._district_props import Piece, targets
from ._town_kit import box

STONE = (95, 67, 72)
SHADOW = (57, 41, 53)
MORTAR = (79, 56, 64)
BRONZE = (160, 108, 72)
GOLD = (221, 168, 92)
WATER = (152, 208, 220)
OFFERING = (169, 199, 126)
SILVER = (218, 214, 221)


def sign(c, x, y, post, floor, color, emblem):
    """A bronze-framed hanging wayfinding plaque on its original post."""
    c.put(c.mask(lambda p:p.line([(post,floor),(post,y-19),(x,y-19)],4)), SHADOW)
    c.put(c.mask(lambda p:p.line([(post-1,floor-5),(post-1,y-19),(x,y-19)],1)), BRONZE)
    c.put(c.mask(box(post-10,floor-8,post+10,floor)), SHADOW)
    c.put(c.mask(box(post-8,floor-8,post+8,floor-5)), BRONZE)
    c.put(c.mask(lambda p:p.poly([(x-35,y-17),(x+35,y-17),(x+35,y+17),(x,y+28),(x-35,y+17)])), BRONZE)
    c.put(c.mask(box(x-35,y-19,x+35,y-16)), BRONZE)
    c.put(c.mask(lambda p:p.poly([(x-32,y-14),(x+32,y-14),(x+32,y+14),(x,y+25),(x-32,y+14)])), SHADOW)
    c.put(c.mask(lambda p:p.line([(x-33,y-15),(x+33,y-15)],1.5)), GOLD)
    c.put(c.mask(lambda p:[p.ellipse(px,y+10,2) for px in (x-27,x+27)]), GOLD)
    emblem(c,x,y+1,color)


def wheel(c, x, y, color):
    c.put(c.mask(lambda p: p.ring(x, y, 13, 3)), color)
    c.put(c.mask(lambda p: (p.line([(x - 12, y), (x + 12, y)], 2),
                            p.line([(x, y - 12), (x, y + 12)], 2), p.ellipse(x, y, 4))), color)


def bell(c, x, y, color):
    c.put(c.mask(lambda p: p.poly([(x - 6, y - 11), (x + 6, y - 11), (x + 9, y + 6),
                                    (x + 14, y + 10), (x - 14, y + 10), (x - 9, y + 6)])), color)
    c.put(c.mask(lambda p: p.ellipse(x, y + 13, 3)), color)


def vessel(c, x, y, color):
    c.put(c.mask(box(x - 14, y - 11, x + 14, y - 8)), color)
    c.put(c.mask(lambda p: p.poly([(x - 11, y - 6), (x + 11, y - 6), (x + 7, y + 4),
                                    (x + 2, y + 7), (x + 2, y + 11), (x + 7, y + 13),
                                    (x - 7, y + 13), (x - 2, y + 11), (x - 2, y + 7), (x - 7, y + 4)])), color)


def colander(c, x, y, color):
    c.put(c.mask(box(x - 22, y - 7, x + 22, y - 4)), color)
    c.put(c.mask(lambda p: p.poly([(x - 15, y - 3), (x + 15, y - 3), (x + 10, y + 9),
                                    (x + 6, y + 12), (x - 6, y + 12), (x - 10, y + 9)])), color)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 2, 1.4) for dx in (-7, 0, 7)]), SHADOW)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 7, 1.4) for dx in (-4, 4)]), SHADOW)


def nave(c, kit):
    # Two existing piers, with pilaster fluting and moulded capitals. Batch
    # repeated courses into single masks instead of one room-sized mask per stone.
    sections=((192,624),(624,1008),(1008,1648))
    xs=(736,864)
    c.put(c.mask(lambda p:[p.rect(x-12,t,x+12,b) for t,b in sections for x in xs]), SHADOW)
    c.put(c.mask(lambda p:[p.rect(x-9,t,x+6,b) for t,b in sections for x in xs]), STONE)
    c.put(c.mask(lambda p:[p.rect(x-7,t+12,x-4,b-12) for t,b in sections for x in xs]), mix(STONE,GOLD,.27))
    c.put(c.mask(lambda p:[p.rect(x+1,t+12,x+3,b-12) for t,b in sections for x in xs]), MORTAR)
    c.put(c.mask(lambda p:[p.rect(x-12,y,x+12,y+2) for t,b in sections for x in xs for y in range(t+32,b-16,48)]), MORTAR)
    c.put(c.mask(lambda p:[p.rect(x-16,b-12,x+16,b) for t,b in sections for x in xs]), BRONZE)
    c.put(c.mask(lambda p:[p.rect(x-16,t,x+16,t+12) for t,b in sections for x in xs]), BRONZE)
    c.put(c.mask(lambda p:[p.rect(732,t,868,t+8) for t,b in sections]), STONE)
    c.put(c.mask(lambda p:[p.rect(732,t,868,t+2) for t,b in sections]), GOLD)
    c.put(c.mask(lambda p:[p.rect(x-14,b-10,x+14,b-8) for t,b in sections for x in xs]), GOLD)
    # A narrow pasta frieze on the original cross-beams, not a new walk surface.
    for top,bottom in sections:
        noodle_band(c,744,856,top+4,1.8,20,BRONZE,1.5)
    # Cloth pennants hang from the existing central beams; they are behind
    # the player and do not create a new walk surface or conceal route signs.
    for top, _ in sections[:2]:
        y = top + 8
        c.put(c.mask(lambda p: p.poly([(760,y),(840,y),(840,y+105),(800,y+126),(760,y+105)])), SHADOW)
        c.put(c.mask(lambda p: p.poly([(764,y+2),(836,y+2),(836,y+103),(800,y+121),(764,y+103)])), (104,54,61))
        c.put(c.mask(lambda p: (p.rect(764,y+2,769,y+101),p.rect(831,y+2,836,y+101),p.line([(764,y+103),(800,y+121),(836,y+103)],2))), BRONZE)
        c.put(c.mask(lambda p:p.ring(800,y+55,24,2)), BRONZE)
        c.put(c.mask(lambda p:p.poly([(782,y+57),(818,y+57),(812,y+69),(788,y+69)])), GOLD)
        for x in (789,800,811):
            c.put(c.mask(lambda p:p.line([(x,y+56),(x-3,y+48),(x+3,y+42),(x,y+36)],2)), GOLD)
        noodle_band(c,770,830,y+89,2,16,BRONZE,1.5)
    sign(c,400,90,405,192,GOLD,bell)
    sign(c,400,906,405,1008,WATER,wheel)
    sign(c,1200,90,1195,192,SILVER,colander)
    sign(c,1101,906,1096,1008,OFFERING,vessel)


PIECES = {"noodly_nave_fixtures": Piece.foreground((16, 16, 1584, 1648), nave)}
TARGETS = targets(PIECES, {"accent": GOLD})
