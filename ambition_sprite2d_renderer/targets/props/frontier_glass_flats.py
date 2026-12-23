"""Draw Glass Flats: panes of sand that lightning melted to glass, the columns
that hold them up, the cave below, and the hoist of the people who quarry it.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/glass_flats.py`. The hoist's pane is the moving
platform that `platform_looks.ron` lays it on.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_red_mesa import _beds
from .frontier_slice_props import PAL, PLANK, PLANK_DARK, RAIL_IRON

GLASS, GLASS_LIGHT, GLASS_DARK = (122, 178, 164), (214, 244, 230), (62, 112, 110)
SAND, SAND_LIGHT, SAND_DARK = (196, 150, 104), (232, 198, 150), (128, 88, 66)
ARC, ARC_CORE = (120, 214, 255), (240, 252, 255)
INK = (34, 38, 44)
CLOTH = (170, 62, 46)

#: The hoist: its frame, its pane `(x0, x1, y)`, and the height of the pulley
#: over the pane. The cable goes through the pulley.
HOIST = (160, 112)
HOIST_PANE = (16, 144, 90)
PULLEY = 72


def _shine(c, area, tag, count):
    """Slanted streaks of light on glass."""
    rng = c.rand("shine", tag)
    width, height = float(c.x.max()), float(c.y.max())
    streaks = [(rng.uniform(0, width), rng.uniform(5, 16)) for _ in range(count)]
    c.put(area * c.mask(lambda p: [p.poly([(x, 0), (x + w, 0), (x + w - height * .7, height), (x - height * .7, height)]) for x, w in streaks]), GLASS_LIGHT, .42)


def pane(c, _kit):
    """One pane of the flats, thin enough to break under a body that stands on it."""
    w, h = 144, 16
    edge = [(0, 1), (w, 1), (w, 9), (w - 9, 15), (96, 12), (61, 16), (28, 12), (6, 15), (0, 9)]
    c.put(c.mask(lambda p: p.poly(edge)), INK)
    body = c.mask(lambda p: p.poly([(1.5, 2.5), (w - 1.5, 2.5), (w - 2, 8), (w - 10, 13), (96, 10), (61, 14), (28, 10), (7, 13), (1.5, 8)]))
    c.put(body, GLASS)
    c.tone(body * np.clip((c.y - 3) / 12, 0, 1), -.4)
    _shine(c, body, "pane", 6)
    c.put(c.mask(lambda p: p.line([(2, 3), (w - 2, 3)], 2)), GLASS_LIGHT)
    cracks = [[(38, 4), (46, 8), (43, 12)], [(46, 8), (55, 9)], [(103, 4), (97, 7), (101, 11)], [(97, 7), (88, 8)]]
    c.put(c.mask(lambda p: [p.line(crack, 1.1) for crack in cracks]), INK, .7)


def column(c, _kit):
    """A fulgurite: the tube that a bolt melted down through the sand. It
    stands bare where the sand has blown away, with a flat glass head."""
    w, h = 80, 464
    rng = c.rand("column")
    left, right = [], []
    for y in range(14, h + 1, 18):
        k = (y - 14) / (h - 14)
        mid, half = 40 + 5 * math.sin(k * 9) + 2.5 * math.sin(k * 23), 10 + 5 * k + rng.uniform(-2, 3)
        left.append((mid - half, y))
        right.append((mid + half, y))
    branches = [[(40, y), (40 + side * 20, y + 16), (40 + side * 31, y + 40)] for y, side in ((92, 1), (170, -1), (262, 1), (330, -1))]
    outline = c.mask(lambda p: [p.poly([*left, *reversed(right)]), *(p.line(limb, 13) for limb in branches)])
    c.put(c.soften(outline, 1.4) > .12, INK)
    c.put(outline, SAND)
    c.tone(outline * np.clip((c.x - 36) / 22, -1, 1), -.32)
    c.tone(outline * (c.noise("crust", 12, 60, 3) - .5), .55)
    grains = [(40 + rng.gauss(0, 11), rng.uniform(16, h)) for _ in range(150)]
    c.put(outline * c.mask(lambda p: [p.ellipse(x, y, 1.5) for x, y in grains]), SAND_LIGHT, .8)
    # Where the crust has come off, the glass of the tube is seen.
    for y, tall in ((52, 60), (142, 44), (222, 84), (352, 70)):
        x = 40 + 5 * math.sin((y - 14) / (h - 14) * 9)
        window = [(x - 5, y), (x + 5, y + 6), (x + 7, y + tall * .6), (x + 1, y + tall), (x - 6, y + tall * .5)]
        c.put(c.mask(lambda p: p.line([*window, window[0]], 2.6)), SAND_DARK)
        c.put(c.mask(lambda p: p.poly(window)), GLASS)
        c.put(c.mask(lambda p: p.line([(x - 2, y + 5), (x - 3, y + tall * .6)], 2)), GLASS_LIGHT)
    head = [(20, 1), (60, 1), (58, 14), (50, 26), (30, 26), (22, 14)]
    c.put(c.mask(lambda p: p.line([*head, head[0]], 4)), INK)
    c.put(c.mask(lambda p: p.poly(head)), GLASS)
    c.put(c.mask(lambda p: p.poly([(24, 12), (56, 12), (50, 24), (30, 24)])), GLASS_DARK, .7)
    c.put(c.mask(lambda p: p.line([(21, 3), (59, 3)], 2.6)), GLASS_LIGHT)


def shards(tag):
    """A bed of broken panes, on edge."""

    def draw(c, _kit):
        w, h = 160, 40
        rng = c.rand("shards", tag)
        blades = []
        for n in range(26):
            x = 6 + (w - 12) * n / 25 + rng.uniform(-3, 3)
            blades.append((x, rng.uniform(12, h - 3), rng.uniform(5, 10), rng.uniform(-8, 8)))
        for near, group in enumerate((blades[::2], blades[1::2])):
            for x, tall, half, lean in group:
                blade = [(x - half, h), (x + lean, h - tall), (x + half * .8, h)]
                c.put(c.mask(lambda p: p.line([*blade, blade[0]], 2.4)), INK)
                c.put(c.mask(lambda p: p.poly(blade)), GLASS if near else GLASS_DARK)
                c.put(c.mask(lambda p: p.poly([(x - half, h), (x + lean, h - tall), (x - half * .2, h)])), GLASS_LIGHT, .75 if near else .35)

    return draw


def spark(c, _kit, t):
    """A ball of the charge that is still in the glass."""
    beat = c.rand("spark", int(t * 8))
    c.put(c.mask(lambda p: p.ellipse(24, 24, 15), blur=6), ARC, .7)
    arms = []
    for n in range(7):
        a = math.tau * (n / 7 + t * .5) + beat.uniform(-.3, .3)
        reach = beat.uniform(15, 23)
        bend = a + beat.uniform(-.5, .5)
        arms.append([(24, 24), (24 + 9 * math.cos(bend), 24 + 9 * math.sin(bend)), (24 + reach * math.cos(a), 24 + reach * math.sin(a))])
    c.put(c.mask(lambda p: [p.line(arm, 4) for arm in arms]), ARC)
    c.put(c.mask(lambda p: [p.line(arm, 1.7) for arm in arms]), ARC_CORE)
    c.put(c.mask(lambda p: p.ellipse(24, 24, 7.5 + 1.2 * math.sin(t * math.tau))), ARC_CORE)


def _veins(c, wall, w, h, tag, count):
    """Lightning's marks in the rock: branching veins of glass."""
    rng = c.rand("veins", tag)
    limbs = []
    for _ in range(count):
        x, y, a = rng.uniform(0, w), -4.0, math.pi / 2
        while y < h * rng.uniform(.75, 1.1):
            a = math.pi / 2 + rng.uniform(-.9, .9)
            step = rng.uniform(16, 40)
            nx, ny = x + step * math.cos(a), y + step * math.sin(a)
            limbs.append(((x, y), (nx, ny), 5.5 * (1 - .6 * max(0, y) / h)))
            if rng.random() < .3:
                side = a + rng.choice((-1, 1)) * rng.uniform(.6, 1.1)
                limbs.append(((x, y), (x + step * 1.3 * math.cos(side), y + step * 1.3 * math.sin(side)), 2.4))
            x, y = nx, ny
    c.put(wall * c.mask(lambda p: [p.line([a, b], width + 3) for a, b, width in limbs]), INK, .5)
    c.put(wall * c.mask(lambda p: [p.line([a, b], width) for a, b, width in limbs]), GLASS, .85)
    c.put(wall * c.mask(lambda p: [p.line([(a[0] - 1, a[1]), (b[0] - 1, b[1])], width * .35) for a, b, width in limbs]), GLASS_LIGHT, .8)


