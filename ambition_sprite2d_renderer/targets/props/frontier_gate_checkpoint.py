"""Draw the Gate Authority's checkpoint at the Iron Road gate in the Western
capital: a watch post, a barrier, a desk for declarations, a board and a banner.

It came by rail in crates and was bolted down on somebody else's street. Each
piece is in its own coordinates; the walk line of the post is y = 0. The places
are those of `generators/frontier/capital.py`.
"""

import math

from ._authority_props_kit import (
    BRONZE, BRONZE_DARK, GOLD, GOLD_LIGHT, IRON, MAROON, NAVY, NAVY_LIGHT, PAL, PAPER, PLAZA_INK as INK, STEEL,
    STEEL_DARK, STEEL_LIGHT, WOOD, WOOD_DARK, outline, paint_layer, rivet, triangle,
)
from ._district_props import Piece, targets

WHITE = (236, 232, 220)
RED = (184, 54, 44)
POST = (160, 96)
RAIL = 38


def _panel(p, x0, y0, x1, y1):
    """A riveted navy sheet with a lit top edge."""
    outline(p, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], NAVY, INK, 1.8)
    p.rect(x0 + 2, y0 + 2, x1 - 2, y0 + 5, NAVY_LIGHT)
    p.rect(x1 - 6, y0 + 5, x1 - 2, y1 - 2, (22, 30, 62))
    for x in (x0 + 6, x1 - 9):
        for y in (y0 + 10, y1 - 7):
            rivet(p, x, y, 1.6)


def watch_post(c, _kit):
    """A box with a deck to stand on, a rail behind it, and a step."""
    w, h = POST

    def draw(p):
        # The rail, behind whoever stands there.
        for x in (8, 56, 104, 152):
            p.rect(x - 2.6, -RAIL, x + 2.6, 0, INK)
            p.rect(x - 1.4, -RAIL + 1, x + 1.2, 0, STEEL)
        for y, t in ((-RAIL, 6), (-RAIL / 2, 4)):
            p.rect(4, y, w - 4, y + t, INK)
            p.rect(5, y + 1, w - 5, y + t - 1.4, STEEL_LIGHT)
        # The legs and the cross braces, open to the wall behind.
        for a, b in ((14, 74), (146, 86)):
            p.line([(a, 12), (b, 72)], 5, INK)
            p.line([(a, 12), (b, 72)], 2.4, STEEL_DARK)
        for x in (10, 150):
            p.rect(x - 6, 6, x + 6, h, INK)
            p.rect(x - 4.4, 6, x + 4.4, h, STEEL)
            p.rect(x - 4.4, 6, x - 2.2, h, STEEL_LIGHT)
            p.rect(x - 10, h - 6, x + 10, h, INK)
            p.rect(x - 8.6, h - 4.8, x + 8.6, h, STEEL_DARK)
        # The shield on the front.
        _panel(p, 40, 18, 120, 76)
        p.ring(80, 48, 20, 2, GOLD)
        triangle(p, 80, 49, 14, GOLD_LIGHT)
        triangle(p, 80, 50, 8, NAVY)
        # The deck.
        outline(p, [(0, 0), (w, 0), (w, 12), (0, 12)], WOOD, INK, 1.8)
        p.rect(1.6, 1.4, w - 1.6, 4, (186, 138, 94))
        for x in range(20, w, 20):
            p.line([(x, 2), (x, 11)], 1, WOOD_DARK)

    paint_layer(c, draw)


def step(c, _kit):
    """A steel box to step up on."""
    def draw(p):
        _panel(p, 1, 8, 63, 48)
        outline(p, [(0, 0), (64, 0), (64, 9), (0, 9)], STEEL, INK, 1.8)
        p.rect(1.6, 1.4, 62.4, 3.6, STEEL_LIGHT)
        for x in range(6, 60, 8):
            p.line([(x, 5), (x + 4, 7)], 1.2, STEEL_DARK)

    paint_layer(c, draw)


