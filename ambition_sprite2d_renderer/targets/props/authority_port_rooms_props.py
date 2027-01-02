"""Draw the furniture of the travel office, the transfer lounge and the medical
store in the port of Administration.

Frames are local, with the foot on the last line of each `*_FOOT`. The words on
the departure board are signs of the map, so its rows are empty here.
"""
from ._authority_props_kit import (
    BRONZE, BRONZE_DARK, GOLD, GOLD_LIGHT, IRON, MAROON, NAVY, NAVY_LIGHT, PAL, PAPER, PLAZA_INK,
    STEEL, STEEL_DARK, STEEL_LIGHT, STONE_LIGHT, STONE_SHADE, outline, paint_layer, rivet, triangle,
)
from ._district_props import Piece, targets

ENAMEL = (232, 236, 232)
ENAMEL_SHADE = (176, 190, 196)
MINT = (126, 178, 164)
MINT_DARK = (74, 122, 116)
GLASS_BROWN = (132, 84, 50)
GLASS_BLUE = (92, 134, 176)

BOARD_FRAME = (0, 0, 488, 224)
SHELVES_FRAME = (0, 0, 200, 200)
SHELVES_FOOT = 196
CASE_FRAME = (0, 0, 64, 44)
CASE_FOOT = 42
PAIL_FRAME = (0, 0, 32, 36)
PAIL_FOOT = 34
TROLLEY_FRAME = (0, 0, 92, 84)
TROLLEY_FOOT = 82


def departure_board(c, k):
    """A hung board of split flaps: a head with the mark, and five empty rows."""
    def draw(p):
        for x in (60, 428):
            p.rect(x - 3, 0, x + 3, 26, IRON)
            p.rect(x - 1.5, 0, x, 26, STEEL_LIGHT)
        outline(p, [(4, 32), (12, 24), (476, 24), (484, 32), (484, 212), (476, 220), (12, 220), (4, 212)], NAVY, PLAZA_INK, 1.8)
        p.rect(12, 29, 476, 52, MAROON)
        p.rect(12, 50, 476, 53, BRONZE)
        p.ring(30, 40, 9, 1.3, GOLD)
        triangle(p, 30, 40, 6, GOLD_LIGHT)
        for row in range(5):
            y = 58 + 31 * row
            p.rect(14, y, 474, y + 27, (26, 31, 44))
            # The flaps: each has its hinge line across the middle.
            for col in range(28):
                x = 17 + 16.3 * col
                p.rect(x, y + 3, x + 14.6, y + 24, (39, 45, 61))
                p.line([(x, y + 13.5), (x + 14.6, y + 13.5)], .7, (20, 24, 34))
        p.rect(12, 213, 476, 216, BRONZE_DARK)
        for x in (9, 479):
            for y in (36, 124, 210): rivet(p, x, y, 1.8)
    paint_layer(c, draw)


def _bottle(p, x, y, w, h, colour):
    p.rect(x, y - h, x + w, y, colour)
    p.rect(x + w * .3, y - h - 4, x + w * .7, y - h, STEEL_DARK)
    p.rect(x + 1, y - h * .7, x + w - 1, y - h * .25, PAPER)
    p.line([(x + 1.4, y - h + 2), (x + 1.4, y - h * .75)], .9, STONE_LIGHT)


def medical_shelves(c, k):
    """An enamel cabinet with an open front: bottles, rolls, boxes, and a cold drawer."""
    def draw(p):
        outline(p, [(4, 10), (10, 4), (190, 4), (196, 10), (196, SHELVES_FOOT), (4, SHELVES_FOOT)], ENAMEL, PLAZA_INK, 1.7)
        p.rect(188, 12, 194, SHELVES_FOOT - 3, ENAMEL_SHADE)
        p.rect(8, 7, 192, 20, MINT_DARK)
        p.rect(8, 7, 192, 9, MINT)
        # A cross on the head: an old sign, and green so that it is not anybody's emblem.
        p.rect(94, 9, 98, 19, STONE_LIGHT)
        p.rect(91, 12, 101, 16, STONE_LIGHT)
        for n, y in enumerate((60, 102, 142)):
            p.rect(11, y - 36, 186, y, (72, 96, 104))
            p.rect(11, y - 36, 186, y - 32, (52, 72, 82))
            p.rect(9, y, 188, y + 5, ENAMEL_SHADE)
            p.rect(9, y, 188, y + 1.4, STONE_LIGHT)
            if n == 0:
                for i in range(11): _bottle(p, 15 + i * 15.4, y, 10, 15 + (i * 7) % 9, (GLASS_BROWN, GLASS_BLUE, MINT)[i % 3])
            elif n == 1:
                for i in range(5):
                    x = 16 + i * 17
                    p.ellipse(x + 7, y - 8, 7.5, 7.5, PAPER)
                    p.ring(x + 7, y - 8, 4.2, .8, STONE_SHADE)
                    p.ellipse(x + 7, y - 8, 1.6, 1.6, STONE_SHADE)
                for i in range(3): outline(p, [(106 + i * 26, y), (106 + i * 26, y - 20 + i * 4), (128 + i * 26, y - 20 + i * 4), (128 + i * 26, y)], (PAPER, MINT, ENAMEL)[i], STONE_SHADE, .8)
            else:
                for i in range(2):
                    x = 16 + i * 62
                    outline(p, [(x, y), (x, y - 22), (x + 54, y - 22), (x + 54, y)], MAROON if i else NAVY, PLAZA_INK, 1)
                    p.rect(x + 20, y - 26, x + 34, y - 22, BRONZE)
                    p.rect(x + 18, y - 15, x + 36, y - 6, PAPER)
                for i in range(3): _bottle(p, 142 + i * 14, y, 11, 24, GLASS_BROWN)
        outline(p, [(11, 152), (186, 152), (186, 188), (11, 188)], STEEL, STEEL_DARK, 1.2)
        p.rect(14, 155, 183, 158, STEEL_LIGHT)
        p.line([(76, 170), (122, 170)], 3.4, BRONZE)
        p.line([(77, 169), (121, 169)], 1, GOLD_LIGHT)
        p.rect(8, 191, 192, SHELVES_FOOT, STEEL_DARK)
    paint_layer(c, draw)