def pit_back(w, tag):
    """The far wall of a pit under the panes, with their light on it, and of the
    well in its floor."""

    def draw(c, _kit):
        h = 480
        wall, _ = _beds(c, w, h)
        c.tone(wall * np.clip(c.y / h, 0, 1), -.42)
        c.tone(wall, -.12)
        _veins(c, wall, w, h, tag, max(3, w // 190))
        rng = c.rand("shafts", tag)
        beams = [(x + rng.uniform(-20, 20), rng.uniform(34, 70)) for x in range(60, w, 176)]
        c.light(wall * c.mask(lambda p: [p.poly([(x, 0), (x + b, 0), (x + b - 120, h), (x - 170, h)]) for x, b in beams], blur=9) * np.clip(1 - c.y / h, 0, 1), GLASS_LIGHT, .38)

    return draw


def cave_back(tag):
    """The far wall of the cave that the bolts met in."""

    def draw(c, _kit):
        w, h = 464, 128
        wall, _ = _beds(c, w, h)
        c.tone(wall, -.34)
        _veins(c, wall, w, h, tag, 4)
        c.light(wall * np.clip(1 - np.hypot(c.x - w / 2, (c.y - 40) * 1.6) / 190, 0, 1), ARC, .22)

    return draw


def store_back(c, _kit):
    """The far wall of the glass cutters' store: panes in racks, and lower down
    the wall of the way in from the cave."""
    w, h, foot = 352, 176, 128
    wall, _ = _beds(c, w, h)
    c.tone(wall, -.28)
    c.light(wall * np.clip(1 - np.hypot(c.x - 150, c.y - 26) / 150, 0, 1), (255, 190, 110), .45)
    for x in (208, 272):
        c.put(c.mask(lambda p: [p.rect(x - 4, 44, x + 60, foot), p.rect(x + 3, 51, x + 53, foot - 6)]), INK)
        for n in range(6):
            left = x + 5 + n * 8
            c.put(c.mask(lambda p: p.poly([(left, 58), (left + 5, 52), (left + 5, foot - 8), (left, foot - 6)])), GLASS if n % 2 else GLASS_DARK)
            c.put(c.mask(lambda p: p.line([(left + 1, 60), (left + 1, foot - 10)], 1.2)), GLASS_LIGHT)
        c.put(c.mask(lambda p: [p.rect(x - 2, foot - 8, x + 58, foot - 2), p.rect(x - 2, 46, x + 2, foot), p.rect(x + 54, 46, x + 58, foot)]), PLANK)


def wall_of_glass(c, _kit):
    """A clouded sheet that closes the store."""
    w, h = 48, 128
    c.put(c.mask(box(4, 0, 44, h)), INK)
    sheet = c.mask(box(7, 0, 41, h))
    c.put(sheet, GLASS_DARK)
    c.tone(sheet * (c.noise("cloud", 4, 11, 3) - .4), .6)
    _shine(c, sheet, "wall", 4)
    c.put(c.mask(lambda p: [p.line([(24, 60), (12, 36), (15, 14)], 1.6), p.line([(24, 60), (37, 44), (35, 22)], 1.6), p.line([(24, 60), (33, 86), (28, 112)], 1.6),
                            p.line([(24, 60), (11, 78)], 1.6)]), GLASS_LIGHT)


def hoist(c, _kit):
    """A pane in a cradle under a pulley, big enough to stand on."""
    x0, x1, y = HOIST_PANE
    mid, top = (x0 + x1) / 2, y - PULLEY
    ropes = [[(x0 + 8, y + 4), (mid, top + 10)], [(x1 - 8, y + 4), (mid, top + 10)]]
    c.put(c.mask(lambda p: [p.line(rope, 4.4) for rope in ropes]), INK)
    c.put(c.mask(lambda p: [p.line(rope, 2.2) for rope in ropes]), (206, 176, 128))
    c.put(c.mask(lambda p: p.ellipse(mid, top, 13)), INK)
    c.put(c.mask(lambda p: p.ellipse(mid, top, 10.5)), RAIL_IRON)
    c.put(c.mask(lambda p: p.ring(mid, top, 7, 2)), scale(RAIL_IRON, 1.5))
    c.put(c.mask(lambda p: p.ellipse(mid, top, 2.6)), INK)
    c.put(c.mask(box(x0 - 2, y - 1, x1 + 2, y + 17)), INK)
    glass = c.mask(box(x0, y, x1, y + 9))
    c.put(glass, GLASS)
    _shine(c, glass, "hoist", 5)
    c.put(c.mask(lambda p: p.line([(x0, y + 1), (x1, y + 1)], 2)), GLASS_LIGHT)
    c.put(c.mask(box(x0, y + 10, x1, y + 15)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, y + 1, x + 7, y + 15) for x in (x0 + 5, x1 - 12)]), PLANK_DARK)
    c.put(c.mask(lambda p: p.poly([(mid - 2, y + 15), (mid + 14, y + 15), (mid + 11, y + 21), (mid + 1, y + 21)])), CLOTH)


