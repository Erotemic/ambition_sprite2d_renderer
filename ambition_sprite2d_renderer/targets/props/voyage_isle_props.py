"""The parrots' island (`pvn_voyage_isle`, PvN dimension), by daylight.

Drawn in room coordinates (`_district_props`) on the numbers of the room's
generator (`generators/voyage/make_specs.py`, `isle`). From the east: the
headland (y 544), the lookout rock (y 704) where the ship's ladder comes down,
the meadow (y 960) with the mirror pool, the cliff (y 832) with the great tree
on it, and the beach (y 1120) with the wreck.

- `voyage_isle_ground_0` to `_3` are windows on one drawing of the land.
- `voyage_isle_tree_crown` is behind `voyage_isle_tree`: the boughs and the
  great nest are the walks of the room. `voyage_isle_palm` has a platform of
  woven sticks for a crown.
- `voyage_isle_wreck`: an old hull that the birds have made a town of.
- `voyage_isle_store_face` is the cracked rock that shuts the birds' store.
- `voyage_isle_grove` and the small plants fill the land.

No bird is drawn here: the birds of the island are real ones. No drop shadows.
"""

from __future__ import annotations

import math
import random
from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, path, poly, spiral, toon
from .pirate_port_props import PAL

INK, COOL, WARM = (34, 32, 48), (52, 58, 118), (255, 248, 190)
GRASS, GRASS_DARK, FERN = (128, 200, 88), (62, 146, 88), (40, 128, 96)
ROCK, ROCK_DARK, ROCK_LIGHT = (188, 146, 122), (138, 100, 108), (224, 188, 152)
SAND, WET = (255, 226, 160), (226, 184, 128)
BARK, BARK_DARK = (158, 104, 74), (104, 66, 66)
STICK, STICK_DARK = (206, 158, 96), (134, 92, 66)
OLD, OLD_DARK, OLD_LIGHT = (150, 132, 124), (100, 84, 94), (190, 172, 150)
CORAL, GOLD, SKY, PINK, CREAM = (246, 98, 82), (252, 204, 74), (74, 164, 222), (250, 146, 184), (255, 244, 220)
FEATHERS = (CORAL, GOLD, SKY, (112, 204, 120))

W, H = 2720, 1280
BEACH, MEADOW, CLIFF, LOOKOUT, HEADLAND = 1120, 960, 832, 704, 544


def art(draw):
    return toon(draw, INK, COOL, WARM)


# --- small parts ------------------------------------------------------------

def feather(p, x, y, long, ang, tone):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    at = lambda u, v: (x + c * u - s * v, y + s * u + c * v)
    w = long * .17
    p.shape(path([at(0, 0), at(long * .35, -w), at(long * .8, -w * .8), at(long, 0), at(long * .75, w), at(long * .3, w * .8)], True), tone, 1.8, 2, 1.2)
    m0, m1 = at(-long * .12, 0), at(long * .84, 0)
    p.line(f"M {m0[0]},{m0[1]} L {m1[0]},{m1[1]}", 1.3)


def grass_edge(p, x0, x1, y, tag, drop=22, tone=GRASS):
    """The turf on the top of a rock: flat on top at `y`, ragged under."""
    rng, x = random.Random(f"turf {tag}"), x0
    d = f"M {x0},{y} L {x1},{y} L {x1},{y + drop * .6}"
    x = x1
    while x > x0 + 6:
        step = min(rng.uniform(16, 34), x - x0)
        d += f" Q {x - step * .3},{y + drop * rng.uniform(.95, 1.6)} {x - step},{y + drop * rng.uniform(.45, .8)}"
        x -= step
    p.shape(d + " Z", tone, 2.8, (0, 6), (0, 4))
    for _ in range(int((x1 - x0) / 34)):
        x = rng.uniform(x0 + 8, x1 - 8)
        p.line(f"M {x},{y + 1} q -2,-7 -6,-10 M {x},{y + 1} q 0,-9 2,-14 M {x},{y + 1} q 3,-6 8,-9", 2.2, GRASS_DARK)


def flower(p, x, y, r, tone):
    for k in range(5):
        a = k * math.tau / 5 - math.pi / 2
        p.shape(oval(x + math.cos(a) * r * .62, y + math.sin(a) * r * .62, r * .5), tone, 1.6, 0, 0)
    p.shape(oval(x, y, r * .34), GOLD if tone != GOLD else CORAL, 1.4, 0, 0)


