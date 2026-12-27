"""Draw the High Belt: the railway that goes round the planet above the towns.

The rail is at y 720, as on the ground (`frontier_line_train`), so the same
cars run on it. Behind the cars there is only the sky: the belt has one track.
"""

from __future__ import annotations

from ...authoring import western_toon as west
from ._district_props import Piece, targets
from ._toon_pen import toon as piece
from .frontier_slice_props import RAIL

#: The pen gives these pieces their colours and their contour.
PAL = {"accent": west.GOLD}

IRON, IRON_LIGHT = (112, 92, 138), (166, 146, 186)
DEEP = (74, 54, 100)
GLASS = (92, 178, 192)
LAMP = (255, 226, 140)
PLATFORM = 620


def toon(draw):
    return piece(draw, west.INK, west.COOL, west.WARM)


def beam(p, a, b, width, tone=IRON, ink=3.0):
    """A straight iron bar from `a` to `b`, with a lit edge."""
    d = west.poly([a, b])[:-2]
    p.line(d, width + ink * 2, west.INK)
    p.line(d, width, tone)
    p.line(d, width * .28, west.blend(tone, west.WARM, .45))


def rivets(p, xs, y, r=2.4):
    for x in xs:
        p.fill(west.oval(x, y, r), west.blend(IRON, west.INK, .6))


def lantern(p, x, y, r=9):
    p.shape(west.box(x - r * .7, y - r * 1.5, x + r * .7, y - r * .9, 2), west.GOLD, 2, 0, 0)
    p.shape(west.oval(x, y, r, r * 1.1), LAMP, 2.6, (r * .4, 0), (r * .3, r * .3))


def span(p):
    """512 of the belt: the rail, and the girder that carries it. Its two ends
    are alike, so a row of them is one girder."""
    for x in range(0, 512, 128):
        beam(p, (x, 772), (x + 64, 928), 11, DEEP)
        beam(p, (x + 64, 928), (x + 128, 772), 11, DEEP)
    for x in range(0, 513, 128):
        beam(p, (x, 760), (x, 936), 15)
    for x in range(64, 512, 128):
        p.shape(west.oval(x, 926, 19), IRON_LIGHT, 3, (6, 3), 2.4)
        p.fill(west.oval(x, 926, 5), west.INK)
    p.shape(west.box(-9, 922, 521, 948), IRON, 3.4, (0, 8), (0, 4))
    rivets(p, range(16, 512, 32), 936)
    p.shape(west.box(-9, 734, 521, 776), IRON, 3.4, (0, 13), (0, 4))
    p.fill(west.box(-9, 750, 521, 756), west.GOLD)
    rivets(p, range(16, 512, 32), 766)
    for x in range(8, 512, 32):
        p.shape(west.box(x, 725, x + 17, 737), west.WOOD, 2.2, (4, 3), 0)
    p.shape(west.box(-9, RAIL, 521, RAIL + 7), IRON_LIGHT, 2.4, 0, (0, 2.4))
    p.line("M 256,948 V 962", 3.4)
    lantern(p, 256, 974)


def platform(p):
    """The boarding deck of a high station, 1380 long."""
    for x in range(60, 1380, 180):
        beam(p, (x, 712), (x + 46, 646), 8, DEEP)
        beam(p, (x + 92, 712), (x + 46, 646), 8, DEEP)
    p.shape(west.box(2, PLATFORM + 14, 1378, PLATFORM + 34), IRON, 3.2, (0, 7), (0, 3))
    p.fill(west.box(4, PLATFORM + 21, 1376, PLATFORM + 25), west.GOLD)

    def boards():
        for x in range(46, 1380, 46):
            p.line(f"M {x},{PLATFORM} V {PLATFORM + 15}", 2.2)
    p.shape(west.box(0, PLATFORM, 1380, PLATFORM + 15), west.WOOD, 3.2, (0, 5), (0, 4), boards)
    for x in (8, 1364):
        p.shape(west.box(x - 6, PLATFORM + 34, x + 14, RAIL), IRON, 3, (5, 0), 2)


