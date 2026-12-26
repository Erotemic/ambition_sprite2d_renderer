"""Draw the vent, signs, corks and bubble lift of the Caldera. Its rocks and
its fizz are those of the slopes (`noodle_fizzuvius_slopes_props`)."""

import math

from ._district_props import Piece, targets
from ._town_kit import box
from ._fizzuvius_detail import soda_bubbles, sign_trim

SHADE = (62, 43, 55)
ROCK = (119, 70, 81)
FACET = (158, 87, 97)
CREST = (224, 159, 120)
BRASS = (239, 177, 107)
SODA = (109, 187, 177)
FOAM = (205, 234, 198)
CORK = (176, 105, 65)


def marker(c, left, right, top, bottom, post_floor, color):
    """Draw the sign and posts without altering its text anchor."""
    for x in (right - 82, right - 20):
        c.put(c.mask(box(x,bottom,x+4,post_floor)),SHADE)
        c.put(c.mask(box(x+1,bottom,x+2,post_floor)),ROCK)
    c.put(c.mask(box(left,top,right,bottom)),SHADE)
    c.put(c.mask(box(left+4,top,right-4,top+3)),color)
    sign_trim(c,left,right,top,bottom,color)


def bubble_shaft(c, _k, t):
    """A clear column of soda in the path of the lift. Its bubbles go up."""
    c.still("column", shaft_column)
    # The column moves up by eight places in one loop, and it has the same
    # eight bubbles again and again: so the last frame meets the first.
    rng=c.rand("bubble column")
    kinds=[(rng.uniform(1584,1647),rng.uniform(2.2,6.0)) for _ in range(8)]
    bubbles=[]
    for i in range(-8,46):
        x,r=kinds[i%8]; y=814-14*i-112*t
        if 268<y<812: bubbles.append((x+2.4*math.sin(y/23),y,r*min(1,(y-262)/16)))
    soda_bubbles(c,bubbles,.7)


def shaft_column(c):
    """The soda and the two guides."""
    # Keep the original track centre and guide positions. Fizz belongs behind
    # the independently moving carrier, not in its collision geometry.
    c.put(c.mask(box(1568,480,1664,816)),SODA,.09)
    c.put(c.mask(lambda p:p.poly([(1577,815),(1584,655),(1579,506),(1591,339),(1600,256),
        (1627,256),(1620,365),(1641,520),(1632,654),(1652,815)])),SODA,.10)
    c.put(c.mask(lambda p:[p.line(pts,1.5) for pts in (
        [(1583,813),(1594,671),(1590,514),(1600,394),(1597,287)],
        [(1649,805),(1638,685),(1644,551),(1627,426),(1633,278)])]),FOAM,.25)
    for x in (1573,1659):
        c.put(c.mask(box(x-2,256,x+2,832)),SODA,.65)
        c.put(c.mask(box(x-1,263,x,832)),FOAM,.55)
        c.put(c.mask(lambda p:[p.rect(x-4,y,x+4,y+7) for y in (256,333,490,650,807)]),BRASS)
        c.put(c.mask(lambda p:[p.rect(x-3,y+4,x+3,y+6) for y in (256,333,490,650,807)]),ROCK)
    c.put(c.mask(box(1554,832,1678,840)),SHADE)
    c.put(c.mask(box(1558,833,1674,836)),BRASS)
    c.put(c.mask(box(1568,832,1664,835)),SODA)
    c.put(c.mask(lambda p:[p.rect(x,836,x+2,839) for x in range(1574,1662,9)]),ROCK)


def mint_vent(c, _k):
    """The vent that the Mint plugged, with its empty socket."""
    c.put(c.mask(lambda p: p.poly([
        (1726, 320), (1736, 266), (1761, 244), (1808, 236),
        (1854, 244), (1880, 266), (1890, 320),
    ])), ROCK)
    c.put(c.mask(lambda p: p.poly([
        (1744, 320), (1751, 275), (1772, 256), (1808, 248),
        (1843, 256), (1865, 275), (1872, 320),
    ])), SHADE)
    # Fractured candy around the empty mint socket; the chest and walk
    # line in front of it retain their authored positions.
    c.put(c.mask(lambda p:p.poly([(1730,318),(1740,268),(1764,247),(1808,239),(1799,249),(1774,259),(1754,278),(1743,318)])),FACET)
    c.put(c.mask(lambda p:p.poly([(1808,239),(1851,247),(1877,269),(1886,318),(1874,318),(1862,277),(1842,259),(1816,251)])),FACET)
    c.put(c.mask(lambda p:[p.line(pts,1.8) for pts in (
        [(1739,286),(1750,286)],[(1758,254),(1765,262)],[(1800,239),(1800,249)],
        [(1842,245),(1839,255)],[(1871,265),(1862,273)],[(1883,299),(1870,299)])]),SHADE)
    c.put(c.mask(lambda p:p.ellipse(1808,263,13,13)),ROCK)
    c.put(c.mask(lambda p:p.ellipse(1808,263,10,10)),SHADE)
    c.put(c.mask(lambda p:p.ring(1808,263,10,2)),SODA)
    c.put(c.mask(lambda p:p.line([(1800,259),(1804,255),(1809,254)],1.4)),FOAM,.8)


