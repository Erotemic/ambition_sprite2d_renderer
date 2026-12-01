"""Draw the rock-candy outcrops and trail fixtures of the Fizzuvius Slopes."""

from ._district_props import Piece, targets
from ._town_kit import box
from ._fizzuvius_detail import candy_rock, soda_bubbles, sign_trim

SHADE = (62, 43, 55)
ROCK = (119, 70, 81)
FACET = (152, 84, 89)
CREST = (214, 148, 112)
WOOD = (111, 75, 61)
BRASS = (238, 179, 106)
TUBE = (115, 189, 183)


def outcrop(c, left, right, top, depth):
    """Draw rock candy below the original walk line."""
    span = right - left
    outline = [(left, top), (right, top), (right - 7, top + 14),
               (left + span * 0.72, top + depth * 0.73),
               (left + span * 0.31, top + depth), (left + 15, top + 19)]
    candy_rock(c, outline, left, right, top, depth, CREST)


def ladder(c):
    """Show the rungs from the dry shelf to the first landing."""
    for x in (802, 840):
        c.put(c.mask(box(x, 672, x + 5, 1088)), SHADE)
        c.put(c.mask(box(x + 1, 672, x + 4, 1088)), WOOD)
    for y in range(679, 1081, 16):
        c.put(c.mask(box(804, y, 843, y + 5)), SHADE)
        c.put(c.mask(box(804, y, 843, y + 2)), BRASS)


def channel(c, left, right, west, east):
    """Crystallized banks and fizz at the original soda surface."""
    for x0, x1, y, h in ((left-14,left,west,19),(right,right+14,east,28)):
        c.put(c.mask(box(x0,y,x1,y+h)), SHADE)
        c.put(c.mask(lambda p:p.poly([(x0+2,y+4),(x1-2,y+4),(x1-2,y+h-4),(x0+3,y+h-2)])), ROCK)
        c.put(c.mask(lambda p:p.line([(x0+3,y+7),(x1-4,y+11),(x0+4,y+h-4)],2)), FACET)
        c.put(c.mask(box(x0,y,x1,y+3)), CREST)
    c.put(c.mask(box(left,west+15,right,west+18)), TUBE)
    c.put(c.mask(lambda p:[p.line([(x,west+15),(min(x+9,right-1),west+15)],1.2) for x in range(left+4,right-4,15)]),(205,234,198),.85)
    bubbles=[(x,west+8-(i*7)%18,2.2+(i%3)*1.15) for i,x in enumerate(range(left+10,right-9,14))]
    soda_bubbles(c,bubbles)


def signboard(c, left, right, top, post_floor=None):
    """Frame the map-supplied sign text; retain the existing anchor."""
    if post_floor is not None:
        for x in (left + 16, right - 20):
            c.put(c.mask(box(x, top, x + 4, post_floor)), SHADE)
            c.put(c.mask(box(x+1,top+30,x+2,post_floor)),WOOD)
    c.put(c.mask(box(left, top, right, top + 30)), SHADE)
    c.put(c.mask(box(left + 4, top, right - 4, top + 2)), BRASS)
    sign_trim(c,left,right,top,top+30,BRASS)


def exit_frame(c, floor, color):
    """Mark the wall opening on the Caldera side of the room."""
    outline=[(1840,floor),(1848,floor-54),(1877,floor-94),(1904,floor-96),
             (1904,floor-81),(1883,floor-76),(1861,floor-47),(1853,floor)]
    c.put(c.mask(lambda p:p.poly(outline)),SHADE)
    c.put(c.mask(lambda p:p.poly([(1843,floor-2),(1851,floor-54),(1878,floor-91),
        (1904,floor-93),(1904,floor-85),(1881,floor-81),(1858,floor-49),(1850,floor-2)])),ROCK)
    c.put(c.mask(lambda p:[p.line(pts,1.8) for pts in (
        [(1848,floor-28),(1855,floor-26)],[(1856,floor-63),(1863,floor-58)],
        [(1876,floor-88),(1881,floor-81)])]),SHADE)
    c.put(c.mask(lambda p:p.line([(1853,floor-4),(1865,floor-50),(1884,floor-77),(1903,floor-82)],3)),color)


def slopes(c, kit):
    channel(c, 576, 704, 1152, 1088)
    channel(c, 1216, 1344, 1024, 960)
    ladder(c)
    for left, right, top, depth in (
        (768, 912, 704, 45), (912, 1040, 640, 29),
        (1600, 1760, 768, 47), (1408, 1568, 704, 38), (1216, 1376, 640, 44),
        (1024, 1184, 576, 48), (1216, 1376, 512, 40), (1408, 1568, 448, 31),
        (1600, 1760, 384, 43),
    ):
        outcrop(c, left, right, top, depth)
    signboard(c, 340, 564, 1061, 1152)
    for x in (1034, 1170):
        c.put(c.mask(box(x, 465, x + 4, 576)), SHADE)
    signboard(c, 842, 1366, 445)
    exit_frame(c, 320, BRASS)
    exit_frame(c, 832, TUBE)


PIECES = {"noodle_fizzuvius_slopes_fixtures": Piece((336, 208, 1904, 1184), slopes, px=1.25)}
TARGETS = targets(PIECES, {"accent": BRASS})
