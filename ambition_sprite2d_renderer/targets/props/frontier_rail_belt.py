"""Draw coaches, the rail viaduct, and the larger capital districts."""

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_capital import (
    BRASS, BRICK, CREAM, GLASS, GLOW, INK, IRON, PAL, PATINA, TAN, frame_door,
    glazing, lintel, masonry, truss,
)
from .math_hotel_exterior import arch, paint, rectangle
from .math_town_interiors import letters


def coach(kind, inside=False):
    panes = (121, 175, 229, 335, 389, 443)

    def render(c, _kit):
        def draw(a):
            color, window = {
                "passenger": (BRICK, GLOW),
                "luggage": (scale(PATINA, .87), GLASS),
                "observation": (scale(TAN, .89), GLASS),
            }[kind]
            for x in (72, 126, 484, 538):
                a.disk((x, 89), 22, INK, None)
                a.disk((x, 89), 16, IRON, BRASS, 2.2)
                a.disk((x, 89), 5, TAN, None)
            rectangle(a, 9, 9, 599, 82, color)
            rectangle(a, 0, 8, 12, 74, IRON)
            rectangle(a, 596, 8, 608, 74, IRON)
            lintel(a, 0, 0, 608, IRON)
            a.line([(11, 67), (597, 67)], CREAM, 2.5)
            if inside:
                rectangle(a, 10, 12, 598, 80, scale(color, .57))
                for x in (80, 261, 455):
                    for left, direction in ((x, 1), (x + 48, -1)):
                        back = left if direction == 1 else left + 30
                        rectangle(a, left + 3, 63, left + 27, 78, IRON)
                        rectangle(a, left, 60, left + 30, 66, TAN)
                        a.line([(back, 63), (back - direction * 4, 39)], INK, 6)
                        a.line([(back, 62), (back - direction * 4, 40)], BRASS, 3)
                lintel(a, 0, 79, 608, IRON)
                return
            for x in (25, 497):
                rectangle(a, x, 26, x + 78, 59, scale(color, .82))
            if kind == "luggage":
                for center in (189, 417):
                    frame_door(a, center, 78, 109, 57, scale(color, .73))
                    for y in (38, 51, 67):
                        a.line([(center - 43, y), (center + 43, y)], scale(color, .55), 1.5)
            else:
                for x in panes:
                    glazing(a, x, 29, 39, 29, window, 2)
            rectangle(a, 242, 68, 367, 81, IRON)
            lintel(a, 0, 82, 608, IRON)
        paint(c, (608, 112), draw)
        if kind != "luggage":
            for x in panes:
                for left in (x + 3, x + 22.5):
                    glass = c.mask(box(left, 32, left + 13.5, 55))
                    c.cut(glass)
                    c.put(glass, GLASS, .18)
        if inside:
            return
        if kind == "passenger":
            # The near wall stops at the two end platforms.
            for left in (0, 568):
                c.cut(c.mask(box(left, 0, left + 40, 112)))
        caption = {"passenger": "PASSENGERS", "luggage": "MAIL AND BAGGAGE", "observation": "OBSERVATION"}[kind]
        letters(c, caption, 304, 69, 8, CREAM, width=1.1, centre=True)
    return render


def rail_span(c, _kit):
    def draw(a):
        stone = (155, 115, 91)
        masonry(a, 0, 10, 512, 86, stone)
        for x in (12, 470):
            masonry(a, x, 82, x + 30, 698, scale(stone, .81))
            rectangle(a, x - 3, 82, x + 9, 698, stone)
            for y in (93, 672):
                lintel(a, x - 8, y, x + 36, scale(stone, .73))
        a.line([(33, 95), (129, 54), (382, 54), (476, 95)], scale(stone, .84), 15)
        a.line([(36, 95), (132, 54), (376, 54), (466, 95)], stone, 5)
        rectangle(a, 0, 3, 512, 13, IRON)
        a.line([(0, 3), (512, 3)], TAN, 2)
        for x in range(7, 512, 19):
            a.line([(x, 9), (x, 19)], scale(stone, .62), 3)
        lintel(a, 0, 23, 512, scale(stone, .77))
    paint(c, (512, 700), draw)


def iron_walk(c, _kit):
    def draw(a):
        truss(a, 0, 768, 4, 26, 14)
        for x in (44, 717):
            rectangle(a, x, 31, x + 12, 192, IRON)
            a.line([(x + 2, 31), (x + 2, 191)], PATINA, 2)
        lintel(a, 0, 0, 768, PATINA)
    paint(c, (768, 192), draw)