def barrier(c, _kit):
    """The barrier with its arm up."""
    def draw(p):
        angle = math.radians(72)
        px, py = 26, 128
        ux, uy = math.cos(angle), -math.sin(angle)
        nx, ny = -uy, ux
        at = lambda along, side: (px + ux * along + nx * side, py + uy * along + ny * side)
        long = 122
        outline(p, [at(-18, -6), at(long, -4), at(long, 4), at(-18, 6)], WHITE, INK, 1.8)
        for n in range(6):
            a = 6 + n * 20
            p.poly([at(a, -5), at(a + 10, -5), at(a + 10, 5), at(a, 5)], RED)
        p.line([at(0, -4), at(long - 2, -2.8)], 1.2, (250, 240, 226))
        # The weight at its short end.
        outline(p, [at(-32, -10), at(-14, -10), at(-14, 10), at(-32, 10)], IRON, INK, 1.8)
        # The stand, over the pivot.
        outline(p, [(12, 176), (16, 116), (36, 116), (40, 176)], NAVY, INK, 1.8)
        p.poly([(14, 174), (18, 118), (21, 118), (18, 174)], NAVY_LIGHT)
        p.ellipse(px, py, 8, 8, INK)
        p.ellipse(px, py, 6, 6, BRONZE)
        p.ellipse(px - 1.4, py - 1.6, 2.2, 2.2, GOLD_LIGHT)
        p.rect(6, 172, 46, 180, INK)
        p.rect(7.4, 173.4, 44.6, 180, STEEL_DARK)

    paint_layer(c, draw)


def desk(c, _kit):
    """The desk for declarations: a stamp, two trays, and only one of them empty."""
    def draw(p):
        _panel(p, 6, 26, 122, 63)
        for x in (48, 82):
            p.line([(x, 32), (x, 60)], 1.2, (22, 30, 62))
        triangle(p, 65, 47, 8, GOLD)
        outline(p, [(0, 18), (128, 18), (128, 27), (0, 27)], WOOD, INK, 1.8)
        p.rect(1.6, 19.4, 126.4, 21.6, (186, 138, 94))
        # The tray for what comes in.
        for n in range(7):
            y = 15 - n * 2.1
            dx = (0, 2, -1, 1, 3, -1, 2)[n]
            p.rect(10 + dx, y - 2, 42 + dx, y, INK)
            p.rect(10.8 + dx, y - 1.7, 41.2 + dx, y - .3, PAPER)
        p.rect(6, 15, 46, 18, STEEL_DARK)
        # The tray for what goes out.
        p.rect(88, 15, 122, 18, STEEL_DARK)
        for x in (88, 120):
            p.rect(x, 9, x + 2, 18, STEEL_DARK)
        # The stamp and its pad.
        p.rect(54, 14, 70, 18, MAROON)
        p.rect(76, 13, 84, 18, INK)
        p.rect(78, 7, 82, 14, WOOD)
        p.ellipse(80, 6, 4, 4, INK)
        p.ellipse(80, 6, 2.8, 2.8, WOOD)

    paint_layer(c, draw)


def board(c, _kit):
    """A navy board in a bronze frame, for the words of a room's sign."""
    def draw(p):
        outline(p, [(1, 1), (247, 1), (247, 33), (1, 33)], BRONZE_DARK, INK, 1.8)
        p.rect(3, 3, 245, 31, BRONZE)
        p.rect(5, 5, 243, 29, NAVY)
        p.rect(5, 5, 243, 7, (22, 30, 62))
        for x in (12, 236):
            triangle(p, x, 18, 4, GOLD)

    paint_layer(c, draw)


def banner(c, _kit):
    """A banner on a rod, with the two hooks that hold the rod to a truss."""
    def draw(p):
        for x in (10, 46):
            p.line([(x, 0), (x, 10)], 3.4, INK)
            p.line([(x, 0), (x, 10)], 1.4, STEEL_LIGHT)
        outline(p, [(8, 11), (48, 11), (48, 118), (28, 132), (8, 118)], NAVY, INK, 1.8)
        for x, tone in ((14, NAVY_LIGHT), (31, NAVY_LIGHT)):
            p.poly([(x, 13), (x + 4, 13), (x + 3, 118), (x, 118)], tone)
        p.poly([(44, 13), (47, 13), (47, 117), (42, 121)], (22, 30, 62))
        p.line([(11, 14), (11, 116), (28, 128), (45, 116), (45, 14)], 1.4, GOLD)
        p.ring(28, 56, 13, 1.8, GOLD)
        triangle(p, 28, 57, 9, GOLD_LIGHT)
        p.rect(2, 7, 54, 13, INK)
        p.rect(3.2, 8.2, 52.8, 11.4, BRONZE)
        for x in (4, 52):
            p.ellipse(x, 10, 3, 3, GOLD)

    paint_layer(c, draw)