def shed(p):
    """The back of a high station: a glass roof on iron ribs, open at the
    front. The stars show through its panes."""
    x0, x1, spring, crown = 20, 1360, 420, 110
    arch = f"M {x0},{RAIL} V {spring} Q {x0 + 40},{crown} {(x0 + x1) / 2},{crown} Q {x1 - 40},{crown} {x1},{spring} V {RAIL} Z"
    p.fill(arch, GLASS, .20)

    def at(t):
        """The height of the roof at the share `t` of its width."""
        s = min(t, 1 - t) * 2
        # The quadratic's own parameter, from its x.
        a, b = x0 + 40, (x0 + x1) / 2
        x, lo, hi = x0 + (b - x0) * s, 0.0, 1.0
        for _ in range(30):
            u = (lo + hi) / 2
            lo, hi = (u, hi) if (1 - u) ** 2 * x0 + 2 * u * (1 - u) * a + u * u * b < x else (lo, u)
        return (1 - lo) ** 2 * spring + 2 * lo * (1 - lo) * crown + lo * lo * crown
    for k in range(4):
        x = 190 + k * 300
        p.fill(west.poly([(x, RAIL - 60), (x + 60, RAIL - 60), (x + 170, 260), (x + 110, 260)]), west.WARM, .09)
    for y in (300, 420, 540):
        inner = [t / 200 for t in range(201) if at(t / 200) < y]
        a, b = x0 + (x1 - x0) * inner[0], x0 + (x1 - x0) * inner[-1]
        p.line(f"M {a},{y} H {b}", 6)
        p.line(f"M {a},{y} H {b}", 2.6, IRON)
    for n in range(1, 8):
        x = x0 + (x1 - x0) * n / 8
        beam(p, (x, at(n / 8)), (x, RAIL), 9 if n % 2 else 13, DEEP if n % 2 else IRON, 2.6)
    p.line(arch[:-2], 27)
    p.line(arch[:-2], 20, IRON)
    p.line(arch[:-2], 5, west.GOLD)
    # The clock hangs in the middle, over the cars.
    mid = (x0 + x1) / 2
    p.line(f"M {mid - 20},{crown} V 196 M {mid + 20},{crown} V 196", 6)
    p.shape(west.oval(mid, 236, 52), west.GOLD, 4, (11, 6), 4)
    p.shape(west.oval(mid, 236, 40), west.WARM, 3, 0, 0)
    for k, (dx, dy) in enumerate(((0, -33), (33, 0), (0, 33), (-33, 0))):
        p.fill(west.oval(mid + dx, 236 + dy, 3.4), west.INK)
    p.line(f"M {mid},236 V 212 M {mid},236 L {mid + 17},245", 5)
    for x in (x0 + 165, x0 + 502, x1 - 502, x1 - 165):
        p.line(f"M {x},{at((x - x0) / (x1 - x0))} V 332", 3.4)
        lantern(p, x, 348, 14)


def lift(p):
    """The head or the foot of the lift: an iron cage in a frame. The cable
    goes on up from it, or down (`cable`)."""
    p.shape(west.box(14, 704, 196, 720, 2), IRON, 3.4, (0, 5), (0, 3))
    p.shape(west.box(38, 536, 172, 706, 4), DEEP, 3.4, 0, 0)
    p.fill(west.box(54, 566, 156, 704), (44, 28, 62))
    p.shape(west.oval(105, 588, 11), LAMP, 2.4, 0, 3)
    p.fill(west.poly([(97, 596), (113, 596), (146, 702), (64, 702)]), LAMP, .28)
    for x in (54, 80, 130, 156):
        beam(p, (x, 566), (x, 702), 4, west.GOLD, 2)
    for y in (606, 648):
        beam(p, (54, y), (80, y), 4, west.GOLD, 2)
        beam(p, (130, y), (156, y), 4, west.GOLD, 2)
    for x in (30, 180):
        beam(p, (x, 512), (x, 706), 14)
        rivets(p, (x,), 540)
        rivets(p, (x,), 620)
    p.shape(west.box(16, 494, 194, 532, 5), west.CORAL, 3.6, (0, 11), (0, 4))
    p.shape(west.poly([(64, 513), (84, 500), (84, 508), (126, 508), (126, 500), (146, 513), (126, 526), (126, 518), (84, 518), (84, 526)]), west.WARM, 0, 0, 0)
    p.shape(west.oval(105, 476, 26), IRON_LIGHT, 3.6, (8, 5), 3)
    p.shape(west.oval(105, 476, 10), west.GOLD, 2.6, 3, 0)


