"""Draw the railway buildings and work sites of the Western capital."""

import math

from ._district_props import DoorLeaf, Piece, split_door, targets
from ._town_kit import mix, scale
from .frontier_slice_props import PAL
from .math_hotel_exterior import arch, paint, rectangle
from .math_town_interiors import letters

BRICK = (156, 87, 66)
TAN = (199, 157, 111)
IRON = (51, 63, 69)
INK = (37, 39, 43)
PATINA = (69, 114, 112)
GLASS = (86, 147, 155)
GLOW = (248, 188, 107)
CREAM = (245, 223, 179)
BRASS = (188, 137, 76)


def masonry(a, x0, y0, x1, y1, color):
    rectangle(a, x0, y0, x1, y1, color)
    for i, y in enumerate(range(y0 + 14, y1, 14)):
        a.line([(x0, y), (x1, y)], scale(color, .81), .8)
        for x in range(x0 + (17 if i % 2 else 34), x1, 41):
            a.line([(x, y - 13), (x, y)], scale(color, .86), .9)


def lintel(a, x0, y, x1, color=IRON):
    rectangle(a, x0, y, x1, y + 10, color)
    a.line([(x0, y + 1), (x1, y + 1)], scale(color, 1.37), 2.)
    a.line([(x0, y + 8), (x1, y + 8)], INK, 1.6)


def glazing(a, x, y, w, h, color=GLASS, bays=4):
    rectangle(a, x - 5, y - 5, x + w + 5, y + h + 5, scale(TAN, 1.12))
    rectangle(a, x, y, x + w, y + h, IRON)
    pitch = w / bays
    for i in range(bays):
        left, right = x + i * pitch + 3, x + (i + 1) * pitch - 3
        rectangle(a, left, y + 3, right, y + h - 3, color)
        a.poly([(left, y + 3), (right, y + 3), (left, y + h - 7)], mix(color, CREAM, .24), None)
    a.line([(x, y + h * .68), (x + w, y + h * .68)], IRON, 3)
    lintel(a, x - 8, y + h + 4, x + w + 8)


def frame_door(a, x, floor, w=85, h=108, color=PATINA):
    rectangle(a, x - w / 2 - 9, floor - h - 10, x + w / 2 + 9, floor, TAN)
    rectangle(a, x - w / 2, floor - h, x + w / 2, floor, INK)
    for side in (-1, 1):
        inner, outer = x + side * 3, x + side * (w / 2 - 5)
        rectangle(a, min(inner, outer), floor - h + 7, max(inner, outer), floor - 3, color)
        # A leaf: glass over, a panel and a brass plate for boots under.
        lo, hi = min(inner, outer), max(inner, outer)
        rectangle(a, lo + 6, floor - h + 14, hi - 6, floor - h * .47, (244, 206, 138))
        a.line([(lo + 12, floor - h * .49), (lo + 22, floor - h + 16)], (255, 240, 200), 4.)
        rectangle(a, lo + 6, floor - h * .37, hi - 6, floor - 17, scale(color, .74))
        rectangle(a, lo + 2, floor - 13, hi - 2, floor - 4, BRASS)
        a.disk((x + side * 9, floor - h * .42), 3., BRASS, INK)
    lintel(a, x - w / 2 - 10, floor - h - 11, x + w / 2 + 10)


def truss(a, x0, x1, y, lower, panels):
    pitch = (x1 - x0) / panels
    for i in range(panels):
        x = x0 + pitch * i
        a.line([(x, lower), (x + pitch / 2, y), (x + pitch, lower)], IRON, 8.)
        a.line([(x, lower), (x + pitch / 2, y), (x + pitch, lower)], scale(PATINA, .73), 2.3)
        a.disk((x + pitch / 2, y + 3), 2.6, BRASS, None)
    lintel(a, x0, y, x1)
    lintel(a, x0, lower, x1)