def cork(c, kit):
    """A natural cork platform with bound edges and visible cork pores."""
    outline=[(8,12),(104,12),(102,25),(92,34),(19,34),(10,25)]
    c.put(c.mask(lambda p:p.poly(outline)),SHADE)
    c.put(c.mask(lambda p:p.poly([(9,13),(103,13),(100,24),(91,31),(20,31),(12,24)])),CORK)
    c.put(c.mask(lambda p:p.poly([(12,16),(100,16),(98,23),(92,26),(20,26),(14,23)])),(198,133,85))
    # Distinct natural cork pores and lenticels, not a grid of repeated dots.
    rng=c.rand("cork pores")
    pores=[(rng.uniform(13,99),rng.uniform(17,25),rng.uniform(.6,1.65),rng.uniform(.4,1.0)) for _ in range(46)]
    c.put(c.mask(lambda p:[p.ellipse(x,y,w,h) for x,y,w,h in pores]),SHADE,.58)
    c.put(c.mask(lambda p:[p.ellipse(x,y+1,w*.7,h*.55) for x,y,w,h in pores]),CREST,.45)
    c.put(c.mask(box(8,12,104,15)),CREST)
    c.put(c.mask(lambda p:p.line([(20,30),(92,30)],1.3)),(126,74,56))
    for x in (22,88):
        c.put(c.mask(box(x-1,12,x+4,30)),SHADE)
        c.put(c.mask(box(x,12,x+3,29)),BRASS)
        c.put(c.mask(box(x,13,x+1,27)),(255,211,150))
        c.put(c.mask(box(x,27,x+3,29)),(138,90,65))


def bubble_car(c, kit):
    """The separate lift deck, with a recessed soda collector underneath."""
    c.put(c.mask(box(8,12,104,22)),SHADE)
    c.put(c.mask(box(8,12,104,15)),BRASS)
    c.put(c.mask(box(15,15,97,18)),SODA)
    c.put(c.mask(lambda p:[p.rect(x,18,x+2,20) for x in range(16,97,9)]),ROCK)
    c.put(c.mask(lambda p:p.poly([(12,21),(100,21),(87,31),(68,38),(44,38),(25,31)])),SHADE)
    c.put(c.mask(lambda p:p.poly([(15,22),(97,22),(85,30),(67,35),(45,35),(27,30)])),ROCK)
    c.put(c.mask(lambda p:p.poly([(23,23),(89,23),(82,28),(65,33),(47,33),(30,28)])),FACET)
    for x in (28,56,84):
        c.put(c.mask(lambda p:p.ellipse(x,25,5,4.5)),SHADE)
        c.put(c.mask(lambda p:p.ellipse(x,25,3.8,3.2)),SODA)
        c.put(c.mask(lambda p:p.ring(x,25,3.6,1.1)),FOAM)
        c.put(c.mask(lambda p:p.ellipse(x-1,24,.85,.6)),FOAM)
    c.put(c.mask(lambda p:p.line([(44,35),(68,35)],1.5)),BRASS)


PIECES = {
    "noodle_bubble_lift_shaft": Piece((1550, 252, 1682, 844), bubble_shaft, px=2.0, frames=16, frame_ms=90),
    "noodle_mint_vent": Piece.foreground((1722, 232, 1894, 320), mint_vent),
    "noodle_caldera_lake_sign": Piece.foreground((100, 722, 380, 832), lambda c, k: marker(c, 104, 376, 726, 756, 832, BRASS)),
    "noodle_caldera_lift_sign": Piece.foreground((1510, 704, 1890, 832), lambda c, k: marker(c, 1514, 1886, 708, 738, 832, SODA)),
    "noodle_caldera_mint_sign": Piece.foreground((1624, 179, 1896, 320), lambda c, k: marker(c, 1628, 1892, 183, 235, 320, BRASS)),
    "noodle_caldera_cork": Piece((0, 0, 112, 44), cork, px=2.0),
    "noodle_caldera_bubble_car": Piece((0, 0, 112, 44), bubble_car, px=2.0),
}
TARGETS = targets(PIECES, {"accent": BRASS})