#: The hoist's cable: from its stake in the road to the mast on the tower.
CABLE = (816, 720)
CABLE_ENDS = ((24, 684), (770, 24))


def cable(c, _kit):
    """The hoist's cable, the stake at its foot and the mast at its head."""
    (ax, ay), (bx, by) = CABLE_ENDS
    c.put(c.mask(lambda p: p.line([(bx + 6, CABLE[1] - 548), (bx + 2, by - 14)], 11)), INK)
    c.put(c.mask(lambda p: p.line([(bx + 6, CABLE[1] - 549), (bx + 2, by - 12)], 7)), PLANK)
    c.put(c.mask(lambda p: p.line([(ax - 6, CABLE[1]), (ax + 3, ay - 12)], 12)), INK)
    c.put(c.mask(lambda p: p.line([(ax - 6, CABLE[1] - 1), (ax + 3, ay - 10)], 8)), PLANK)
    c.put(c.mask(lambda p: p.line([(ax, ay), (bx, by)], 4)), INK)
    c.put(c.mask(lambda p: p.line([(ax, ay), (bx, by)], 1.8)), (170, 160, 150))
    for x, y in ((ax, ay), (bx, by)):
        c.put(c.mask(lambda p: p.ellipse(x, y, 7)), INK)
        c.put(c.mask(lambda p: p.ellipse(x, y, 4.4)), RAIL_IRON)