def depot(c, _kit):
    def draw(a):
        masonry(a, 12, 192, 1454, 470, BRICK)
        for x in range(16, 1450, 164):
            rectangle(a, x, 189, x + 17, 470, TAN)
            a.line([(x + 2, 190), (x + 2, 470)], CREAM, 2)
        for i, x in enumerate((49, 212, 376, 540, 788, 952, 1116, 1282)):
            glazing(a, x, 214, 104, 48, GLOW if i % 3 == 2 else GLASS)
            arch(a, x + 52, 324, 447, 48, scale(BRICK, .62))
            arch(a, x + 52, 330, 442, 42, PATINA if i % 3 == 1 else IRON)
            for xx in range(x + 21, x + 90, 20):
                a.line([(xx, 366), (xx, 437)], scale(PATINA, .74), 2)
        a.poly([(5, 191), (127, 103), (1345, 103), (1465, 191)], IRON, INK, 3)
        a.poly([(76, 174), (146, 123), (1327, 123), (1393, 174)], PATINA, None)
        for x in range(124, 1370, 52):
            a.line([(x, 173), (x + (732 - x) * .11, 123)], scale(PATINA, .68), 2)
        truss(a, 16, 1454, 181, 198, 24)
        masonry(a, 592, 87, 840, 206, TAN)
        a.poly([(575, 87), (623, 25), (810, 25), (858, 87)], IRON, INK, 3)
        a.poly([(607, 73), (639, 34), (797, 34), (826, 73)], PATINA, None)
        a.disk((716, 114), 44, INK, BRASS, 3.5)
        a.disk((716, 114), 37, CREAM, None)
        for i in range(12):
            angle = i * math.tau / 12
            a.line([(716 + 29 * math.cos(angle), 114 + 29 * math.sin(angle)),
                    (716 + 34 * math.cos(angle), 114 + 34 * math.sin(angle))], IRON, 2)
        a.line([(716, 94), (716, 114), (735, 126)], IRON, 4)
        lintel(a, 30, 278, 1452)
        truss(a, 562, 1452, 282, 306, 16)
        rectangle(a, 498, 306, 968, 341, IRON)
        a.line([(512, 310), (954, 310)], BRASS, 2)
        lintel(a, 9, 458, 1463, TAN)
    paint(c, (1472, 470), draw)
    letters(c, "WESTERN CAPITAL", 733, 311, 22, CREAM, width=1.6, centre=True)


def station_walk(c, _kit):
    def draw(a):
        for left, right, y in ((0, 136, 128), (128, 280, 64), (272, 290, 0), (1172, 1568, 0)):
            lintel(a, left, y, right, PATINA)
        for x, y in ((24, 138), (145, 74), (1254, 30), (1474, 30)):
            rectangle(a, x, y, x + 9, 192, IRON)
            a.line([(x + 2, y), (x + 2, 191)], PATINA, 1.8)
        truss(a, 1172, 1568, 5, 28, 7)
    paint(c, (1568, 192), draw)


def market(c, _kit):
    def draw(a):
        for i, (x0, x1, top, color) in enumerate((
            (0, 227, 122, BRICK), (227, 501, 80, TAN), (501, 778, 142, BRICK),
            (778, 1016, 45, scale(TAN, .92)), (1016, 1180, 152, BRICK),
        )):
            masonry(a, x0, top, x1, 460, color)
            lintel(a, x0, top, x1, PATINA)
            for y in range(top + 39, 252, 77):
                glazing(a, x0 + 24, y, x1 - x0 - 48, 44, GLASS if (i + y) % 3 else GLOW, 3)
            glazing(a, x0 + 31, 339, x1 - x0 - 62, 94, GLOW if i % 2 else GLASS, 3)
            a.poly([(x0 + 12, 310), (x1 - 12, 310), (x1 - 3, 330),
                    (x0 + 3, 330)], scale(PATINA if i % 2 else BRICK, 1.15), IRON, 2)
            for x in range(x0 + 14, x1 - 12, 27):
                a.line([(x, 312), (x - 1, 329)], CREAM, 3)
            rectangle(a, x0 + 15, 439, x1 - 15, 452, scale(TAN, .84))
            a.line([(x0 + 13, top + 12), (x0 + 13, 458)], scale(color, .74), 6)
        truss(a, 0, 1168, 268, 288, 18)
        lintel(a, 0, 448, 1180, TAN)
    paint(c, (1184, 460), draw)