def floodlight(c, _kit):
    """A lamp on a post, turned down at the street. A stone puts it out."""
    def draw(p):
        for a, b in (((30, 122), (12, 158)), ((34, 122), (52, 158))):
            p.line([a, b], 6, INK)
            p.line([a, b], 3, STEEL_DARK)
        p.rect(28, 34, 36, 156, INK)
        p.rect(29.4, 34, 34.6, 156, STEEL)
        p.rect(29.4, 34, 31, 156, STEEL_LIGHT)
        p.rect(6, 156, 58, 160, INK)
        # The head: a drum with a hood, and its glass toward the street.
        outline(p, [(12, 12), (46, 4), (54, 30), (20, 40)], NAVY, INK, 2)
        p.poly([(14, 13), (45, 6), (46, 9), (15, 17)], NAVY_LIGHT)
        outline(p, [(18, 34), (53, 25), (57, 37), (23, 47)], BRONZE, INK, 1.8)
        p.poly([(24, 38), (52, 30), (55, 36), (27, 44)], (255, 244, 206))
        p.poly([(27, 39), (40, 35.4), (42, 38), (29, 41.6)], WHITE)
        p.ellipse(32, 27, 5, 5, INK)
        p.ellipse(32, 27, 3.4, 3.4, GOLD)

    paint_layer(c, draw)


def supply_crate(c, _kit):
    """A crate of forms, high enough to be behind."""
    def draw(p):
        outline(p, [(1, 3), (71, 3), (71, 71), (1, 71)], NAVY, INK, 2)
        p.rect(3, 5, 69, 9, NAVY_LIGHT)
        for x in (3, 59):
            p.rect(x, 5, x + 10, 70, STEEL_DARK)
            p.rect(x + 1, 5, x + 3, 70, STEEL)
            for y in (13, 61):
                rivet(p, x + 5, y, 1.7)
        p.rect(18, 24, 54, 52, INK)
        p.rect(19.4, 25.4, 52.6, 50.6, PAPER)
        triangle(p, 36, 34, 6, NAVY)
        for y in (43, 46.5):
            p.rect(24, y, 48, y + 1.3, INK)

    paint_layer(c, draw)


def west_banner(c, _kit):
    """The banner of the nine towns: a wheel with nine spokes on red wool, on
    the hooks that the other one had."""
    red, lit, dark, cream = (164, 66, 46), (196, 96, 62), (118, 42, 36), (244, 226, 184)

    def draw(p):
        for x in (10, 46):
            p.line([(x, 0), (x, 10)], 3.4, INK)
            p.line([(x, 0), (x, 10)], 1.4, STEEL_LIGHT)
        outline(p, [(8, 11), (48, 11), (48, 126), (38, 118), (28, 126), (18, 118), (8, 126)], red, INK, 1.8)
        p.poly([(13, 13), (17, 13), (17, 116), (13, 120)], lit)
        p.poly([(43, 13), (47, 13), (47, 122), (43, 119)], dark)
        for y in (20, 100):
            p.rect(9.4, y, 46.6, y + 4, cream)
        p.ring(28, 58, 15, 2.6, cream)
        for n in range(9):
            a = math.tau * n / 9 - math.pi / 2
            p.line([(28, 58), (28 + 14 * math.cos(a), 58 + 14 * math.sin(a))], 1.6, cream)
        p.ellipse(28, 58, 3.6, 3.6, cream)
        p.ellipse(28, 58, 1.6, 1.6, dark)
        p.rect(2, 7, 54, 13, INK)
        p.rect(3.2, 8.2, 52.8, 11.4, WOOD)

    paint_layer(c, draw)


PIECES = {
    "frontier_ga_floodlight": Piece((0, 0, 64, 160), floodlight),
    "frontier_ga_crate": Piece((0, 0, 72, 72), supply_crate),
    "frontier_west_banner": Piece((0, 0, 56, 134), west_banner),
    "frontier_ga_watch_post": Piece((0, -RAIL - 2, *POST), watch_post),
    "frontier_ga_step": Piece((0, 0, 64, 48), step),
    "frontier_ga_barrier": Piece((0, 0, 72, 180), barrier),
    "frontier_ga_desk": Piece((0, 0, 128, 64), desk),
    "frontier_ga_board": Piece((0, 0, 248, 34), board),
    "frontier_ga_banner": Piece((0, 0, 56, 134), banner),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