def station_stair(c, _kit):
    def draw(a):
        a.poly([(0, 0), (200, 0), (2200, 798), (2296, 798),
                (2194, 800), (199, 11), (0, 11)], IRON, None)
        a.line([(0, 0), (200, 0), (2200, 799), (2296, 799)], PATINA, 3.5)
        for x in range(260, 2174, 260):
            y = (x - 200) * .4
            rectangle(a, x, y, x + 9, 800, scale(IRON, .81))
            a.line([(x + 2, y + 12), (x + 2, 798)], scale(TAN, .65), 2.6)
            a.line([(x, y + 70), (x + 164, (x + 164 - 200) * .4 + 7)], IRON, 6.3)
    paint(c, (2296, 800), draw)


def mileboard(c, _kit):
    def draw(a):
        rectangle(a, 42, 17, 52, 84, scale(TAN, .59))
        a.poly([(8, 5), (75, 5), (90, 21), (75, 37), (8, 37)], scale(PATINA, .84), INK, 2)
        a.line([(18, 21), (74, 21), (59, 12)], CREAM, 3.4)
        a.line([(74, 21), (59, 30)], CREAM, 3.4)
    paint(c, (96, 84), draw)


def station_house(c, _kit):
    def draw(a):
        masonry(a, 13, 125, 1235, 318, BRICK)
        a.poly([(1, 124), (194, 61), (1060, 61), (1247, 124)], IRON, INK, 2.8)
        a.poly([(72, 113), (208, 72), (1046, 72), (1186, 113)], PATINA, None)
        for x in range(106, 1195, 159):
            glazing(a, x, 154, 105, 83, GLOW if x % 2 else GLASS)
            rectangle(a, x - 22, 118, x - 12, 318, TAN)
        lintel(a, 0, 125, 1248)
        lintel(a, 0, 272, 1248)
        rectangle(a, 355, 89, 850, 121, INK)
    paint(c, (1248, 320), draw)
    letters(c, "HALFWAY SIDING", 603, 92, 18, CREAM, width=1.6, centre=True)


def awning(c, _kit):
    def draw(a):
        masonry(a, 18, 100, 750, 306, scale(BRICK, .89))
        for x in (72, 267, 462, 657):
            glazing(a, x, 123, 68, 84, GLASS, 2)
        lintel(a, 0, 101, 768, PATINA)
        truss(a, 0, 768, 118, 151, 12)
        for x in (32, 699):
            rectangle(a, x, 153, x + 11, 307, IRON)
        for x in (146, 308, 490):
            rectangle(a, x, 256, x + 86, 307, scale(TAN, .71))
            a.line([(x + 10, 262), (x + 77, 291)], IRON, 2)
    paint(c, (768, 308), draw)


def shed(c, _kit):
    def draw(a):
        masonry(a, 8, 88, 616, 327, scale(BRICK, .90))
        for x in range(8, 616, 152):
            a.poly([(x, 88), (x + 119, 27), (x + 152, 88)], IRON, INK, 2)
            a.poly([(x + 102, 43), (x + 117, 32), (x + 144, 85), (x + 130, 85)], GLASS, None)
        truss(a, 0, 624, 89, 108, 12)
        for x in (123, 312, 502):
            arch(a, x, 137, 326, 67, scale(TAN, .75))
            arch(a, x, 146, 326, 58, IRON)
            for y in range(206, 327, 23):
                a.line([(x - 54, y), (x + 54, y)], scale(PATINA, .64), 1.5)
    paint(c, (624, 328), draw)