def shop_front(c, _kit):
    def draw(a):
        masonry(a, 10, 106, 630, 319, scale(BRICK, .97))
        a.poly([(6, 108), (102, 30), (541, 30), (636, 108)], IRON, INK, 3)
        a.poly([(56, 93), (111, 44), (530, 44), (590, 93)], PATINA, None)
        for x in range(110, 539, 36):
            a.line([(x, 46), (x + (320 - x) * .18, 92)], scale(PATINA, .69), 2)
        glazing(a, 51, 147, 159, 72, GLOW)
        glazing(a, 427, 147, 161, 72, GLASS)
        frame_door(a, 320, 319, 95)
        rectangle(a, 218, 144, 422, 186, IRON)
        lintel(a, 198, 186, 441, PATINA)
        lintel(a, 8, 110, 633)
        for x in (23, 607):
            rectangle(a, x, 116, x + 12, 318, TAN)
    paint(c, (640, 320), draw)
    letters(c, "OILER'S WORKSHOP", 320, 151, 14, CREAM, width=1.2, centre=True)


def bread_stall(c, _kit):
    def draw(a):
        for x in (9, 158):
            rectangle(a, x, 17, x + 7, 152, scale(TAN, .60))
        a.poly([(9, 8), (157, 8), (177, 36), (0, 36)], BRICK, IRON, 2)
        for x in range(18, 155, 23):
            a.poly([(x, 10), (x + 8, 10), (x + 13, 35), (x + 3, 35)], CREAM, None)
        lintel(a, 0, 35, 177, scale(TAN, .76))
        # The counter is 34 high, with a boarded front: the vendor stands behind it.
        rectangle(a, 13, 124, 163, 152, scale(TAN, .74))
        for x in range(31, 160, 19):
            a.line([(x, 126), (x, 151)], scale(TAN, .52), 1.2)
        rectangle(a, 13, 145, 163, 152, scale(TAN, .6))
        rectangle(a, 5, 118, 171, 127, TAN)
        a.line([(6, 120), (170, 120)], CREAM, 1.4)
        for x, count in ((24, 4), (103, 3)):
            for i in range(count):
                a.oval((x + 15 * i + 6, 108 - (i % 2) * 5), 11, 7, GLOW, BRASS, 1.4)
            rectangle(a, x - 3, 109, x + 15 * count + 2, 118, scale(BRASS, .74))
            a.line([(x, 112), (x + 15 * count, 112)], TAN, 1.5)
    paint(c, (178, 152), draw)


def loading_bay(c, _kit):
    def draw(a):
        masonry(a, 4, 28, 206, 149, scale(BRICK, .78))
        frame_door(a, 105, 149, 94)
        lintel(a, 0, 20, 210)
        for x in range(24, 193, 31):
            a.disk((x, 25), 2.1, BRASS, None)
    paint(c, (210, 150), draw)


def lathe(a, x, y):
    rectangle(a, x, y - 53, x + 111, y - 45, IRON)
    rectangle(a, x + 3, y - 88, x + 37, y - 50, PATINA)
    rectangle(a, x + 75, y - 78, x + 104, y - 50, scale(PATINA, .84))
    rectangle(a, x + 37, y - 72, x + 77, y - 63, TAN)
    a.disk((x + 19, y - 70), 10, IRON, BRASS, 2)
    a.disk((x + 19, y - 70), 3.5, CREAM, None)
    a.line([(x + 58, y - 45), (x + 58, y - 63), (x + 68, y - 63)], BRASS, 3)
    rectangle(a, x - 6, y - 44, x + 124, y - 36, TAN)
    for dx in (6, 101):
        rectangle(a, x + dx, y - 36, x + dx + 12, y, IRON)
    rectangle(a, x + 12, y - 19, x + 109, y - 13, scale(PATINA, .81))