def rack(c, _kit):
    """Panes cut and tied, ready for the train."""
    w, h = 176, 104
    for n in range(5):
        x = 26 + n * 15
        sheet = [(x, h - 10), (x + 30, 10), (x + 74, 10), (x + 44, h - 10)]
        c.put(c.mask(lambda p: p.line([*sheet, sheet[0]], 4)), INK)
        area = c.mask(lambda p: p.poly(sheet))
        c.put(area, GLASS if n % 2 else GLASS_DARK)
        c.put(area * c.mask(lambda p: p.poly([(x + 12, h - 10), (x + 42, 10), (x + 52, 10), (x + 22, h - 10)])), GLASS_LIGHT, .5)
    c.put(c.mask(lambda p: [p.rect(6, h - 13, w - 6, h), p.poly([(148, h - 12), (158, h - 12), (168, 26), (158, 26)]), p.poly([(12, h - 12), (22, h - 12), (22, h - 34), (12, h - 34)])]), INK)
    c.put(c.mask(lambda p: [p.rect(8, h - 11, w - 8, h - 2), p.poly([(150, h - 11), (156, h - 11), (165, 29), (159, 29)]), p.rect(14, h - 32, 20, h - 11)]), PLANK)
    c.put(c.mask(lambda p: p.line([(16, h - 26), (92, h - 34), (161, h - 44)], 2.6)), CLOTH)


def glaze(tag):
    """The skin of glass on the ground between the pits."""

    def draw(c, _kit):
        w, h = 224, 20
        rng = c.rand("glaze", tag)
        foot = [(x, 9 + rng.uniform(-3, 8)) for x in range(w, -1, -14)]
        area = c.mask(lambda p: p.poly([(0, 4), (10, 2), (w - 12, 2), (w, 4), *foot]))
        c.put(c.soften(area, .8) > .2, INK, .75)
        c.put(area, GLASS)
        c.tone(area * np.clip((c.y - 4) / 12, 0, 1), -.35)
        _shine(c, area, ("glaze", tag), 7)
        c.put(c.mask(lambda p: p.line([(3, 4), (12, 3), (w - 14, 3), (w - 3, 4)], 1.8)), GLASS_LIGHT)

    return draw


PIECES = {
    "frontier_glass_pane": Piece((0, 0, 144, 16), pane),
    "frontier_glass_column": Piece((0, 0, 80, 464), column),
    **{f"frontier_glass_shards_{n}": Piece((0, 0, 160, 40), shards(n)) for n in (1, 2)},
    "frontier_glass_spark": Piece((0, 0, 48, 48), spark, px=2.0, frames=8, frame_ms=60),
    "frontier_glass_pit_west": Piece((0, 0, 848, 480), pit_back(848, "west")),
    "frontier_glass_pit_east": Piece((0, 0, 1024, 480), pit_back(1024, "east")),
    **{f"frontier_glass_cave_{n}": Piece((0, 0, 464, 128), cave_back(n)) for n in (1, 2)},
    "frontier_glass_store": Piece((0, 0, 352, 176), store_back),
    "frontier_glass_wall": Piece((0, 0, 48, 128), wall_of_glass),
    "frontier_glass_hoist": Piece((0, 0, *HOIST), hoist, px=2.0),
    "frontier_glass_cable": Piece((0, 0, *CABLE), cable),
    "frontier_glass_rack": Piece((0, 0, 176, 104), rack),
    **{f"frontier_glass_glaze_{n}": Piece((0, 0, 224, 20), glaze(n)) for n in (1, 2)},
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