def medical_case(c, k):
    """A white carrying case with a green cross and a blank tie-on label."""
    def draw(p):
        p.line([(24, 11), (24, 5), (40, 5), (40, 11)], 3, IRON)
        outline(p, [(4, 13), (7, 10), (57, 10), (60, 13), (60, CASE_FOOT), (4, CASE_FOOT)], ENAMEL, PLAZA_INK, 1.5)
        p.rect(5, 22, 59, 25, ENAMEL_SHADE)
        p.rect(6, 12, 58, 14, STONE_LIGHT)
        for x in (15, 46):
            p.rect(x, 19, x + 5, 28, BRONZE)
            p.rect(x + 1, 20, x + 4, 22, GOLD_LIGHT)
        p.rect(29, 28, 34, 39, MINT_DARK)
        p.rect(26, 31, 37, 36, MINT_DARK)
        p.line([(40, 8), (48, 30)], .9, PAPER)
        outline(p, [(44, 29), (53, 27), (56, 37), (47, 39)], PAPER, STONE_SHADE, .8)
    paint_layer(c, draw)


def sick_pail(c, k):
    """An enamel pail with a handle. It is empty and clean."""
    def draw(p):
        p.line([(5, 11), (8, 4), (16, 1.5), (24, 4), (27, 11)], 1.5, IRON)
        outline(p, [(4, 10), (28, 10), (25, PAIL_FOOT), (7, PAIL_FOOT)], ENAMEL, PLAZA_INK, 1.3)
        p.poly([(21, 11), (27, 11), (24, PAIL_FOOT - 1), (20, PAIL_FOOT - 1)], ENAMEL_SHADE)
        p.rect(3, 9, 29, 12, NAVY)
        p.line([(4, 9.5), (28, 9.5)], .8, NAVY_LIGHT)
    paint_layer(c, draw)


def tea_trolley(c, k):
    """Two shelves on wheels: an urn, cups, and plain biscuits under a dome."""
    def draw(p):
        for x in (10, 82): p.rect(x - 2, 30, x + 2, 74, STEEL_LIGHT)
        for y in (38, 64):
            p.rect(6, y, 86, y + 4, STEEL)
            p.rect(6, y, 86, y + 1.2, STONE_LIGHT)
        for x in (12, 80):
            p.ellipse(x, 77, 5, 5, IRON)
            p.ellipse(x, 77, 2, 2, STEEL_LIGHT)
        outline(p, [(14, 38), (14, 14), (18, 9), (34, 9), (38, 14), (38, 38)], BRONZE, PLAZA_INK, 1.2)
        p.rect(17, 13, 20, 35, GOLD_LIGHT)
        p.rect(24, 4, 28, 9, BRONZE_DARK)
        p.rect(37, 28, 43, 31, BRONZE_DARK)
        for i in range(2):
            outline(p, [(45 + i * 9, 31), (52 + i * 9, 31), (51 + i * 9, 38), (46 + i * 9, 38)], ENAMEL, STONE_SHADE, .7)
        p.ellipse(75, 35, 8, 2.4, (206, 166, 104))
        p.ring(75, 35, 8.6, .9, GLASS_BLUE)
        for i in range(4): outline(p, [(14 + i * 17, 64), (14 + i * 17, 54), (27 + i * 17, 54), (27 + i * 17, 64)], (MAROON, MINT, NAVY, MINT)[i], PLAZA_INK, .8)
    paint_layer(c, draw)


PIECES: dict[str, Piece] = {
    "authority_departure_board": Piece(BOARD_FRAME, departure_board, traits=("fixture", "display")),
    "authority_medical_shelves": Piece(SHELVES_FRAME, medical_shelves, traits=("furniture", "shelf")),
    "authority_medical_case": Piece(CASE_FRAME, medical_case, traits=("container", "case")),
    "authority_sick_pail": Piece(PAIL_FRAME, sick_pail, traits=("container", "pail")),
    "authority_tea_trolley": Piece(TROLLEY_FRAME, tea_trolley, traits=("furniture", "trolley")),
}

TARGETS = targets(PIECES, PAL)