def tool_board(a, x, y):
    rectangle(a, x, y, x + 104, y + 65, scale(TAN, .72))
    for row in range(5):
        for col in range(9):
            a.disk((x + 9 + 11 * col, y + 9 + 12 * row), 1.1, scale(TAN, .48), None)
    for dx, length in ((16, 26), (38, 36), (68, 19), (84, 31)):
        a.line([(x + dx, y + 12), (x + dx, y + 12 + length)], IRON, 3.8)
        a.line([(x + dx - 5, y + 12), (x + dx + 5, y + 12)], scale(TAN, 1.21), 4)


def shop_room(c, _kit):
    def draw(a):
        masonry(a, 0, 0, 1280, 560, (101, 70, 63))
        rectangle(a, 0, 0, 1280, 38, INK)
        for x in (62, 213, 477, 722, 1004, 1230):
            rectangle(a, x, 38, x + 19, 560, IRON)
            a.line([(x + 3, 38), (x + 3, 560)], scale(PATINA, .85), 3)
        for x, light in ((259, GLASS), (533, GLOW), (771, GLASS)):
            glazing(a, x, 118, 159, 138, light, 4)
        for y in (83, 286):
            a.line([(30, y), (1250, y)], INK, 17)
            a.line([(30, y - 3), (1250, y - 3)], PATINA, 5)
        truss(a, 764, 1116, 368, 390, 8)
        for x, y, w in ((468, 496, 144), (604, 432, 168), (762, 368, 352)):
            lintel(a, x, y, x + w, PATINA)
            for dx in (26, w - 26):
                a.line([(x + dx, y + 9), (x + dx, y + 39), (x + dx + 22, y + 9)], IRON, 3)
        for x in (328, 850):
            tool_board(a, x + 5, 385)
            lathe(a, x, 551)
        for x in (204, 1051):
            rectangle(a, x, 516, x + 69, 551, IRON)
            lintel(a, x, 516, x + 69, PATINA)
            a.line([(x + 10, 537), (x + 59, 537)], BRASS, 2.4)
        frame_door(a, 108, 559)
        frame_door(a, 1172, 559)
        for x in (387, 642, 879):
            a.line([(x, 286), (x, 314)], INK, 4)
            a.poly([(x - 22, 331), (x - 14, 312), (x + 14, 312), (x + 22, 331)], IRON, INK, 2)
            a.line([(x - 17, 330), (x + 17, 330)], GLOW, 3)
        lintel(a, 0, 548, 1280)
    paint(c, (1280, 560), draw)


def crane(c, _kit):
    def draw(a):
        for left, high, wide, color in ((61, 322, 205, IRON), (364, 276, 136, BRICK),
                                       (482, 302, 220, PATINA), (539, 335, 178, IRON)):
            a.poly([(left - 21, 399), (left + 9, high + 25), (left + 52, high),
                    (left + wide * .7, high + 19), (left + wide, 399)], scale(color, .70), None)
            for i in range(13):
                x = left + (i * 89 % max(32, wide - 42))
                y = high + 27 + (i * 43 % max(18, 355 - high))
                fill = mix(color, TAN, (i % 4) * .12)
                a.poly([(x, y), (x + 25, y - 8), (x + 41, y + 5), (x + 27, y + 14)], fill, INK, 1.6)
        for x in (135, 655):
            rectangle(a, x, 45, x + 26, 400, IRON)
            a.line([(x + 4, 48), (x + 4, 392)], PATINA, 5)
            for y in range(83, 386, 24):
                a.disk((x + 14, y), 2.5, BRASS, None)
        truss(a, 37, 735, 17, 65, 12)
        rectangle(a, 516, 62, 588, 100, BRASS)
        rectangle(a, 530, 75, 568, 92, GLASS)
        a.line([(548, 100), (548, 204)], INK, 3)
        a.line([(534, 212), (548, 203), (562, 212), (554, 226)], BRASS, 4)
    paint(c, (768, 400), draw)