def rock_mass(p, d, tag, x0, x1, y0, y1, tone=ROCK):
    """A mass of rock with beds and blocks inside it."""
    rng = random.Random(f"rock {tag}")

    def beds():
        for k, y in enumerate(range(int(y0) + 46, int(y1), 58)):
            n = max(2, int((x1 - x0) / 130))
            top = [(x0 - 10 + (x1 - x0 + 20) * i / n, y + rng.uniform(-15, 15)) for i in range(n + 1)]
            p.fill(path(top) + " L " + " L ".join(f"{a:.1f},{b + rng.uniform(16, 34):.1f}" for a, b in top[::-1]) + " Z", ROCK_LIGHT if k % 2 else ROCK_DARK, .22)
        for _ in range(int((x1 - x0) * (y1 - y0) / 9500)):
            x, y = rng.uniform(x0, x1), rng.uniform(y0 + 40, y1)
            w, h = rng.uniform(18, 48), rng.uniform(9, 22)
            p.line(f"M {x},{y} l {w},{rng.uniform(-4, 4)} l {rng.uniform(4, 10)},{h}", 2.4, ROCK_DARK)

    p.shape(d, tone, 4.0, (12, 0), 5, beds)


# --- the land ---------------------------------------------------------------

STORE = (960, 1216, 976)
POOL = (1520, 1776, 1056)
#: The shelves of rock: x0, x1, top, and the foot of the column under it.
SHELVES = ((1920, 2000, 896, MEADOW), (1984, 2064, 832, MEADOW), (2064, 2144, 768, MEADOW), (880, 960, 896, 940), (800, 880, 960, BEACH), (880, 960, 1040, BEACH))