def pumpworks(c, _kit):
    def draw(a):
        masonry(a, 10, 245, 1270, 480, BRICK)
        # The tanks stand on steel saddles on the roof of the house.
        for x0, x1 in ((150, 575), (715, 1178)):
            for x in range(x0, x1 - 20, (x1 - x0 - 28) // 4):
                a.poly([(x + 4, 244), (x + 24, 244), (x + 28, 290), (x, 290)], IRON, INK, 2.4)
        for x, y, w, h in ((144, 44, 437, 213), (709, 88, 475, 206)):
            # Front elevation of a riveted reservoir. A shallow crown is a
            # silhouette, not the visible top ellipse of a cylinder.
            a.poly([(x, y + 28), (x + 22, y + 14), (x + w - 22, y + 14),
                    (x + w, y + 28), (x + w, y + h - 8), (x, y + h - 8)],
                   PATINA, INK, 2.4)
            lintel(a, x, y + 24, x + w, scale(PATINA, .78))
            lintel(a, x, y + h - 18, x + w, scale(PATINA, .65))
            for xx in range(x + 36, x + w - 12, 62):
                a.line([(xx, y + 38), (xx, y + h - 25)], scale(PATINA, .78), 1.7)
                for yy in range(y + 46, y + h - 23, 24):
                    a.disk((xx + 4, yy), 2, scale(PATINA, 1.36), INK, .6)
            for offset in (53, 112):
                lintel(a, x, y + offset, x + w, scale(PATINA, .67))
            a.line([(x + 49, y + 47), (x + 49, y + h - 25)], scale(PATINA, 1.30), 4)
            a.disk((x + w / 2, y + 140), 24, INK, BRASS, 3)
            a.disk((x + w / 2, y + 140), 17, CREAM, None)
            a.line([(x + w / 2, y + 140), (x + w / 2 + 8, y + 128)], INK, 3)
        a.line([(26, 279), (645, 279), (645, 195), (712, 195)], INK, 24)
        a.line([(26, 274), (637, 274), (637, 190), (712, 190)], scale(TAN, .81), 9)
        lintel(a, 0, 286, 1279)
        for x in (66, 385, 805, 1100):
            glazing(a, x, 329, 115, 89, GLASS, 3)
    paint(c, (1280, 480), draw)


def civic_hall(c, _kit):
    def draw(a):
        masonry(a, 5, 229, 1530, 527, TAN)
        for x in (18, 1170):
            masonry(a, x, 132, x + 345, 527, scale(TAN, .86))
            a.poly([(x, 133), (x + 54, 72), (x + 290, 72), (x + 346, 133)], IRON, INK, 2)
            lintel(a, x, 131, x + 346, PATINA)
        masonry(a, 342, 161, 1192, 527, TAN)
        a.poly([(329, 160), (467, 111), (624, 110), (764, 29), (904, 110),
                (1062, 111), (1204, 160)], scale(TAN, 1.13), INK, 2)
        a.line([(342, 154), (623, 118), (764, 37), (906, 118), (1191, 154)], CREAM, 4)
        a.poly([(720, 112), (765, 58), (808, 112)], PATINA, IRON, 3)
        for x in range(48, 1490, 132):
            glazing(a, x, 183, 89, 91, GLOW if x % 3 == 0 else GLASS, 3)
            rectangle(a, x - 19, 170, x - 6, 519, scale(TAN, .81))
        for x in (180, 410, 654, 886, 1119, 1348):
            arch(a, x, 350, 522, 70, scale(TAN, .76))
            arch(a, x, 355, 522, 63, scale(TAN, 1.12))
            arch(a, x, 363, 522, 55, scale(PATINA, .79))
            # Front-on jambs, double doors within the existing arch.
            a.line([(x, 397), (x, 521)], scale(PATINA, .57), 2)
            for xx in (x - 12, x + 12):
                a.disk((xx, 461), 3, BRASS, INK, .8)
            for xx in (x - 68, x + 68):
                a.line([(xx, 406), (xx, 419)], IRON, 3)
                rectangle(a, xx - 6, 419, xx + 6, 439, GLOW)
                lintel(a, xx - 8, 415, xx + 8, IRON)
        lintel(a, 0, 288, 1535, scale(TAN, .78))
        rectangle(a, 558, 122, 974, 157, IRON)
    paint(c, (1536, 528), draw)
    letters(c, "CIVIC CONCOURSE", 766, 128, 16, CREAM, width=1.45, centre=True)


def heights(c, _kit):
    def draw(a):
        for i, (x, roof, w) in enumerate(((62, 174, 430), (432, 226, 487), (921, 126, 460))):
            masonry(a, x, roof, x + w, 526, scale(BRICK, 1.16 - .13 * i))
            a.poly([(x - 8, roof), (x + 46, roof - 40), (x + w - 51, roof - 40),
                    (x + w + 8, roof)], IRON, None)
            lintel(a, x - 8, roof, x + w + 8, PATINA)
            for y in range(roof + 48, 490, 82):
                for left in range(x + 30, x + w - 75, 96):
                    glazing(a, left, y, 62, 43, GLOW if (left + y) % 7 < 3 else GLASS, 2)
            rectangle(a, x + 8, 493, x + w - 8, 526, TAN)
    paint(c, (1536, 528), draw)


PIECES = {
    "frontier_belt_passenger": Piece((0, 0, 608, 112), coach("passenger", inside=True)),
    "frontier_belt_passenger_outside": Piece((0, 0, 608, 112), coach("passenger")),
    "frontier_belt_luggage": Piece((0, 0, 608, 112), coach("luggage")),
    "frontier_belt_observation": Piece((0, 0, 608, 112), coach("observation")),
    "frontier_belt_rail_span": Piece((0, 0, 512, 700), rail_span),
    "frontier_belt_service_stair": Piece((0, 0, 2296, 800), station_stair, px=1.0),
    "frontier_belt_walk_span": Piece((0, 0, 768, 192), iron_walk),
    "frontier_belt_mileboard": Piece((0, 0, 96, 84), mileboard),
    "frontier_belt_station_house": Piece((0, 0, 1248, 320), station_house),
    "frontier_capital_station_awning": Piece((0, 0, 768, 308), awning),
    "frontier_capital_yard_shed": Piece((0, 0, 624, 328), shed),
    "frontier_capital_pumpworks": Piece((0, 0, 1280, 480), pumpworks),
    "frontier_capital_civic_hall": Piece((0, 0, 1536, 528), civic_hall),
    "frontier_capital_heights": Piece((0, 0, 1536, 528), heights),
}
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