def railcar(c, _kit):
    def draw(a):
        for x in (91, 139, 472, 518):
            a.disk((x, 169), 27, INK, None)
            a.disk((x, 169), 19, IRON, scale(TAN, .56), 3)
            a.disk((x, 169), 7, BRASS, None)
        rectangle(a, 13, 31, 595, 154, scale(BRICK, .80))
        a.poly([(8, 32), (40, 22), (564, 22), (602, 32)], IRON, INK, 2)
        lintel(a, 5, 36, 601)
        lintel(a, 7, 146, 601)
        for x in (54, 138, 222, 306, 390, 474):
            glazing(a, x, 64, 57, 48, scale(GLASS, .77))
        a.line([(24, 125), (586, 125)], BRASS, 3)
    paint(c, (608, 196), draw)


def signal(c, _kit):
    def draw(a):
        rectangle(a, 50, 63, 63, 296, IRON)
        a.line([(52, 65), (52, 293)], PATINA, 2)
        rectangle(a, 29, 16, 84, 100, INK)
        for y, color in ((38, (126, 55, 50)), (75, (105, 209, 161))):
            a.disk((57, y), 14, scale(IRON, .76), None)
            a.disk((57, y), 10, color, None)
        a.poly([(44, 128), (103, 128), (82, 147), (44, 147)], BRASS, INK, 2)
    paint(c, (112, 296), draw)


PIECES = {
    "frontier_capital_depot": Piece((0, 0, 1472, 470), depot),
    "frontier_capital_station_walk": Piece((0, 0, 1568, 192), station_walk),
    "frontier_capital_market_block": Piece((0, 0, 1184, 460), market),
    "frontier_capital_bread_stall": Piece((0, 0, 178, 152), bread_stall),
    "frontier_capital_shop_front": Piece((0, 0, 640, 320), shop_front),
    "frontier_capital_loading_bay": Piece((0, 0, 210, 150), loading_bay, leaves=(DoorLeaf((58, 41, 105, 149)), DoorLeaf((105, 41, 152, 149), hinge="right"))),
    "frontier_capital_shop_room": Piece((0, 0, 1280, 560), shop_room),
    "frontier_capital_crane": Piece((0, 0, 768, 400), crane),
    "frontier_capital_railcar": Piece((0, 0, 608, 196), railcar),
    "frontier_capital_signal": Piece((0, 0, 112, 296), signal),
}
split_door(PIECES, "frontier_capital_shop_front", "frontier_capital_shop_doors", (DoorLeaf((272, 211, 320, 319)), DoorLeaf((320, 211, 368, 319), hinge="right")))
TARGETS = targets(PIECES, PAL)


# Scene Composer uses the existing authored room-space elevations. The
# published logical frame remains unchanged at every preview density.
from dataclasses import replace as _replace_piece
from ._district_props import draw as _draw_piece, frame_size as _piece_size

SCENE_ASSETS = {name: {"size": _piece_size(piece)} for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    if row != "idle" or index != 0 or density not in (1, 2, 3):
        raise ValueError("Expected a district idle frame at density 1, 2 or 3")
    piece = PIECES[target]
    # The room art is twice world resolution by default. One raster sample
    # per world unit is sufficient for the standard scenery preview.
    preview = _replace_piece(piece, px=density)
    return _draw_piece(target, preview, PAL), _piece_size(piece)
