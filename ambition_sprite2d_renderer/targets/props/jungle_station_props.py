"""The ranger station inside (`primeval_ranger_station`, the jungle
dimension): the trail ranger's hut at the trailhead, from within.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/primeval/tar_pits.py` (`ranger_station`):
the floor (y 448), the ceiling (to y 32), the door out (x 40).

- `ranger_station_room`: plank walls under a thatch; the door out; a
  map of the trails above and below the ridge; the radio on
  its desk, its microphone and a lamp; specimen shelves (jars of ferns, of
  eggs, and of small things, very annoyed); a cot; the
  lost-property box (one boot, a monocle, an umbrella); a coat peg.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .castle_godwin import lettering
from .primeval_props import LEAF_LIGHT, PAL

W, FLOOR, CEIL = 1024, 448, 32
WOOD = (128, 92, 58)
WOOD_DARK = (82, 58, 38)
WOOD_LIGHT = (170, 130, 84)
THATCH = (176, 150, 84)
PAPER = (232, 222, 190)
GLASS = (200, 226, 220)
INK = (60, 50, 40)


def trail_map(c):
    """Show the known paths from the station. Omit hidden passages."""
    c.put(c.mask(box(326, 75, 670, 242)), WOOD_DARK)
    c.put(c.mask(box(330, 79, 666, 238)), PAPER)
    c.put(c.mask(lambda p: [
        p.ellipse(x, y, 1.8) for x in (335, 661) for y in (84, 233)
    ]), WOOD)
    trailhead, run, rookery, ridge = (370, 160), (420, 160), (495, 160), (569, 160)
    treetops, canopy, mountain = (457, 119), (569, 119), (633, 119)
    fossil_beds, tar_pits = (513, 213), (624, 213)
    lower_ink = (143, 80, 31)
    upper_ink = (44, 104, 86)
    trail_ink = (135, 50, 38)
    c.put(c.mask(lambda p: p.line([trailhead, run, rookery, ridge], 2.4)), trail_ink)
    c.put(c.mask(lambda p: (
        p.line([run, (420, 119), treetops, (495, 119), rookery], 2.4),
        p.line([ridge, canopy, mountain], 2.4),
    )), upper_ink)
    c.put(c.mask(lambda p: p.line([ridge, fossil_beds, tar_pits, ridge], 2.4)), lower_ink)
    c.put(c.mask(lambda p: p.ring(*trailhead, 8, 1.5)), trail_ink)
    stops = (
        (trailhead, "TRAILHEAD", (370, 138), trail_ink),
        (run, "RUN", (420, 171), trail_ink),
        (rookery, "ROOKERY", (495, 171), trail_ink),
        (ridge, "RIDGE", (606, 153), trail_ink),
        (treetops, "TREETOPS", (457, 104), upper_ink),
        (canopy, "CANOPY", (569, 104), upper_ink),
        (mountain, "MOUNTAIN", (633, 104), upper_ink),
        (fossil_beds, "FOSSIL BEDS", (513, 221), lower_ink),
        (tar_pits, "TAR PITS", (624, 221), lower_ink),
    )
    for (x, y), name, label, colour in stops:
        c.put(c.mask(lambda p: p.ellipse(x, y, 3.8)), colour)
        lettering(c, name, *label, 9, INK)


def room(c, k):
    wall = c.mask(box(16, CEIL, W - 16, FLOOR))
    c.put(wall, WOOD)
    c.tone(wall * (c.noise("station_planks", 35, 10, 3) - .5), .20)
    c.put(wall * c.mask(lambda p: [p.rect(16, y, W - 16, y + 1.2) for y in range(CEIL + 20, FLOOR, 22)]), WOOD_DARK)
    c.put(wall * c.mask(lambda p: [p.rect(16, y + 1.2, W - 16, y + 2.3) for y in range(CEIL + 20, FLOOR, 22)]), WOOD_LIGHT, .7)
    joints = [(x, y) for j, y in enumerate(range(CEIL + 20, FLOOR - 22, 22)) for x in range(110 + (j % 3) * 70, W - 25, 244)]
    c.put(wall * c.mask(lambda p: [p.rect(x, y, x + 1.2, y + 22) for x, y in joints]), WOOD_DARK, .85)
    c.put(wall * c.mask(lambda p: [p.ellipse(x + dx, y + dy, .9) for x, y in joints for dx in (-3, 4) for dy in (5, 18)]), (77, 58, 41), .8)
    c.put(c.mask(lambda p: [p.rect(x, CEIL, x + 13, FLOOR) for x in (16, 340, 680, W - 29)]), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x + 1, CEIL, x + 4, FLOOR) for x in (16, 340, 680, W - 29)]), WOOD_LIGHT, .65)
    thatch = c.mask(box(16, CEIL, W - 16, CEIL + 26))
    c.put(thatch, THATCH)
    c.put(thatch * c.mask(lambda p: [p.line([(x, CEIL), (x + 6, CEIL + 26)], 1.4) for x in range(16, W, 4)]), scale(THATCH, .72))
    c.put(c.mask(box(16, CEIL + 23, W - 16, CEIL + 29)), WOOD_DARK)
    c.put(c.mask(box(34, FLOOR - 104, 94, FLOOR)), WOOD_DARK)
    c.put(c.mask(box(40, FLOOR - 96, 88, FLOOR)), (71, 49, 32))


def map_board(c, _k):
    trail_map(c)
    c.put(c.mask(lambda p: (p.rect(326, 75, 670, 77), p.rect(326, 75, 328, 242))), WOOD_LIGHT)


def radio_table(c, _k):
    g = FLOOR
    # Radio desk: a heavy cabinet with a tuning dial, speaker grille and corded mic.
    g = FLOOR
    c.put(c.mask(lambda p: (p.rect(700, g - 44, 880, g - 36), p.rect(705, g - 36, 714, g), p.rect(866, g - 36, 875, g), p.rect(714, g - 36, 866, g - 25), p.rect(713, g - 12, 867, g - 7))), WOOD_DARK)
    c.put(c.mask(box(715, g - 35, 864, g - 26)), WOOD)
    c.put(c.mask(lambda p: p.ring(790, g - 30, 2.2, 1.2)), (206, 161, 74))
    c.put(c.mask(box(700, g - 44, 880, g - 42)), WOOD_LIGHT)


def radio(c, _k):
    g = FLOOR
    c.put(c.mask(box(720, g - 96, 810, g - 44)), (43, 49, 45))
    c.put(c.mask(box(723, g - 93, 807, g - 47)), (87, 98, 84))
    c.put(c.mask(box(727, g - 90, 803, g - 77)), (36, 46, 39))
    c.put(c.mask(box(731, g - 87, 799, g - 80)), (161, 194, 132))
    c.put(c.mask(lambda p: [p.rect(x, g - 86, x + .8, g - 81) for x in range(734, 799, 5)]), (42, 68, 40))
    c.put(c.mask(lambda p: p.rect(769, g - 88, 771, g - 79)), (191, 74, 46))
    c.put(c.mask(box(728, g - 72, 758, g - 52)), (44, 52, 44))
    c.put(c.mask(lambda p: [p.rect(731, y, 755, y + 1.5) for y in range(g - 69, g - 53, 3)]), (113, 123, 104))
    for x, rad in ((771, 6), (790, 7)):
        c.put(c.mask(lambda p: p.ellipse(x, g - 62, rad + 1)), (41, 45, 41))
        c.put(c.mask(lambda p: p.ellipse(x, g - 62, rad)), (143, 147, 129))
        c.put(c.mask(lambda p: p.line([(x, g - 62), (x - rad * .6, g - 62 - rad * .6)], 1.4)), INK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.2) for x in (725, 805) for y in (g - 94, g - 49)]), (205, 191, 150))
    c.put(c.mask(lambda p: (p.rect(800, g - 106, 805, g - 96), p.line([(802, g - 104), (802, g - 150)], 1.8), p.ellipse(802, g - 152, 2.4))), (145, 151, 146))
    cord = [(809 + t * 26, g - 45 - 2 * math.sin(t * math.tau * 5)) for t in [i / 40 for i in range(41)]]
    c.put(c.mask(lambda p: p.line(cord, 1.2)), INK)
    c.put(c.mask(lambda p: (p.ellipse(835, g - 45, 8, 1.5), p.line([(835, g - 45), (838, g - 64)], 2.5), p.ellipse(840, g - 68, 5, 7))), (45, 47, 42))
    c.put(c.mask(lambda p: [p.rect(837, y, 843, y + .9) for y in range(g - 72, g - 63, 3)]), (128, 134, 120))


def desk_lamp(c, _k):
    g = FLOOR
    c.put(c.mask(lambda p: (p.ellipse(862, g - 45, 10, 2.4), p.line([(862, g - 45), (852, g - 76)], 3), p.poly([(841, g - 76), (867, g - 76), (858, g - 89), (850, g - 89)]))), (55, 91, 62))
    c.put(c.mask(box(842, g - 77, 866, g - 75)), (145, 171, 115))
    c.light(c.mask(lambda p: p.ellipse(854, g - 60, 40, 24), blur=10), (255, 230, 160), .3)


def specimen_shelves(c, _k):
    # Wall brackets support the two shelves.
    for y in (150, 210):
        c.put(c.mask(lambda p: (p.rect(116, y, 302, y + 7), [p.poly([(x, y + 7), (x + 16, y + 7), (x, y + 21)]) for x in (122, 280)])), WOOD_DARK)
        c.put(c.mask(box(116, y, 302, y + 1.6)), WOOD_LIGHT)


def specimen_jar(what):
    def draw(c, _k):
        x, y = 2, 34
        jar = c.mask(lambda p: p.poly([(x + 2, y - 2), (x, y - 7), (x, y - 24), (x + 3, y - 30), (x + 17, y - 30), (x + 20, y - 24), (x + 20, y - 7), (x + 18, y - 2)]))
        c.put(jar, (103, 124, 102))
        c.put(jar * c.mask(box(x, y - 23, x + 20, y)), (163, 193, 162), .82)
        if what == 0:
            c.put(jar * c.mask(lambda p: p.line([(x + 10, y - 3), (x + 10, y - 25)], 1.1)), (61, 107, 42))
            c.put(jar * c.mask(lambda p: [p.poly([(x + 10, yy), (x + 10 + dx * 7, yy - 4), (x + 10 + dx * 4, yy - 5)]) for yy in range(y - 7, y - 23, -5) for dx in (-1, 1)]), LEAF_LIGHT)
        elif what == 1:
            c.put(jar * c.mask(lambda p: p.ellipse(x + 10, y - 11, 6.7, 9)), (226, 214, 182))
            c.put(jar * c.mask(lambda p: [p.ellipse(x + dx, y - dy, 1.1) for dx, dy in ((8, 8), (12, 13), (6, 15), (11, 5))]), (142, 125, 88))
        else:
            # The bones of a small lizard, wired in a curve.
            bone = (226, 218, 190)
            spine = [(x + 3, y - 4), (x + 6, y - 6), (x + 11, y - 8), (x + 14, y - 13), (x + 13, y - 18)]
            c.put(jar * c.mask(lambda p: [p.line(spine, 1.5), *(p.line([(a - 2.6, b + 2), (a, b), (a + 2.8, b + 1.6)], .8) for a, b in ((8, -7), (10.5, -8), (12.5, -10), (13.6, -12.5)) for a, b in ((x + a, y + b),))]), bone)
            c.put(jar * c.mask(lambda p: p.poly([(x + 11, y - 17), (x + 15, y - 17), (x + 14, y - 21), (x + 7, y - 20), (x + 7, y - 18.4)])), bone)
            c.put(jar * c.mask(lambda p: p.ellipse(x + 12, y - 19, .9)), (92, 100, 82))
        c.put(jar * c.mask(box(x + 2, y - 26, x + 3.5, y - 6)), GLASS, .75)
        c.put(c.mask(box(x - 1, y - 33, x + 21, y - 29)), (114, 108, 87))
        c.put(c.mask(lambda p: [p.rect(xx, y - 32, xx + .7, y - 29) for xx in range(x, x + 21, 3)]), (166, 157, 119))

    return draw


def cot(c, _k):
    g = FLOOR
    # Cot, mattress and folded field blanket.
    c.put(c.mask(lambda p: (p.rect(120, g - 30, 300, g - 22), [p.line([(x, g - 22), (x + 8, g)], 4) for x in (126, 284)], p.rect(136, g - 11, 285, g - 7))), WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([(124, g - 31), (126, g - 38), (293, g - 38), (296, g - 31)])), (156, 161, 132))
    c.put(c.mask(lambda p: p.ellipse(140, g - 38, 14, 6)), (220, 214, 200))
    c.put(c.mask(lambda p: p.poly([(212, g - 39), (292, g - 39), (296, g - 28), (290, g - 15), (219, g - 15), (212, g - 28)])), (95, 122, 81))
    c.put(c.mask(lambda p: [p.line([(x, g - 37), (x + 5, g - 17)], 1) for x in range(220, 292, 12)]), (133, 151, 105))


def lost_property(c, _k):
    g = FLOOR
    # Lost property: separate objects shown emerging from the existing box.
    c.put(c.mask(box(920, g - 40, 990, g)), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, g - 40, x + 1, g) for x in (935, 953, 970)]), WOOD_DARK)
    c.put(c.mask(lambda p: (p.rect(920, g - 40, 990, g - 34), p.rect(920, g - 6, 990, g), p.rect(920, g - 40, 925, g), p.rect(985, g - 40, 990, g))), WOOD)
    c.put(c.mask(box(926, g - 32, 984, g - 28)), INK)
    c.put(c.mask(lambda p: p.poly([(930, g - 40), (928, g - 46), (935, g - 50), (936, g - 60), (948, g - 60), (946, g - 48), (956, g - 46), (958, g - 41)])), (61, 41, 31))
    c.put(c.mask(lambda p: p.line([(937, g - 58), (946, g - 58)], 1.7)), WOOD_LIGHT)
    c.put(c.mask(lambda p: (p.ring(962, g - 50, 5, 1.2), p.line([(967, g - 50), (972, g - 40)], .8))), (200, 180, 100))
    c.put(c.mask(lambda p: (p.line([(978, g - 40), (996, g - 90)], 1.6), p.poly([(984, g - 92), (992, g - 101), (996, g - 104), (1002, g - 101), (1008, g - 92)]))), (60, 60, 120))
    c.put(c.mask(lambda p: p.line([(996, g - 103), (996, g - 93)], 1)), (120, 128, 169))


def coat_peg(c, _k):
    # The coat peg, hat band and glass lantern.
    c.put(c.mask(box(110, 260, 160, 266)), WOOD_DARK)
    c.put(c.mask(lambda p: (p.ellipse(124, 268, 16, 4), p.ellipse(124, 262, 9, 7))), (140, 120, 80))
    c.put(c.mask(box(115, 264, 133, 267)), WOOD_DARK)
    c.put(c.mask(lambda p: (p.line([(150, 264), (150, 276)], 1.4), p.rect(144, 276, 156, 292))), (125, 86, 43))
    c.put(c.mask(box(146, 279, 154, 289)), (230, 195, 113))
    c.put(c.mask(lambda p: (p.rect(144, 276, 156, 279), p.rect(144, 289, 156, 292), p.rect(149, 279, 151, 289))), (153, 118, 59))


PIECES: Dict[str, Piece] = {
    "ranger_station_map": Piece((324, 73, 673, 245), map_board),
    "ranger_station_radio_table": Piece((697, 401, 884, 449), radio_table),
    "ranger_station_radio": Piece((717, 289, 847, 406), radio),
    "ranger_station_lamp": Piece((812, 349, 890, 409), desk_lamp),
    "ranger_station_shelves": Piece((113, 148, 305, 234), specimen_shelves),
    "ranger_station_fern_jar": Piece((0, 0, 24, 36), specimen_jar(0)),
    "ranger_station_egg_jar": Piece((0, 0, 24, 36), specimen_jar(1)),
    "ranger_station_lizard_jar": Piece((0, 0, 24, 36), specimen_jar(2)),
    # The frame ends at the feet, so the cot stands on the floor of its box.
    "ranger_station_cot": Piece((117, 400, 304, FLOOR), cot, contacts=(
        ("approach", (210, FLOOR)), ("pillow", (144, FLOOR - 41)), ("foot", (289, FLOOR - 37)),
    )),
    "ranger_station_lost_property": Piece((917, 341, 1010, 449), lost_property),
    "ranger_station_coat_peg": Piece((106, 251, 163, 295), coat_peg),
    "ranger_station_room": Piece((16, CEIL, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