def _ground(p):
    s0, s1, roof = STORE
    p0, p1, bed = POOL
    # The shelves are behind the walk: columns of old lava.
    for n, (a, b, top, foot) in enumerate(SHELVES):
        if foot - top < 60:
            d = f"M {a},{top} L {b},{top} L {b},{foot + 34} Q {(a + b) / 2 + 8},{foot + 18} {a},{top + 26} Z"
        else:
            d = f"M {a},{top} L {b},{top} L {b - 4},{top + 40} L {b},{foot + 8} L {a},{foot + 8} L {a + 5},{top + 50} Z"
        rock_mass(p, d, f"shelf{n}", a, b, top, foot, blend(ROCK, COOL, .12))
        grass_edge(p, a - 3, b + 3, top, f"shelf{n}", 16)
    # The headland and the lookout.
    rock_mass(p, f"M 2496,{H + 9} L 2492,900 L 2500,760 L 2494,640 L 2496,{HEADLAND} L {W + 20},{HEADLAND} V {H + 9} Z", "headland", 2490, W, HEADLAND, H, blend(ROCK, COOL, .1))
    grass_edge(p, 2490, W + 20, HEADLAND, "headland", 26)
    rock_mass(p, f"M 2144,{H + 9} L 2146,880 L 2138,800 L 2144,{LOOKOUT} L 2498,{LOOKOUT} L 2498,{H + 9} Z", "lookout", 2140, 2498, LOOKOUT, H)
    grass_edge(p, 2138, 2498, LOOKOUT, "lookout", 24)
    for x, y, n in ((2520, 570, 150), (2560, 572, 90), (2650, 570, 200), (2170, 728, 120), (2210, 728, 70), (2440, 728, 130), (2478, 728, 84)):
        p.line(f"M {x},{y} q 7,{n * .5} 0,{n}", 5.4)
        p.line(f"M {x},{y} q 7,{n * .5} 0,{n}", 2.6, GRASS)
        for q in range(int(n // 20)):
            p.shape(oval(x + (8 if q % 2 else -3), y + 14 + q * 20, 7, 5), GRASS_DARK if q % 3 else GRASS, 1.9, 1.4, 1)
    # The meadow, and the basin of the pool with a kerb of set stones.
    rock_mass(p, f"M 1338,{H + 9} V {MEADOW} H {p0} C {p0 + 6},{bed - 20} {p0 + 20},{bed} {p0 + 60},{bed} H {p1 - 60} C {p1 - 20},{bed} {p1 - 6},{bed - 20} {p1},{MEADOW} H 2150 V {H + 9} Z",
              "meadow", 1338, 2150, bed - 60, H)
    grass_edge(p, 1338, p0 + 4, MEADOW, "meadow west", 24)
    grass_edge(p, p1 - 4, 2150, MEADOW, "meadow east", 24)
    for k in range(9):
        x = p0 + 18 + (p1 - p0 - 36) * k / 8
        p.shape(oval(x, bed + 2, 22, 9), ROCK_LIGHT if k % 2 else (150, 188, 190), 2.6, (5, 3), 2)
    for x, d in ((p0 - 4, 1), (p1 + 4, -1)):
        p.shape(box(x - 24, MEADOW - 3, x + 24, MEADOW + 15, 6), ROCK_LIGHT, 3.0, (0, 6), 3)
        p.line(spiral(x, MEADOW + 6, 6, 1.4, d), 2.0, ROCK_DARK)
    # The cliff that the great tree is on, and the store under it.
    rock_mass(p, f"M 960,{CLIFF} H 1350 V {H + 9} H {s1} V {roof} H 960 L 966,920 Z", "cliff", 960, 1350, CLIFF, H)
    p.shape(box(s0, roof, s1, BEACH + 6), (72, 54, 82), 0, 0, 0, lambda: [p.line(f"M {s0 + 20 + k * 34},{roof} q 10,{18 + (k * 17) % 26} 18,0", 3, (44, 34, 60)) for k in range(7)])
    _store(p)
    p.line(f"M {s0},{roof} H {s1} V {BEACH}", 4)
    grass_edge(p, 954, 1350, CLIFF, "cliff", 28)
    _buried(p)
    # The beach, and the rock at the end of it.
    p.shape(f"M -20,{BEACH} H 1222 V {H + 9} H -20 Z", SAND, 4.0, 0, (0, 6), lambda: (
        p.fill(f"M -20,{BEACH + 58} Q 300,{BEACH + 36} 640,{BEACH + 62} T 1230,{BEACH + 56} V {H + 9} H -20 Z", WET),
        [p.line(f"M {x},{y} q 26,-9 52,0", 2.6, blend(SAND, ROCK_DARK, .35)) for x, y in ((90, 1144), (240, 1160), (430, 1142), (600, 1158), (760, 1146), (930, 1160), (1080, 1146), (170, 1206), (520, 1214), (860, 1208))],
        [p.shape(oval(x, y, r, r * .7), ROCK_LIGHT, 2, 2, 1) for x, y, r in ((330, 1190, 9), (700, 1196, 12), (1010, 1204, 8), (1130, 1186, 11))]))
    rock_mass(p, f"M -20,{H} V 896 H 40 L 52,940 L 46,1010 L 60,1070 L 66,{BEACH + 8} L 40,{BEACH + 30} L -20,{BEACH + 30} Z", "sea rock", -20, 60, 896, BEACH + 30, blend(ROCK, COOL, .16))
    grass_edge(p, -20, 44, 896, "sea rock", 18)


def _buried(p):
    """Old things in the rock: big shells, a fish of stone, a lost anchor."""
    bone = (232, 208, 176)
    for x, y, r in ((1424, 1070, 30), (1986, 1090, 38), (2068, 1196, 24), (2300, 900, 34), (2230, 1110, 26), (2610, 800, 30), (2560, 1070, 40), (1290, 1200, 28)):
        p.shape(oval(x, y, r, r * .92), blend(bone, ROCK, .35), 3, 5, 3)
        p.line(spiral(x, y, r * .78, 2.2), 2.6, ROCK_DARK)
    # A fish, in a bed that is lighter than the rock.
    x, y = 2330, 1030
    p.fill(oval(x, y, 122, 44), ROCK_LIGHT, .5)
    p.line(f"M {x - 60},{y} H {x + 74}", 4.4, bone)
    for k in range(9):
        u, n = x - 46 + k * 13, 26 - abs(k - 3) * 3
        p.line(f"M {u},{y} l 9,{-n} M {u},{y} l 9,{n}", 3.2, bone)
    p.shape(path([(x - 60, y - 24), (x - 100, y + 2), (x - 60, y + 24), (x - 50, y)], True), bone, 2.4, 4, 2)
    p.shape(oval(x - 74, y - 5, 4.4), ROCK_DARK, 0, 0, 0)
    p.shape(poly([(x + 72, y), (x + 104, y - 26), (x + 96, y), (x + 104, y + 26)]), bone, 2.4, 3, 2)
    # Somebody else's ship came here first.
    for w, tone in ((13, INK), (7, (132, 116, 124))):
        p.line("M 1660,1140 L 1690,1230 M 1636,1168 L 1690,1150 M 1640,1214 Q 1668,1252 1694,1236 Q 1732,1222 1736,1182", w, tone)
    p.shape(oval(1656, 1130, 11), (132, 116, 124), 3, 3, 2)
    p.shape(oval(1656, 1130, 4.5), ROCK, 2, 0, 0)


def _store(p):
    """What the birds have taken: each thing shines."""
    f = BEACH
    p.fill(path([(980, f), (1010, f - 22), (1060, f - 34), (1110, f - 30), (1160, f - 16), (1190, f)]) + " Z", GOLD)
    p.line(path([(980, f), (1010, f - 22), (1060, f - 34), (1110, f - 30), (1160, f - 16), (1190, f)]), 2.8)
    rng = random.Random("store")
    for _ in range(26):
        x = rng.uniform(1000, 1170)
        y = f - rng.uniform(2, 24) * (1 - abs(x - 1085) / 150)
        p.shape(oval(x, y, 5.5, 4), blend(GOLD, CREAM, rng.random() * .5), 1.5, 1.4, .8)
    # A dish, a hand mirror, spoons, a bell.
    p.shape(oval(1176, f - 40, 26), (206, 214, 226), 2.8, 5, 3)
    p.shape(oval(1176, f - 40, 16), (232, 238, 246), 2.0, 0, 0)
    p.line(f"M 1010,{f - 24} L 992,{f - 62}", 6)
    p.line(f"M 1010,{f - 24} L 992,{f - 62}", 2.6, GOLD)
    p.shape(oval(988, f - 74, 13, 16), (186, 226, 240), 2.8, 4, 3)
    for x, a in ((1044, -100), (1060, -78), (1128, -112)):
        r = math.radians(a)
        tx, ty = x + math.cos(r) * 40, f - 30 + math.sin(r) * 40
        p.line(f"M {x},{f - 30} L {tx},{ty}", 5)
        p.line(f"M {x},{f - 30} L {tx},{ty}", 2.0, (206, 214, 226))
        p.shape(oval(tx, ty, 7, 9), (206, 214, 226), 2.2, 2, 1.6)


def store_face(p):
    """0..64 by 0..144: rock with a crack in it, and feathers in the crack."""
    p.shape(path([(0, -4), (64, -4), (60, 30), (66, 62), (58, 104), (64, 148), (0, 148)], True), ROCK, 3.6, (8, 0), 3, lambda: (
        p.fill("M -6,40 Q 30,26 70,44 V 66 H -6 Z", ROCK_LIGHT, .22), p.fill("M -6,96 Q 30,110 70,92 V 120 H -6 Z", ROCK_DARK, .22),
        p.line("M 8,24 l 18,2 l 4,12", 2.4, ROCK_DARK), p.line("M 40,122 l 14,-2 l 4,10", 2.4, ROCK_DARK)))
    p.line("M 34,-2 L 22,30 L 42,56 L 20,88 L 36,116 L 28,146", 7)
    p.line("M 42,56 L 58,64 M 22,30 L 6,40 L 2,56 M 20,88 L 4,98", 4.4)
    for x, y, a, tone in ((32, 76, -58, CORAL), (26, 56, -140, SKY), (32, 120, -24, GOLD)):
        feather(p, x, y, 28, a, tone)


# --- the great tree ---------------------------------------------------------

BOUGHS = ((1056, 1200, 768), (1184, 1328, 704), (1024, 1168, 640), (1168, 1344, 576), (1008, 1152, 512), (1168, 1312, 448), (1024, 1152, 384))
ROOST = (1056, 1312, 320)
VINE_BOUGH = (848, 976, 640)


def tree_crown(p):
    rng = random.Random("crown")
    dark, mid = blend(GRASS_DARK, COOL, .25), GRASS_DARK
    p.puffs([(1180 + math.cos(a) * 300 * k, 270 + math.sin(a) * 170 * k, rng.uniform(58, 84)) for k in (1.0, .55) for a in [i * math.tau / 11 + k for i in range(11)]] + [(1180, 250, 120)], dark, 4, 0, .12)
    p.puffs([(1180 + math.cos(a) * 236 * k, 214 + math.sin(a) * 112 * k, rng.uniform(44, 66)) for k in (1.0, .5) for a in [i * math.tau / 10 + k * 2 for i in range(10)]] + [(1180, 200, 90)], mid, 3.6, 3, .2)
    for _ in range(26):
        x, y = 1180 + rng.uniform(-300, 300), 230 + rng.uniform(-150, 130)
        flower(p, x, y, rng.uniform(9, 13), rng.choice([CORAL, PINK, GOLD, CREAM]))
    # Creepers hang from the crown.
    for x, y, n in ((910, 330, 190), (962, 372, 120), (1420, 340, 160), (1456, 300, 110), (1372, 390, 110)):
        d = f"M {x},{y} q {rng.uniform(-14, 14)},{n * .5} 0,{n}"
        p.line(d, 6)
        p.line(d, 2.8, GRASS)
        for k in range(int(n // 22)):
            p.shape(oval(x + (6 if k % 2 else -6), y + 14 + k * 22, 7, 5), GRASS, 1.8, 1.4, 1)


def _bough(p, trunk, x0, x1, y):
    """A bough that is flat on top, from the trunk to its leafy end."""
    a, b = (x0, x1) if x1 > trunk + 60 else (x1, x0)
    s = 1 if b > a else -1
    d = (f"M {b},{y} L {a},{y} Q {a - s * 9},{y + 20} {a + s * 6},{y + 34} Q {a + s * 26},{y + 44} {a + s * 50},{y + 26} "
         f"Q {(a + b) / 2},{y + 15} {b},{y + 9} Z")
    p.shape(d, BARK, 3.4, (0, 9), (0, 4), lambda: p.line(f"M {a},{y + 13} Q {(a + b) / 2},{y + 9} {b},{y + 6}", 2, BARK_DARK))
    p.puffs([(b, y + 11, 14), (b - s * 22, y + 19, 13), (b + s * 13, y + 17, 11), (b - s * 6, y + 25, 11)], GRASS, 2.8, 1.4, .5)


def tree(p):
    foot = CLIFF
    trunk = (f"M 1066,{foot + 4} C 1112,{foot - 24} 1132,740 1138,640 C 1144,520 1132,430 1124,330 L 1232,330 C 1226,430 1220,530 1226,640 C 1232,740 1262,{foot - 26} 1318,{foot + 4} "
             f"C 1280,{foot - 2} 1262,{foot - 14} 1244,{foot + 4} C 1226,{foot - 14} 1206,{foot - 12} 1190,{foot + 4} C 1170,{foot - 14} 1150,{foot - 12} 1130,{foot + 4} C 1112,{foot - 8} 1090,{foot - 4} 1066,{foot + 4} Z")
    p.shape(trunk, BARK, 4.2, (20, 0), 5, lambda: (
        [p.line(f"M {1150 + k * 16},340 C {1160 + k * 14},500 {1150 + k * 16},620 {1146 + k * 20},{foot}", 2.6, BARK_DARK) for k in range(5)]))
    # Three doors of old nest holes, with sills.
    for x, y in ((1160, 736), (1160, 606), (1156, 478)):
        p.shape(oval(x, y, 17, 21), (64, 40, 58), 3.2, 0, 0)
        p.shape(box(x - 19, y + 16, x + 19, y + 24, 3), STICK, 2.6, (0, 3), 1.4)
    for x0, x1, y in BOUGHS:
        _bough(p, 1182, x0, x1, y)
    a, b, y = VINE_BOUGH
    p.shape(f"M {a},{y} L 1040,{y} L 1150,{y + 44} L 1138,{y + 84} Q 1040,{y + 32} {a},{y + 10} Z", BARK, 3.4, (0, 9), (0, 4))
    p.puffs([(a - 2, y + 13, 14), (a + 20, y + 20, 13), (a + 44, y + 20, 11)], GRASS, 2.8, 1.4, .5)
    # The roost: a nest that forty generations have added to.
    x0, x1, y = ROOST
    p.shape(f"M {x0},{y} L {x1},{y} C {x1 + 2},{y + 30} {x1 - 44},{y + 58} {x1 - 92},{y + 60} L {x0 + 92},{y + 60} C {x0 + 44},{y + 58} {x0 - 2},{y + 30} {x0},{y} Z", STICK, 4.0, (0, 16), (0, 5))
    rng = random.Random("roost")
    for _ in range(46):
        x = rng.uniform(x0 + 8, x1 - 46)
        yy = y + 8 + rng.uniform(0, 44) * (1 - abs(x + 20 - 1184) / 190)
        p.line(f"M {x},{yy} l {rng.uniform(24, 46)},{rng.uniform(-9, 9)}", 2.4, rng.choice([STICK_DARK, STICK_DARK, CREAM, BARK]))
    for x, ang, tone in ((1064, -118, CORAL), (1078, -98, GOLD), (1090, -76, SKY), (1282, -104, (112, 204, 120)), (1296, -82, CORAL), (1306, -60, GOLD)):
        feather(p, x, y + 5, 44, ang, tone)
    p.shape(box(x0 - 6, y - 2, x1 + 6, y + 9, 4), STICK, 2.8, (0, 4), (0, 2.6))


def palm(p):
    """0..150 by 0..420: a palm whose crown the birds have woven flat. The
    platform (112 wide) is at y 44."""
    p.shape("M 58,420 C 70,320 60,200 66,60 L 88,60 C 86,200 96,320 92,420 Z", BARK, 3.6, (9, 0), 3,
            lambda: [p.line(f"M 50,{y} Q 76,{y + 10} 102,{y - 3}", 2.4, BARK_DARK) for y in range(76, 420, 24)])
    for ang, long in ((168, 78), (12, 78), (146, 92), (34, 92), (118, 74), (62, 74)):
        a = math.radians(ang)
        c, s = math.cos(a), math.sin(a)
        tx, ty = 76 + c * long, 58 + s * long * .92
        mx, my = 76 + c * long * .6, 58 + s * long * .2 - 4
        nx, ny = -s * 15, c * 15
        p.shape(f"M 76,58 Q {mx + nx},{my + ny} {tx},{ty} Q {mx - nx},{my - ny} 76,58 Z", GRASS_DARK if long > 80 else GRASS, 2.8, (3, 4), 2,
                lambda mx=mx, my=my, tx=tx, ty=ty: p.line(f"M 76,58 Q {mx},{my} {tx},{ty}", 1.8, FERN))
    p.shape("M 20,44 H 132 C 128,60 110,68 92,69 H 60 C 42,68 24,60 20,44 Z", STICK, 3.2, (0, 8), (0, 4),
            lambda: [p.line(f"M {24 + k * 13},{48 + (k * 7) % 12} l 26,{(-1) ** k * 6}", 2.2, STICK_DARK) for k in range(8)])
    feather(p, 26, 48, 30, -120, CORAL)
    feather(p, 126, 48, 30, -58, SKY)


# --- the wreck --------------------------------------------------------------

WRECK_DECK, CASTLE = (480, 720, 960), (144, 416, 848)
WRECK_TOP = (512, 640, 736)


def wreck(p):
    f = BEACH
    # The far ribs, bare at the broken end.
    for k, x in enumerate((612, 668, 724, 772)):
        top = 930 + k * 34
        d = f"M {x},{f + 4} C {x + 34},{f - 60} {x + 38},{top + 60} {x + 14},{top}"
        p.line(d, 19)
        p.line(d, 12, OLD_DARK)
    # The mast, with a fighting top that is walked on.
    p.shape(poly([(566, WRECK_DECK[2]), (570, 600), (586, 600), (592, WRECK_DECK[2])]), OLD, 3.6, (7, 0), 3)
    p.shape("M 516,744 L 636,744 L 620,768 H 532 Z", OLD_DARK, 3.2, (0, 6), 0)
    p.shape(box(WRECK_TOP[0] - 3, 736, WRECK_TOP[1] + 3, 747, 3), OLD_LIGHT, 3.0, (0, 5), (0, 3))
    # Its last yard is a hanging garden.
    p.line("M 470,650 L 690,628", 14)
    p.line("M 470,650 L 690,628", 8, OLD)
    p.shape("M 486,654 L 676,634 C 668,664 674,690 654,704 L 636,682 L 612,716 L 588,686 L 562,712 L 540,680 L 512,704 C 500,690 494,672 486,654 Z", CREAM, 3.2, (0, 10), 3,
            lambda: p.shape(poly([(560, 662), (592, 658), (596, 684), (562, 688)]), SKY, 2, 0, 0))
    # The hull: a stern castle to the west, and her side stove in.
    hull = (f"M 122,{f + 8} C 108,1040 104,930 120,{CASTLE[2]} L 424,{CASTLE[2]} L 430,{WRECK_DECK[2]} L 724,{WRECK_DECK[2]} L 706,986 L 730,1006 L 700,1030 L 716,1056 L 684,1080 L 690,{f + 8} Z")

    def planks():
        rng = random.Random("wreck")
        for k, y in enumerate(range(866, f + 10, 22)):
            p.line(f"M 90,{y} Q 400,{y + 14} 760,{y - 4}", 2.4, OLD_DARK)
            for _ in range(4):
                x = rng.uniform(120, 720)
                p.line(f"M {x},{y + 4} v 20", 2.2, OLD_DARK)
        # Moss comes down from the decks.
        p.puffs([(150 + k * 36, CASTLE[2] + 6 + (k * 13) % 17, 13 + (k * 7) % 8) for k in range(8)], GRASS_DARK, 2.8, 0, .4)
        p.puffs([(450 + k * 34, WRECK_DECK[2] + 8 + (k * 11) % 14, 12 + (k * 5) % 8) for k in range(8)], GRASS_DARK, 2.8, 0, .4)

    p.shape(hull, OLD, 4.4, (16, 10), 5, planks)
    # The hole that lets the sand in.
    p.shape(path([(470, f + 8), (452, 1060), (486, 1024), (548, 1008), (604, 1030), (622, 1072), (606, f + 8)]) + " Z", (58, 46, 72), 4.0, 0, 0)
    for x in (500, 550):
        p.line(f"M {x},{f + 6} C {x + 14},1086 {x + 14},1052 {x + 4},1020", 9, OLD_DARK)
    # The stern windows: each one is a nest box, painted by nobody knows whom.
    for i, x in enumerate((164, 232, 300, 368)):
        tone = FEATHERS[i]
        p.shape(box(x - 25, 898, x + 25, 958, 4), tone, 3.2, (5, 5), 3)
        p.shape(oval(x, 925, 15), (58, 46, 72), 3.0, 0, 0)
        p.shape(box(x - 18, 942, x + 18, 949, 2), STICK, 2.4, (0, 2), 1.2)
        for k in range(4):
            p.line(f"M {x - 14 + k * 8},940 l {5 - k},-9", 2, STICK)
    p.shape(box(110, 966, 428, 978, 4), OLD_LIGHT, 3.0, (0, 5), 3)
    # A name board that has lost its letters, and flowers in the ports.
    for x in (184, 270, 356):
        p.shape(box(x - 24, 1010, x + 24, 1054, 3), OLD_DARK, 3.0, 0, 0)
        p.fill(box(x - 17, 1017, x + 17, 1052), (58, 46, 72))
        p.puffs([(x - 15, 1050, 9), (x, 1046, 11), (x + 15, 1051, 9)], GRASS, 2.4, 0, .5)
        flower(p, x - 12, 1042, 8, PINK)
        flower(p, x + 9, 1038, 9, GOLD)
    # The rails and the decks.
    for a, b, y in (CASTLE, WRECK_DECK):
        for x in range(a + 12, b - 6, 34):
            if (x // 34) % 5 != 2:
                p.shape(box(x - 4, y - 25, x + 4, y + 2, 2), OLD_LIGHT, 2.4, 2, 1.4)
        p.line(f"M {a + 8},{y - 26} L {(a + b) / 2 - 20},{y - 25} M {(a + b) / 2 + 26},{y - 24} L {b - 10},{y - 28}", 8)
        p.line(f"M {a + 8},{y - 26} L {(a + b) / 2 - 20},{y - 25} M {(a + b) / 2 + 26},{y - 24} L {b - 10},{y - 28}", 3.6, OLD_LIGHT)
        p.shape(box(a - 6, y, b + 6, y + 13, 3), OLD_LIGHT, 3.2, (0, 5), (0, 3))
    # The steps: a chest on the deck, a fallen hatch, a keg.
    p.shape(box(406, WRECK_DECK[2], 492, WRECK_DECK[2] + 13, 3), OLD_LIGHT, 3.2, (0, 5), (0, 3))
    p.shape(box(416, 896, 482, 960, 2), STICK, 3.2, (0, 8), 3, lambda: p.line("M 416,918 H 482 M 416,940 H 482", 2, STICK_DARK))
    p.shape(box(608, 1008, 690, 1020, 3), OLD_LIGHT, 3.0, (0, 5), (0, 3))
    p.shape(box(688, 1056, 770, 1069, 3), OLD_LIGHT, 3.0, (0, 5), (0, 3))
    p.shape(box(700, 1068, 758, f, 3), STICK, 3.2, (9, 0), 3, lambda: p.line("M 700,1088 H 758", 2.2, STICK_DARK))
    # Her figurehead lies in the sand, and still looks out to sea.
    p.puffs([(100, f - 2, 16), (128, f + 1, 14), (640, f + 2, 14), (700, f, 16), (790, f + 1, 13)], GRASS, 2.8, 1.4, .5)


def wreck_vine(p):
    """The rope of creeper from the great tree to the wreck. It is walked on."""
    a, b = (880, 640), (608, 736)
    p.line(f"M {a[0]},{a[1] + 5} L 848,645 L 640,741 L {b[0]},{b[1] + 5}", 13)
    p.line(f"M {a[0]},{a[1] + 5} L 848,645 L 640,741 L {b[0]},{b[1] + 5}", 7.6, GRASS_DARK)
    for k in range(15):
        x = 640 + k * 14.4
        y = 736 - (x - 640) * 96 / 208
        p.line(f"M {x},{y + 2} l 9,9", 2.2, FERN)
        if k % 2:
            n = 16 + (k * 11) % 22
            p.line(f"M {x},{y + 9} v {n}", 4)
            p.line(f"M {x},{y + 9} v {n}", 1.8, GRASS)
            p.shape(oval(x, y + 12 + n, 6.5, 8), GRASS if k % 4 == 1 else PINK, 2.2, 1.6, 1)


# --- plants -----------------------------------------------------------------

def grove(tag, w=520, h=330):
    """Trees a little way back in the island, paler with the air."""

    def draw(p):
        rng = random.Random(f"grove {tag}")
        far = blend(GRASS_DARK, (150, 206, 224), .48)
        near = blend(GRASS_DARK, (150, 206, 224), .24)
        for n, (tone, high, count) in enumerate(((far, .92, 5), (near, .62, 6))):
            for k in range(count):
                x = 60 + (w - 120) * (k + .5) / count + rng.uniform(-16, 16)
                top = h - h * high * rng.uniform(.72, 1)
                p.line(f"M {x},{h} Q {x + rng.uniform(-14, 14)},{(h + top) / 2} {x},{top + 30}", 15 - n * 2, blend(INK, tone, .35))
                p.line(f"M {x},{h} Q {x + rng.uniform(-8, 8)},{(h + top) / 2} {x},{top + 30}", 8, blend(BARK, tone, .5))
                r = rng.uniform(30, 44)
                p.puffs([(x + math.cos(a) * r * .9, top + 44 + math.sin(a) * r * .55, r * .72) for a in [i * math.tau / 6 for i in range(6)]] + [(x, top + 36, r)], tone, 2.6, 0, .35)
        p.puffs([(14 + k * 26, h - 6 - rng.uniform(0, 14), rng.uniform(17, 25)) for k in range(int(w / 26) + 1)], near, 2.8, 0, .4)

    return art(draw)


def fern(p):
    """0..120 by 0..80."""
    for ang, long in ((-168, 58), (-12, 58), (-146, 70), (-34, 70), (-118, 74), (-62, 74), (-90, 72)):
        a = math.radians(ang)
        tx, ty = 60 + math.cos(a) * long, 80 + math.sin(a) * long + abs(math.cos(a)) * 14
        mx, my = 60 + math.cos(a) * long * .5, 80 + math.sin(a) * long * .8 - 8
        n = math.atan2(ty - 80, tx - 60)
        nx, ny = -math.sin(n) * 12, math.cos(n) * 12
        p.shape(f"M 60,80 Q {mx + nx},{my + ny} {tx},{ty} Q {mx - nx},{my - ny} 60,80 Z", FERN if ang % 4 else GRASS_DARK, 2.4, (3, 3), 1.8,
                lambda mx=mx, my=my, tx=tx, ty=ty: p.line(f"M 60,80 Q {mx},{my} {tx},{ty}", 1.6, GRASS))


def blooms(p):
    """0..90 by 0..76: tall flowers that a bird can drink from."""
    for x, y, tone, lean in ((18, 30, CORAL, -5), (44, 14, PINK, 0), (70, 26, GOLD, 6)):
        p.line(f"M {44 + lean},76 Q {x},{(76 + y) / 2} {x},{y}", 6)
        p.line(f"M {44 + lean},76 Q {x},{(76 + y) / 2} {x},{y}", 2.8, GRASS)
        p.shape(path([(x - 13, y - 9), (x - 6, y - 4), (x, y - 13), (x + 6, y - 4), (x + 13, y - 9), (x + 9, y + 9), (x, y + 13), (x - 9, y + 9)], True), tone, 2.6, 3, 2)
    for d in (-1, 1):
        p.shape(f"M 46,76 Q {46 + d * 18},52 {46 + d * 40},58 Q {46 + d * 26},74 46,76 Z", GRASS_DARK, 2.4, (0, 4), 1.6)


def mirror_arch(p):
    """0..344 by 0..372: the old arch over the pool. Its top is walked on
    (y 0, x 86..222). The opening shows the sky."""
    d = ("M 4,372 C -4,280 10,170 38,104 C 56,58 74,20 88,0 L 230,0 C 262,16 300,62 318,126 C 338,196 344,290 338,372 L 272,372 C 278,290 274,214 250,160 C 230,120 204,102 170,102 "
         "C 134,102 108,124 92,162 C 70,216 66,292 74,372 Z")
    rock_mass(p, d, "arch", 0, 344, 0, 372, blend(ROCK_LIGHT, (190, 214, 230), .25))
    for k in range(9):
        a = math.pi * (-.02 + 1.04 * k / 8)
        x, y = 171 - math.cos(a) * (134 - 8 * math.sin(a)), 262 - math.sin(a) * 208
        p.shape(oval(x, y, 13), (110, 184, 186) if k % 2 else GOLD, 2.8, 3, 2)
        p.line(spiral(x, y, 7, 1.3), 1.8, INK, .7)
    grass_edge(p, 80, 238, 0, "arch", 20)
    for x, y, n in ((62, 60, 90), (284, 62, 110), (312, 120, 60), (120, 118, 46), (226, 124, 58)):
        p.line(f"M {x},{y} v {n}", 5)
        p.line(f"M {x},{y} v {n}", 2.4, GRASS)
        for q in range(int(n // 18)):
            p.shape(oval(x + (5 if q % 2 else -5), y + 12 + q * 18, 5.5, 4), GRASS, 1.6, 1.2, .8)


def lilies(p):
    """0..250 by 0..44: lily pads and lotus on still water (its line is y 30)."""
    for x, w in ((34, 28), (92, 22), (152, 30), (216, 24)):
        p.shape(oval(x, 32, w, 6), GRASS, 2.4, (0, 2.6), (0, 1.6))
        p.line(f"M {x},32 L {x + w * .7},28", 1.8, GRASS_DARK)
    for x, tone in ((40, PINK), (156, CREAM), (218, CORAL)):
        for k in (-2, 2, -1, 1, 0):
            p.shape(f"M {x},30 Q {x + k * 9 - 6},{16 + abs(k) * 3} {x + k * 9},{7 + abs(k) * 6} Q {x + k * 9 + 6},{16 + abs(k) * 3} {x},30 Z", tone, 2.0, 2, 1.2)


PIECES: Dict[str, Piece] = {
    "voyage_isle_grove_a": Piece((0, 0, 520, 330), grove("a")),
    "voyage_isle_grove_b": Piece((0, 0, 520, 330), grove("b")),
    "voyage_isle_mirror_arch": Piece((-6, -16, 348, 374), art(mirror_arch)),
    "voyage_isle_tree_crown": Piece((790, 0, 1570, 580), art(tree_crown)),
    "voyage_isle_tree": Piece((820, 268, 1380, 844), art(tree)),
    "voyage_isle_palm": Piece((-14, 0, 166, 420), art(palm)),
    "voyage_isle_wreck": Piece((80, 580, 810, 1140), art(wreck)),
    "voyage_isle_wreck_vine": Piece((590, 630, 890, 790), art(wreck_vine)),
    "voyage_isle_ground_0": Piece((0, 800, 960, H), art(_ground)),
    "voyage_isle_ground_1": Piece((960, 800, 1536, H), art(_ground)),
    "voyage_isle_ground_2": Piece((1536, 740, 2128, H), art(_ground)),
    "voyage_isle_ground_3": Piece((2128, 520, W, H), art(_ground)),
    "voyage_isle_store_face": Piece((-2, 0, 68, 144), art(store_face)),
    "voyage_isle_fern": Piece((-4, 0, 124, 82), art(fern)),
    "voyage_isle_blooms": Piece((0, -4, 92, 78), art(blooms)),
    "voyage_isle_lilies": Piece((0, 0, 250, 44), art(lilies)),
}

TARGETS = targets(PIECES, PAL)
