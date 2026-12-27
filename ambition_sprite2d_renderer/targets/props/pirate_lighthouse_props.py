"""The Lighthouse Point (`pirate_lighthouse_point`, PvN dimension): out of
the Pirate Port, east of the Wreckers' Reef: the honest light, which the
wreckers would like out.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/pirate_port/make_specs.py` (`point`): the
rock (y 960), the tower (x 900..1100 at its foot, 940..1060 under the
gallery), its stair landings inside (LANDINGS: x0, x1, y), the gallery (x
860..1140, y 400), all walked on.

- `point_lighthouse`: the tower in red and white bands, cut away to show
  its stair inside (each landing a plank on brackets), the gallery and its
  rail, the lamp room's glass and the great lens, its two beams.
- `point_light_cloth`: the tarred cloth that the wreckers have hung over the
  east side of the lamp. `point_light_beam`: the beam to the east, which is
  there when the cloth is off.
- `point_landing` and `point_longboat`: how the wreckers came: a jetty in the
  sea (y 1104) under the oil deck, the steps from it up to the deck, and
  their boat.
- `point_cottage`: the keeper's cottage, whitewashed, slate and a smoking
  chimney, a lit window, a garden of cabbages behind a wall, a bench.

Animations: ``idle``, 1 frame each, and more for the parts that move. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import INK, Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import edge_line
from .pirate_port_props import PAL, PLANK, PLANK_DARK, PLANK_LIGHT, SEA_GREEN, TIMBER, barrel, deck_edge, post

G = 960
TOWER = (900, 1100, 940, 1060)
GALLERY = (860, 1140, 400)
#: The stair inside the tower: landings zigzagging up (x0, x1, y).
LANDINGS = ((930, 1000, 880), (1000, 1070, 800), (935, 1005, 720), (995, 1065, 640), (940, 1010, 560), (990, 1060, 480))
OIL_STEP = (1120, 1216, 896)
WATCH_DECK = (1152, 1520, 832)
#: The sea round the rocks, the wreckers' landing in it (x0, x1, y), and the
#: rock and the steps from its east end up to the oil deck.
SEA, SEA_FLOOR = 1104, 1248
LANDING = (1136, 1456, 1072)
EAST_ROCK = (1456, 1008)
EAST_STEPS = ((1536, 1584, 944), (1520, 1584, 888))
#: The tower's rock ends here; the deck's first post stands on it.
ROCK_END = 1136
RED = (190, 50, 44)
WHITE = (236, 232, 222)
INSIDE = (60, 52, 50)
GLASS = (200, 230, 240)
LAMP = (255, 236, 160)
SLATE = (70, 76, 86)


def tower_x(y):
    """The tower's two sides at height y (from its foot to the gallery)."""
    b0, b1, t0, t1 = TOWER
    f = (G - y) / (G - GALLERY[2])
    return b0 + (t0 - b0) * f, b1 + (t1 - b1) * f


def watch_deck(c):
    """Draw the open oil deck and its lower platform."""
    left, right, top = WATCH_DECK
    for x, foot in ((1172, LANDING[2]), (1328, LANDING[2]), (1500, EAST_ROCK[1])):
        post(c, x, top, foot, 8, TIMBER)
        c.put(c.mask(lambda p: p.line([(x, top + 42), (x + 20, top + 8)], 4)), TIMBER)
    c.put(c.mask(lambda p: (
        p.rect(left + 14, top - 26, right - 12, top - 23),
        [p.rect(x, top - 23, x + 3, top) for x in range(left + 14, right - 12, 26)],
    )), (56, 77, 75))
    c.put(c.mask(box(left, top, right, top + 12)), SEA_GREEN)
    deck_edge(c, left, right, top, (107, 156, 141))
    barrel(c, 1246, top, 12, 28)
    barrel(c, 1280, top, 14, 32)
    left, right, top = OIL_STEP
    for x, foot in ((1130, G), (1205, LANDING[2])):
        post(c, x, top, foot, 6, TIMBER)
    c.put(c.mask(box(left, top, right, top + 10)), PLANK)
    deck_edge(c, left, right, top, PLANK_LIGHT)