def cable(p):
    """128 of the lift's cables, to repeat."""
    for x in (12, 28):
        p.line(f"M {x},-9 V 137", 7)
        p.line(f"M {x},-9 V 137", 3, IRON_LIGHT)
    p.shape(west.box(5, 58, 35, 70, 2), west.GOLD, 2.6, (0, 4), 0)


def sun_mill(p):
    """A windmill whose sails are sun cells. It powers the lamps."""
    for a, b in ((60, 116), (200, 144)):
        beam(p, (a, 716), (b, 380), 11)
    for y in (660, 560, 470):
        s = (716 - y) / 336
        beam(p, (60 + 56 * s, y), (200 - 56 * s, y - 44), 6, DEEP, 2.4)
        beam(p, (200 - 56 * s, y), (60 + 56 * s, y - 44), 6, DEEP, 2.4)
    p.shape(west.box(40, 706, 220, 720, 2), IRON, 3.2, (0, 4), (0, 2))
    for k in range(8):
        turn = f' transform="rotate({k * 45 + 11} 130 372)"'
        p.out.append(f"<g{turn}>")
        p.line("M 130,372 V 250", 8)
        p.line("M 130,372 V 250", 3.4, IRON_LIGHT)

        def cells():
            p.line("M 130,244 V 330 M 104,268 H 156 M 106,296 H 154", 2.4, west.blend(west.TURQUOISE, west.WARM, .55))
        p.shape(west.poly([(100, 242), (160, 242), (148, 328), (112, 328)]), (44, 112, 168), 3.2, (7, 0), (4, 4), cells)
        p.out.append("</g>")
    p.shape(west.oval(130, 372, 20), west.GOLD, 3.6, (6, 4), 3)
    p.shape(west.oval(130, 372, 7), west.CORAL, 2.4, 0, 0)


def bunker(p):
    """The coaling stage: a bin on legs over the track, heaped with coal, and
    the chute that fills a tender. A coal wagon stands under it."""
    for x in (50, 330):
        beam(p, (x, 300), (x, 716), 18)
        p.shape(west.box(x - 26, 704, x + 26, 720, 2), IRON, 3.2, (0, 4), 0)
    beam(p, (50, 470), (110, 390), 10, DEEP)
    beam(p, (330, 470), (270, 390), 10, DEEP)
    p.puffs([(80, 168, 26), (122, 152, 32), (170, 138, 36), (222, 146, 34), (268, 160, 28), (306, 172, 22), (196, 160, 30)], (74, 58, 92), 4, 2.4, .10)

    def staves():
        for x in range(56, 350, 42):
            p.line(f"M {x},172 V 340", 3, west.blend(west.CORAL, west.INK, .5))
        p.fill(west.box(0, 236, 400, 254), west.GOLD)
    p.shape(west.poly([(22, 176), (358, 176), (358, 290), (262, 384), (118, 384), (22, 290)]), west.CORAL, 5, (22, 8), (6, 6), staves)
    p.shape(west.box(12, 162, 368, 184, 3), IRON, 4, (0, 7), (0, 3))
    p.shape(west.poly([(150, 382), (230, 382), (222, 428), (158, 428)]), IRON, 4, (12, 0), 3)
    p.shape(west.poly([(162, 426), (218, 426), (206, 452), (174, 452)]), DEEP, 3.4, (8, 0), 0)
    lantern(p, 50, 286, 12)
    lantern(p, 330, 286, 12)


PIECES = {
    "frontier_high_span": Piece((0, 716, 512, 988), toon(span), px=2.0),
    "frontier_high_platform": Piece((0, 612, 1380, 720), toon(platform), px=2.0),
    "frontier_high_shed": Piece((0, 90, 1380, 720), toon(shed), px=1.5),
    "frontier_high_lift": Piece((0, 440, 210, 720), toon(lift), px=2.0),
    "frontier_high_cable": Piece((0, 0, 40, 128), toon(cable), px=2.0, body=(0, 0, 40, 128)),
    "frontier_high_sun_mill": Piece((0, 236, 260, 720), toon(sun_mill), px=2.0),
    "frontier_high_bunker": Piece((0, 96, 380, 720), toon(bunker), px=2.0),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
