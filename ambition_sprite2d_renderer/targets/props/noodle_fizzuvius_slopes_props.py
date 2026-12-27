"""Draw the rock candy, the soda banks and the signs of the Slopes and the
Caldera of Fizzuvius. The two rooms place the same rocks."""

import math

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
FOAM = (205, 234, 198)


def outcrop(c, left, right, top, depth):
    """Draw rock candy below the original walk line."""
    span = right - left
    outline = [(left, top), (right, top), (right - 7, top + 14),
               (left + span * 0.72, top + depth * 0.73),
               (left + span * 0.31, top + depth), (left + 15, top + 19)]
    candy_rock(c, outline, left, right, top, depth, CREST)


def slope_step(c, _k):
    outcrop(c, 0, 96, 0, 27)


def rock(width, depth, seed):
    """A shelf of rock candy. `seed` moves the drawing on its canvas, and
    with that the crystals, which grow from their place."""
    left, top = 0, seed * 8
    return Piece((left, top, width, top + depth + 2), lambda c, k: outcrop(c, left, width, top, depth), px=2.0)


def bank(c, _k):
    """The crystallized stone at the edge of a soda channel."""
    c.put(c.mask(box(0, 0, 14, 28)), SHADE)
    c.put(c.mask(lambda p: p.poly([(2, 4), (12, 4), (12, 24), (3, 26)])), ROCK)
    c.put(c.mask(lambda p: p.line([(3, 7), (10, 11), (4, 24)], 2)), FACET)
    c.put(c.mask(lambda p: p.poly([(8, 19), (10.5, 13), (12, 19), (10.5, 23)])), CREST, .8)
    c.put(c.mask(box(0, 0, 14, 3)), CREST)


def fizz(c, _k, t):
    """The fizz of one length of soda. Its surface is y = 28."""
    c.put(c.mask(box(0, 28, 128, 31)), TUBE)
    c.put(c.mask(lambda p: [p.line([(x + 1.6 * math.sin(math.tau * t + x), 28.5), (x + w + 1.6 * math.sin(math.tau * t + x), 28.5)], 1.3) for x, w in
                            ((2, 9), (18, 14), (39, 6), (52, 11), (70, 15), (92, 7), (106, 12))]), FOAM, .9)
    # Each bubble grows at the surface, goes up and bursts.
    bubbles = []
    for n, x in enumerate(range(6, 124, 11)):
        u = (t + n * .37) % 1
        if u < .86:
            bubbles.append((x + 1.8 * math.sin(math.tau * u + n), 27 - 22 * u, (1.5 + n % 4 * .7) * min(1, .4 + u * 2.4)))
    soda_bubbles(c, bubbles)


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


def ledge_sign(c, _k):
    """The long board over the thermos ledge."""
    for x in (1034, 1170):
        c.put(c.mask(box(x, 465, x + 4, 576)), SHADE)
        c.put(c.mask(box(x + 1, 475, x + 2, 576)), WOOD)
    signboard(c, 842, 1366, 445)


PIECES = {
    # The shelves, by width. The rooms turn some round, so that a row of the
    # same width does not repeat one rock.
    "noodle_candy_rock_224": rock(224, 75, 0),
    "noodle_candy_rock_160_a": rock(160, 56, 1),
    "noodle_candy_rock_160_b": rock(160, 45, 2),
    "noodle_candy_rock_160_c": rock(160, 36, 3),
    "noodle_candy_rock_144": rock(144, 45, 4),
    "noodle_candy_rock_128": rock(128, 31, 5),
    "noodle_candy_rock_64": rock(64, 74, 6),
    "noodle_soda_bank": Piece((0, 0, 14, 28), bank, px=2.5),
    "noodle_soda_fizz": Piece((0, 0, 128, 32), fizz, px=2.0, frames=16, frame_ms=90, body=(0, 4, 128, 31)),
    "noodle_slopes_trail_sign": Piece.foreground((336, 1056, 568, 1152), lambda c, k: signboard(c, 340, 564, 1061, 1152)),
    "noodle_slopes_ledge_sign": Piece.foreground((838, 440, 1370, 576), ledge_sign),
    "noodle_rim_arch": Piece.foreground((1836, 220, 1904, 320), lambda c, k: exit_frame(c, 320, BRASS)),
    "noodle_tube_arch": Piece.foreground((1836, 220, 1904, 320), lambda c, k: exit_frame(c, 320, TUBE)),
    "noodle_fizzuvius_slope_step": Piece((0, 0, 96, 32), slope_step, px=1.25),
}
TARGETS = targets(PIECES, {"accent": BRASS})