def lighthouse(c, k):
    b0, b1, t0, t1 = TOWER
    gy = GALLERY[2]
    shell = c.mask(lambda p: p.poly([(b0, G), (b1, G), (t1, gy), (t0, gy)]))
    # Bands of red and white, the cut-away inside dark between its walls.
    c.put(shell, WHITE)
    c.put(shell * c.mask(lambda p: [p.rect(b0 - 20, y, b1 + 20, y + 70) for y in range(gy + 70, G, 140)]), RED)
    c.tone(shell * np.clip((c.x - (b0 + b1) / 2) / 100, -1, 1), -0.2)
    inner = c.mask(lambda p: p.poly([(b0 + 18, G), (b1 - 18, G), (t1 - 14, gy + 20), (t0 + 14, gy + 20)]))
    c.put(inner, INSIDE)
    c.put(inner * c.mask(lambda p: [p.rect(b0, y, b1, y + 1.2) for y in range(gy + 30, G, 22)]), scale(INSIDE, 0.8))
    # The landings: planks on brackets, a rail on the open side.
    for x0, x1, y in LANDINGS:
        c.put(c.mask(box(x0, y, x1, y + 8)), PLANK)
        edge_line(c, x0, x1, y, mix(PLANK, (255, 240, 210), 0.3), 2)
        c.put(c.mask(lambda p: p.poly([(x0 + 6, y + 8), (x0 + 16, y + 8), (x0 + 6, y + 22)]) if x0 < (b0 + b1) / 2 - 10 else p.poly([(x1 - 6, y + 8), (x1 - 16, y + 8), (x1 - 6, y + 22)])), PLANK_DARK)
    # A window or two, lit, and the door at the foot.
    for y in (820, 640):
        c.put(c.mask(box(990, y, 1010, y + 26)), LAMP)
    c.put(c.mask(lambda p: (p.rect(980, G - 60, 1020, G), p.ellipse(1000, G - 60, 20, 10))), (60, 40, 30))
    # The gallery and its rail, the lamp room's glass, the lens, the beams.
    gx0, gx1, _ = GALLERY
    c.put(c.mask(box(gx0, gy, gx1, gy + 12)), (50, 50, 56))
    edge_line(c, gx0, gx1, gy, (120, 120, 130), 3)
    c.put(c.mask(lambda p: (p.rect(gx0, gy - 30, gx1, gy - 27), [p.rect(x, gy - 30, x + 2, gy) for x in range(gx0, gx1 + 1, 20)])), (50, 50, 56))
    lr0, lr1, lt = 950, 1050, gy - 110
    c.put(c.mask(box(lr0, lt, lr1, gy)), GLASS, 0.5)
    c.put(c.mask(lambda p: [p.rect(x, lt, x + 3, gy) for x in range(lr0, lr1 + 1, 25)]), (50, 50, 56))
    c.put(c.mask(lambda p: p.poly([(lr0 - 10, lt), (lr1 + 10, lt), (1000, lt - 40)])), RED)
    c.put(c.mask(lambda p: p.ellipse(1000, lt - 44, 6)), (50, 50, 56))
    c.put(c.mask(lambda p: p.ellipse(1000, gy - 55, 26, 34)), LAMP)
    c.put(c.mask(lambda p: [p.rect(974, y, 1026, y + 2) for y in range(gy - 86, gy - 22, 8)]), mix(LAMP, (255, 255, 255), 0.5))
    # The beams: soft light laid over the sky (a light over nothing shows
    # nothing, so they are painted, faint).
    # The one to the east is `point_light_beam`: the wreckers have shut it.
    beams = c.mask(lambda p: p.poly([(974, gy - 70), (974, gy - 40), (440, gy - 10), (440, gy - 140)]), blur=14)
    c.put(beams * np.clip(1 - np.abs(c.x - 1000) / 560, 0, 1), LAMP, 0.3)
    c.light(c.mask(lambda p: p.ellipse(1000, gy - 55, 80), blur=24), LAMP, 0.5)
    watch_deck(c)


def light_beam(c, k):
    """The beam to the east, over the reef's rocks: it is there when the cloth
    is off."""
    gy = GALLERY[2]
    beam = c.mask(lambda p: p.poly([(1026, gy - 70), (1026, gy - 40), (1560, gy - 10), (1560, gy - 140)]), blur=6)
    # Strong: it is what the climb gives back, on a pale sky.
    c.put(beam * np.clip(1 - np.abs(c.x - 1000) / 580, 0, 1), LAMP, 0.9)


