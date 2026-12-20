"""The charging station, Garrett's desk and Scout's assembly drawing."""

import math

from ._district_props import Piece
from ._town_kit import box

INK = (46, 33, 32)
WOOD = (133, 73, 43)
EDGE = (214, 144, 78)
BRASS = (210, 145, 68)
LIGHT = (255, 219, 133)
PAPER = (239, 218, 170)
IRON = (48, 53, 62)
ENAMEL = (58, 89, 86)
GLOW = (123, 246, 210)


class Paint:
    def __init__(self, canvas):
        self.c = canvas

    def rect(self, x, y, right, bottom, colour):
        self.c.put(self.c.mask(box(x, y, right, bottom)), colour)

    def line(self, points, width, colour):
        self.c.put(self.c.mask(lambda pen: pen.line(points, width)), colour)

    def oval(self, x, y, rx, ry, colour):
        self.c.put(self.c.mask(lambda pen: pen.ellipse(x, y, rx, ry)), colour)

    def shape(self, points, colour):
        self.c.put(self.c.mask(lambda pen: pen.poly(points)), colour)

    def stud(self, x, y):
        self.oval(x, y, 1.6, 1.6, INK)
        self.oval(x, y - .35, 1, 1, BRASS)
        self.oval(x - .3, y - .7, .5, .5, LIGHT)


def station(c, _k):
    """Leave the left coil and the right handle to the active devices."""
    p = Paint(c)
    # Insulated lead from the charge cradle to the field coil.
    cable = [(23, 65), (26, 79), (32, 86), (50, 89), (62, 85), (70, 75)]
    p.line(cable, 5, INK)
    p.line([(x, y - .8) for x, y in cable], 1, WOOD)
    for x in (54, 98, 136, 158):
        p.rect(x, 83, x + 9, 96, INK)
        p.rect(x, 86, x + 8, 92, IRON)
    p.rect(47, 16, 172, 87, INK)
    p.rect(49, 18, 170, 84, ENAMEL)
    p.rect(49, 18, 170, 20, (122, 153, 130))
    p.rect(48, 80, 171, 85, IRON)
    p.rect(50, 80, 169, 81, BRASS)
    p.rect(109, 26, 166, 78, IRON)
    p.rect(111, 28, 164, 76, (123, 104, 82))
    for x in (53, 103, 166):
        for y in (23, 76):
            p.stud(x, y)
    # The charge meter and brass terminals.
    p.oval(78, 41, 22, 21, IRON)
    p.oval(78, 40, 20, 19, BRASS)
    p.oval(78, 40, 17, 16, PAPER)
    for i in range(9):
        a = math.pi * (.94 + i * .14)
        p.line([(78 + math.cos(a) * r, 41 + math.sin(a) * r) for r in (11, 14)],
               1.4, INK if i < 7 else (178, 49, 29))
    p.line([(78, 45), (88, 34)], 2, (166, 54, 36))
    p.oval(78, 45, 3, 3, IRON)
    for x in (62, 78, 94):
        p.oval(x, 68, 6, 6, IRON)
        p.oval(x, 68, 4, 4, BRASS)
        p.oval(x, 67, 3, 3, LIGHT if x == 62 else GLOW)
    for x in (118, 124, 130, 136, 142, 148, 154):
        p.rect(x, 11, x + 4, 17, IRON)
        p.rect(x, 12, x + 1, 16, EDGE)
    # The two posts on the left surround the live shrine.
    for x in (4, 41):
        p.rect(x, 32, x + 5, 94, IRON)
        for y in range(40, 78, 4):
            p.rect(x - 1, y, x + 6, y + 3, WOOD)
            p.rect(x, y, x + 6, y + 1, EDGE)
        p.rect(x - 2, 88, x + 7, 96, INK)
    p.line([(6, 34), (6, 20), (14, 13), (36, 13), (44, 20), (44, 34)], 6, IRON)
    p.line([(6, 31), (6, 20), (14, 13), (36, 13), (44, 20), (44, 31)], 2, BRASS)
    p.line([(25, 12), (25, 5), (78, 5), (78, 17)], 3, IRON)


