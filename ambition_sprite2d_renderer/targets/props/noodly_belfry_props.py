"""Draw the bells, seal plates, and hazard rails of the Noodly Belfry."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box, mix

TIMBER = (68, 46, 47)
BRONZE = (171, 108, 57)
GOLD = (235, 179, 96)
IRON = (68, 64, 77)
STEEL = (148, 135, 124)
CREAM = (248, 221, 177)


def plaque(c, x, y, number):
    """Draw the mark that identifies a bell and its seal."""
    c.put(c.mask(box(x - 15, y - 11, x + 15, y + 11)), TIMBER)
    c.put(c.mask(box(x - 12, y - 8, x + 12, y + 8)), BRONZE)
    marks = [x + 6 * (i - (number - 1) / 2) for i in range(number)]
    c.put(c.mask(lambda p: [p.rect(mark - 1, y - 5, mark + 1, y + 5) for mark in marks]), CREAM)


def bell(c, x, y, lever_x, floor, number):
    """Cast bronze bell, supported yoke and pulley to the existing lever."""
    c.put(c.mask(lambda p:p.line([(x+21,y-12),(lever_x,y-12),(lever_x,floor-24)],3)),TIMBER)
    c.put(c.mask(lambda p:p.line([(x+21,y-13),(lever_x,y-13),(lever_x,floor-24)],1.4)),STEEL,.8)
    c.put(c.mask(box(x-37,y-22,x+37,y-12)),TIMBER)
    c.put(c.mask(box(x-37,y-22,x+37,y-19)),STEEL)
    c.put(c.mask(lambda p:[p.rect(xx-3,y-22,xx+3,y-12) for xx in (x-31,x+31)]),IRON)
    c.put(c.mask(lambda p:[p.ellipse(xx,y-17,2) for xx in (x-31,x+31)]),STEEL)
    c.put(c.mask(lambda p:p.ellipse(lever_x+6.5,y-12,7)),IRON)
    c.put(c.mask(lambda p:p.ring(lever_x+6.5,y-12,5,2)),STEEL)
    c.put(c.mask(lambda p:p.ellipse(lever_x+6.5,y-12,1.6)),GOLD)
    c.put(c.mask(box(x-13,y-12,x+13,y+2)),IRON)
    c.put(c.mask(box(x-10,y-10,x+10,y-6)),STEEL)
    c.put(c.mask(lambda p:p.ellipse(x,y+1,12,7)),TIMBER)
    # Curved casting shoulders, waist and flared sound bow.
    right=[(x+8,y),(x+14,y+2),(x+18,y+8),(x+20,y+18),(x+22,y+27),(x+26,y+35),(x+32,y+42),(x+32,y+46)]
    outline=right+[(2*x-xx,yy) for xx,yy in reversed(right)]
    shell=c.mask(lambda p:p.poly(outline))
    c.put(shell,TIMBER)
    inner=c.mask(lambda p:p.poly([(x+(xx-x)*.93,yy+1 if yy<y+20 else yy-1) for xx,yy in outline]))
    c.put(inner,BRONZE)
    c.put(inner*c.mask(lambda p:p.ellipse(x-13,y+18,11,27)),GOLD,.7)
    c.put(inner*c.mask(lambda p:p.ellipse(x+18,y+23,9,24)),TIMBER,.25)
    c.put(c.mask(box(x-25,y+34,x+25,y+37)),GOLD,.7)
    c.put(c.mask(lambda p:p.ellipse(x,y+46,31,5)),TIMBER)
    c.put(c.mask(lambda p:p.ellipse(x,y+48,6,7)),BRONZE)
    c.put(c.mask(lambda p:p.ellipse(x-1.8,y+46,2,3)),GOLD)
    c.put(c.mask(box(x-32,y+41,x+32,y+44)),GOLD)
    plaque(c,x,y+21,number)


def hazard_rails(c):
    """Mark the full travel of each moving hazard."""
    for x in (840, 930, 1010):
        c.put(c.mask(box(x - 7, 660, x + 7, 790)), TIMBER, 0.85)
        c.put(c.mask(box(x - 3, 665, x + 3, 788)), IRON)
        for y in (660, 790):
            c.put(c.mask(box(x - 15, y - 3, x + 15, y + 3)), IRON)
            c.put(c.mask(lambda p: [p.ellipse(px, y, 2) for px in (x - 11, x + 11)]), STEEL)
    c.put(c.mask(lambda p:[p.rect(x-6,664,x-3,786) for x in (840,930,1010)]),STEEL,.85)
    c.put(c.mask(lambda p:[p.rect(x+3,664,x+6,786) for x in (840,930,1010)]),STEEL,.55)
    c.put(c.mask(lambda p:[p.rect(x-16,y-4,x+16,y+4) for x in (840,930,1010) for y in (660,790)]),IRON)
    c.put(c.mask(lambda p:[p.ellipse(xx,y,2.5) for x in (840,930,1010) for xx in (x-11,x+11) for y in (660,790)]),STEEL)


def belfry(c, k):
    bell(c, 168, 1137, 102, 1216, 1)
    bell(c, 1080, 706, 1092, 800, 2)
    bell(c, 168, 401, 102, 480, 3)
    hazard_rails(c)
    for number, x in enumerate((736, 832, 928), start=1):
        plaque(c, x, 247, number)

    for x, low, high in ((640, 1376, 688), (528, 816, 224)):
        c.put(c.mask(box(x - 22, high - 8, x + 22, high + 5)), TIMBER)
        c.put(c.mask(box(x - 22, low - 7, x + 22, low)), TIMBER)
        c.put(c.mask(lambda p: [p.ellipse(px, high - 3, 2) for px in (x - 18, x + 18)]), STEEL)
    c.put(c.mask(box(432, 816, 656, 821)), mix(GOLD, TIMBER, 0.26))
    c.put(c.mask(box(432, 821, 656, 831)), TIMBER)
    # Existing lift stop plates and gallery lip; no baked-in ladder or shaft.
    c.put(c.mask(lambda p:[p.rect(x-21,yy,x+21,yy+2) for x,low,high in ((640,1376,688),(528,816,224)) for yy in (high-8,low-7)]),BRONZE)
    c.put(c.mask(lambda p:[p.ellipse(xx,yy,1.8) for x,low,high in ((640,1376,688),(528,816,224)) for xx in (x-17,x+17) for yy in (high-2,low-3)]),STEEL)
    c.put(c.mask(box(432,827,656,831)),IRON)
    c.put(c.mask(lambda p:[p.ellipse(x,824,1.8) for x in range(442,650,19)]),GOLD)


PIECES = {"noodly_belfry_fixtures": Piece.foreground((64, 208, 1120, 1376), belfry)}
TARGETS = targets(PIECES, {"accent": CREAM})