CLOTH, CLOTH_DARK = (58, 54, 72), (38, 34, 48)


def light_cloth(c, k):
    """The tarred cloth that the wreckers have hung over the east side of the
    lamp, its rope, and their pot of tar."""
    gy = GALLERY[2]
    cloth = c.mask(lambda p: p.poly([(988, gy - 122), (1030, gy - 126), (1062, gy - 112), (1068, gy - 60), (1060, gy - 22), (1046, gy - 30), (1034, gy - 14),
                                     (1020, gy - 26), (1008, gy - 12), (996, gy - 28), (992, gy - 70)]))
    c.put(cloth, CLOTH)
    c.put(cloth * c.mask(lambda p: [p.line([(x, gy - 124), (x + 5, gy - 70), (x + 1, gy - 14)], 2.4) for x in (1000, 1016, 1032, 1048)]), CLOTH_DARK)
    c.tone(cloth * np.clip((c.x - 1010) / 60, 0, 1), -0.2)
    c.put(cloth * c.mask(lambda p: p.poly([(1010, gy - 82), (1028, gy - 84), (1029, gy - 66), (1011, gy - 64)])), (122, 92, 82))
    c.put(c.mask(lambda p: p.line([(1064, gy - 84), (1096, gy - 40), (1108, gy - 28)], 1.8)), (176, 146, 98))
    c.put(c.mask(lambda p: p.line([(986, gy - 100), (1066, gy - 92)], 1.8)), (176, 146, 98))


def landing(c, k):
    """The wreckers' landing under the oil deck: a jetty of stolen planks on
    piles, and the way up its east end to the deck."""
    x0, x1, y = LANDING
    for x in (1164, 1240, 1316, 1392, 1444):
        post(c, x, y, SEA_FLOOR, 9, TIMBER)
    c.put(c.mask(lambda p: [p.line([(a, y + 44), (a + 70, y + 12)], 3.4) for a in (1168, 1320)]), TIMBER)
    c.put(c.mask(box(x0, y, x1, y + 10)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.4, y + 10) for x in range(x0 + 14, x1, 19)]), PLANK_DARK)
    deck_edge(c, x0, x1, y, PLANK_LIGHT)
    # The steps: planks on brackets in the rock, and props under them.
    for (a, b, top), foot in zip(EAST_STEPS, (EAST_ROCK[1], EAST_ROCK[1])):
        post(c, a + 8, top, foot, 6, TIMBER)
        c.put(c.mask(lambda p: p.line([(a + 8, top + 34), (a + 34, top + 8)], 3.4)), TIMBER)
        c.put(c.mask(box(a, top, b, top + 10)), PLANK)
        deck_edge(c, a, b, top, PLANK_LIGHT)
    # What they brought: a barrel of tar, a coil, and a false light in its box.
    barrel(c, 1186, y, 18, 30)
    c.put(c.mask(lambda p: [p.ellipse(1220, y - 4 - i * 4, 14 - i, 3.4) for i in range(3)]), (176, 146, 98))
    c.put(c.mask(lambda p: [p.ellipse(1220, y - 5 - i * 4, 8 - i, 1.6) for i in range(3)]), (112, 86, 56))


def longboat(c, k):
    """The wreckers' boat at the landing, her oars in, and her name
    painted out."""
    x0, x1, y = 1250, 1420, 1062
    shape = c.mask(lambda p: p.poly([(x0 - 8, y - 14), (x0 + 14, y - 2), (x1 - 18, y - 2), (x1 + 8, y - 18), (x1 - 10, y + 34), (x1 - 34, y + 48), (x0 + 34, y + 48), (x0 + 10, y + 32)]))
    c.put(shape, PLANK_DARK)
    c.put(shape * c.mask(lambda p: [p.rect(x0 - 20, yy, x1 + 20, yy + 1.6) for yy in range(int(y) + 8, int(y) + 48, 9)]), scale(PLANK_DARK, 0.6))
    c.put(shape * c.mask(box(x0 - 20, y - 20, x1 + 20, y + 4)), RED)
    c.put(shape * c.mask(box(x0 + 40, y + 12, x0 + 96, y + 26)), (34, 30, 38))
    c.put(c.mask(lambda p: [p.line([(x0 + 30, y - 6 - i * 4), (x1 - 34, y - 16 - i * 4)], 2.6) for i in range(2)]), PLANK_LIGHT)