def desk(c, _k):
    """A kneehole desk with turned legs, manuscript and green reading lamp."""
    p = Paint(c)
    for x in (6, 55):
        p.rect(x, 44, x + 7, 73, INK)
        p.rect(x + 1, 44, x + 4, 72, WOOD)
        p.rect(x + 1, 47, x + 2, 71, EDGE)
        for y in (53, 68):
            p.oval(x + 3.5, y, 5, 3, INK)
            p.oval(x + 3, y - .5, 4, 1.6, WOOD)
        p.rect(x - 1, 71, x + 8, 74, INK)
    p.rect(3, 41, 65, 52, INK)
    for x in (5, 35):
        p.rect(x, 43, x + 28, 50, WOOD)
        p.rect(x, 43, x + 28, 44, EDGE)
        p.stud(x + 14, 47)
    p.rect(0, 38, 68, 44, INK)
    p.rect(1, 38, 67, 40, EDGE)
    p.rect(1, 40, 67, 42, WOOD)
    # A pair of bound volumes below loose pages.
    for x, y, tint in ((6, 33, (124, 46, 39)), (9, 28, ENAMEL)):
        p.rect(x, y, x + 23, y + 5, INK)
        p.rect(x + 1, y + 1, x + 22, y + 4, tint)
        p.rect(x + 4, y + 1, x + 6, y + 4, BRASS)
    p.shape([(5, 28), (9, 25), (18, 26), (22, 24), (33, 26), (29, 29), (18, 28)], PAPER)
    p.oval(38, 35, 4, 3, IRON)
    p.line([(38, 34), (32, 16)], 1.3, INK)
    p.shape([(35, 26), (30, 21), (29, 14), (34, 18)], PAPER)
    p.oval(54, 36, 9, 2, INK)
    p.oval(54, 35, 7, 1.2, BRASS)
    p.line([(54, 35), (54, 12), (47, 12)], 4, INK)
    p.line([(53, 34), (53, 11), (47, 11)], 1.8, BRASS)
    p.oval(47, 16, 13, 6, IRON)
    p.oval(47, 16, 11, 5, (41, 123, 92))
    p.oval(43, 14, 5, 1, (136, 189, 141))
    p.oval(47, 20, 12, 2, LIGHT)
    p.oval(47, 21, 6, 1, (255, 247, 210))
    p.line([(60, 16), (60, 25)], .8, BRASS)
    p.oval(60, 26, 1.4, 1.4, BRASS)


def plan(c, _k):
    """A pinned construction drawing above the charging cart."""
    p = Paint(c)
    p.rect(0, 3, 140, 88, INK)
    p.rect(2, 4, 138, 86, WOOD)
    p.rect(3, 4, 137, 5, EDGE)
    p.rect(6, 9, 134, 81, (44, 75, 91))
    for x in range(10, 132, 8):
        p.rect(x, 10, x + .55, 80, (60, 92, 109))
    for y in range(13, 81, 8):
        p.rect(7, y, 133, y + .55, (60, 92, 109))
    chalk = (183, 219, 213)
    for x in (4, 136):
        for y in (7, 84):
            p.stud(x, y)
    for x, s in ((43, 1), (99, .68)):
        def stroke(*points):
            p.line([(x + dx * s, 46 + dy * s) for dx, dy in points], 1.4, chalk)
        stroke((-18,-13), (-16,-18), (-8,-20), (12,-19), (18,-15), (18,-4),
               (13,0), (-13,0), (-18,-4), (-18,-13))
        stroke((-16,-17), (-20,-26))
        p.oval(x - 20*s, 46-27*s, 2, 2, chalk)
        stroke((-9,1), (-7,13), (7,13), (9,1))
        for side in (-1, 1):
            stroke((side*11,4), (side*17,13), (side*17,16))
            stroke((side*5,15), (side*6,23), (side*12,23))
            p.oval(x + s*side*6, 46 - 9*s, 1.7, 3, GLOW)
        stroke((-21,27), (21,27))
    p.line([(65, 25), (77, 18), (114, 18)], .9, chalk)
    p.line([(71, 34), (71, 70)], .9, chalk)
    for y in (34, 70):
        p.line([(68, y), (74, y)], .9, chalk)
    p.rect(115, 69, 133, 80, PAPER)
    for y in (72, 75, 78):
        p.rect(117, y, 129, y + 1, WOOD)


PIECES = {
    "workshop_charge_station": Piece((0, 0, 180, 96), station),
    "workshop_manuscript_desk": Piece((0, 0, 68, 74), desk),
    "workshop_assembly_plan": Piece((0, 0, 140, 88), plan),
}