def cottage_smoke(pen, t):
    """The smoke of the cottage. (0, 0) is the middle of the chimney's mouth."""
    TL.smoke(pen, t, (0, 3), (46, -78), (6, 15), count=9, look=TL.WOOD, ink=1.8, seed=11)


def cottage(c, k):
    """The keeper's house, from the parts of the port: a stone foot, limewashed
    walls, slates, a lit window, a door, and the kitchen garden by it."""
    x0, x1, ridge = 380, 660, G - 160
    k.ground = G
    k.chimney(x1 - 70, G - 116, 24, 54, (150, 92, 76))
    k.wall(x0, G - 110, x1, G, WHITE, "plaster", "cottage")
    k.wall(x0, G - 20, x1, G, PAL["stone"], "stone", "cottage_foot")
    k.hipped(x0, x1, G - 108, G - 108 - ridge, SLATE, "slate", overhang=18, inset=0.2, tag="cottage_roof")
    k.eave_shade(x0, x1, G - 106, 10)
    k.window(x0 + 60, G - 82, 38, 38, shutters=(52, 92, 116), lit=0.9, frame=TIMBER, flowers=(214, 84, 78), tag="cottage_window")
    k.window(x1 - 44, G - 82, 30, 38, lit=0.9, frame=TIMBER, tag="cottage_window_2")
    k.door(x0 + 158, 40, 78, (44, 82, 104), arch=False, tag="cottage_door")
    # The garden: a wall of field stones under flat caps, and cabbages behind it.
    rng = c.rand("cabbages")
    for i, x in enumerate(range(216, 362, 24)):
        y = G - 38 - rng.uniform(0, 3)
        c.put(c.mask(lambda p, x=x, y=y: [p.ellipse(x + dx, y + dy, rx, 8) for dx, dy, rx in ((-7, 3, 8), (7, 3, 8), (0, 0, 9))]), (72, 116, 70))
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 7.4, 7)), (122, 168, 98))
        c.put(c.mask(lambda p, x=x, y=y: (p.line([(x, y + 6), (x, y - 5)], 1.1), p.line([(x, y + 1), (x - 5, y - 3)], .9), p.line([(x, y + 1), (x + 5, y - 3)], .9))), (190, 214, 156))
    k.wall(200, G - 30, 370, G, (142, 136, 124), "stone", "garden")
    c.put(c.mask(lambda p: [p.rect(x, G - 34, min(x + 27, 374), G - 28) for x in range(196, 374, 29)]), PAL["stone_light"])
    # The bench: a plank seat and back on two trestles.
    c.put(c.mask(lambda p: [p.poly([(x, G - 22), (x + 6, G - 22), (x + 9, G), (x + 3, G)] if side else [(x, G - 22), (x + 6, G - 22), (x + 3, G), (x - 3, G)]) for x, side in ((108, 0), (166, 1))]), scale(TIMBER, 0.8))
    c.put(c.mask(lambda p: [p.rect(x, G - 48, x + 4, G - 22) for x in (110, 168)]), scale(TIMBER, 0.8))
    for y, h in ((G - 25, 5), (G - 48, 8), (G - 37, 6)):
        c.put(c.mask(box(100, y, 182, y + h)), PLANK)
        c.put(c.mask(box(100, y, 182, y + 1.4)), PLANK_LIGHT)


PIECES: Dict[str, Piece] = {
    "point_lighthouse": Piece((420, 200, 1580, LANDING[2]), lighthouse),
    "point_light_beam": Piece((1000, 240, 1580, 410), light_beam),
    "point_light_cloth": Piece((980, 268, 1112, 392), light_cloth),
    "point_landing": Piece((1130, 880, 1590, SEA_FLOOR), landing),
    "point_longboat": Piece((1236, 1030, 1434, 1114), longboat),
    "point_cottage": Piece((90, 760, 680, G), cottage, ink=INK),
    "point_cottage_smoke": TL.body((-22, -104, 76, 6), TL.loop(cottage_smoke), px=3, frames=16, frame_ms=110),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
