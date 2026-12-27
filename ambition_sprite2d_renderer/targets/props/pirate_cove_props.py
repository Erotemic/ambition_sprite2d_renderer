"""Scenery of the Pirate Cove (`pirate_cove`, PvN dimension): the pirates' sea
cave under the hub, with the Mockingbird's arena through its far mouth.

Drawn in the room's coordinates (`_district_props`) over its walk lines: the
floor (y 608), the lookout ledges (y 384, x 320..512; y 320, x 720..912).

- `cove_cave`: the cave round the room: rock walls, the great mouth open on
  the night sea (the backdrop shows through it), stalactites, the
  Jolly Roger, lanterns on chains, the wanted board.
- `cove_skyship_pennant`: the pennant that marks the skyship door on the
  right lookout. The lookouts are the room's Structure cells.
- Its three ways out, each its own prop: `cove_stair_passage` to the hub
  (x 56), `cove_docks_tunnel` to the port (x 808), `cove_arena_mouth` (x 1180).
- What the pirates keep here, each its own prop: `cove_longboat`,
  `cove_treasure`, `cove_perch` (the parrot's). The barrels, crates and rope
  are `dockside_cargo`.

Animations: ``idle``, 1 frame each, and more for the parts that move. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from . import _cargo
from ._finish import bump, contour, curve, relief, rod, smooth, solid
from ._town_kit import box, mix, scale
from .pirate_port_props import PAL, PLANK_DARK, ROPE, lantern, rope_line

W, H, FLOOR = 1280, 640, 608
LEDGE_L = (320, 512, 384)
LEDGE_R = (720, 912, 320)
HATCH_X = 792
ROCK = (62, 70, 78)
ROCK_DARK = (34, 40, 48)
ROCK_LIGHT = (108, 120, 128)
WET = (150, 190, 200)
SEA_NIGHT = (24, 52, 72)


def rock(c, m, tag):
    """Rock in `m`: a base, broken by noise into slabs, lit from the mouth."""
    c.put(m, ROCK)
    n = c.noise((tag, "slabs"), 18, 10, 4)
    c.tone(m * (n - 0.5), 0.45)
    seams = np.clip(1 - np.abs(c.noise((tag, "seams"), 10, 6, 2) - 0.5) * 30, 0, 1)
    c.put(m * seams, ROCK_DARK, 0.6)


def moon_path(pen, t):
    """The light of the moon on the sea in the mouth of the cave."""
    for i in range(6):
        y = 371 + i * 9
        half = (62 - i * 7) * (1 + .22 * math.sin(math.tau * (t + i * .29)))
        x = 640 + 9 * math.sin(math.tau * (t + i * .37))
        pen.line(f"M {x - half:.2f},{y} L {x + half * .3:.2f},{y}", 2.2, WET, .85)
        pen.line(f"M {x + half * .5:.2f},{y + 3} L {x + half:.2f},{y + 3}", 1.8, WET, .6)


def cove_cave(c, k):
    """The cave round the room, its mouth open on the night sea."""
    full = c.mask(box(0, 0, W, FLOOR))
    mouth = c.mask(lambda p: p.ellipse(640, 250, 330, 190), blur=6) * c.mask(box(0, 0, W, FLOOR - 120))
    m = np.clip(full - mouth, 0, 1)
    rock(c, m, "cove_rock")
    # The rim of the mouth catches the moonlight.
    rim = np.clip(c.mask(lambda p: p.ellipse(640, 250, 342, 202), blur=4) - c.mask(lambda p: p.ellipse(640, 250, 330, 190), blur=4), 0, 1)
    c.put(rim * m, ROCK_LIGHT, 0.7)
    c.tone(m * np.clip(1 - np.hypot((c.x - 640) / 520, (c.y - 260) / 360), 0, 1), 0.25)
    # The sea seen through the mouth, low in it. The moon path on it moves:
    # `cove_cave_moon_path`.
    sea = mouth * c.mask(box(0, 360, W, FLOOR))
    c.put(sea, SEA_NIGHT)
    # Stalactites from the roof.
    rng = c.rand("stalactites")
    tips = []
    for x in np.arange(30, W, 46):
        top = 0 if not (300 < x < 980) else max(0, 250 - 190 * math.sqrt(max(0, 1 - ((x - 640) / 330) ** 2)) - 10)
        length = rng.uniform(26, 70)
        if top + length > 120 and 300 < x < 980:
            continue
        tips.append((x, top, length))
    c.put(c.mask(lambda p: [p.poly([(x - 9, t), (x + 9, t), (x + 1, t + L), (x - 1, t + L)]) for x, t, L in tips]), ROCK_DARK)
    # The Jolly Roger on the rock over the hub door.
    fx0, fy0 = 120, 150
    c.put(c.mask(box(fx0, fy0, fx0 + 120, fy0 + 76)), (22, 22, 26))
    c.put(c.mask(lambda p: [p.poly([(fx0 + 120, fy0 + y), (fx0 + 128, fy0 + y + 6), (fx0 + 120, fy0 + y + 12)]) for y in range(0, 72, 12)]), (22, 22, 26))
    skull = (236, 230, 214)
    sx, sy = fx0 + 60, fy0 + 32
    c.put(c.mask(lambda p: (p.ellipse(sx, sy, 15, 13), p.rect(sx - 8, sy + 8, sx + 8, sy + 17))), skull)
    c.put(c.mask(lambda p: (p.ellipse(sx - 6, sy, 4), p.ellipse(sx + 6, sy, 4), p.poly([(sx, sy + 5), (sx - 2, sy + 9), (sx + 2, sy + 9)]))), (22, 22, 26))
    c.put(c.mask(lambda p: (p.line([(sx - 30, sy + 24), (sx + 30, sy + 40)], 5), p.line([(sx - 30, sy + 40), (sx + 30, sy + 24)], 5))), skull)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 4) for x, y in ((sx - 32, sy + 23), (sx - 32, sy + 41), (sx + 32, sy + 23), (sx + 32, sy + 41))]), skull)
    for x in (fx0, fx0 + 120):
        c.put(c.mask(lambda p: p.line([(x, fy0 - 2), (x + (8 if x == fx0 else -8), fy0 - 14)], 1.4)), ROPE)
    # The wanted board: three faces on a plank, a dagger through one.
    bx0, by0 = 1000, 330
    c.put(c.mask(box(bx0, by0, bx0 + 150, by0 + 96)), PLANK_DARK)
    for i, (px, tilt) in enumerate(((bx0 + 10, -3), (bx0 + 56, 2), (bx0 + 102, -1))):
        poster = c.mask(lambda p: p.poly([(px, by0 + 10 + tilt), (px + 40, by0 + 10 - tilt), (px + 40, by0 + 82 - tilt), (px, by0 + 82 + tilt)]))
        c.put(poster, (222, 206, 168))
        c.put(c.mask(lambda p: (p.ellipse(px + 20, by0 + 36, 10, 12), p.rect(px + 8, by0 + 50, px + 32, by0 + 66))), (90, 70, 56), 0.8)
        c.put(c.mask(lambda p: p.rect(px + 6, by0 + 70, px + 34, by0 + 74)), (150, 60, 50), 0.8)
    c.put(c.mask(lambda p: (p.line([(bx0 + 76, by0 + 30), (bx0 + 76, by0 + 4)], 2.2), p.rect(bx0 + 70, by0 + 2, bx0 + 82, by0 + 6))), (200, 200, 210))
    # Lanterns on chains from the roof.
    for lx, ly in ((240, 120), (620, 60), (1080, 120)):
        c.put(c.mask(lambda p: p.line([(lx, 0), (lx, ly)], 0.9)), PAL["iron"])
        lantern(c, k, lx, ly + 10, 0.9)


def rubble_arch(c, x0, y0, x1, y1, tag, stone=ROCK_LIGHT, band=13.0):
    """A cave mouth faced with fitted stones, their joints packed dark."""
    rng = c.rand("rubble", tag)
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    spring = y0 + r
    inner = c.mask(lambda p: p.arch(x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 + 2))
    outer = c.mask(lambda p: p.arch(x0 - band, y0 - band, x1 + band, y1 + 2))
    ring = np.clip(outer - inner, 0, 1)
    contour(c, ring, (20, 24, 30), 0.8)
    c.put(ring, (34, 38, 46))
    stones = []
    for side in (-1, 1):
        y = y1
        while y > spring + 3:
            h = min(rng.uniform(13, 20), y - spring)
            ix, ox = cx + side * (r - 1), cx + side * (r + band - 0.8 - rng.uniform(0, 2.6))
            stones.append([(ix, y - 0.7), (ox, y - 0.7 - rng.uniform(0, 1.4)), (ox, y - h + 0.7 + rng.uniform(0, 1.4)), (ix, y - h + 0.7)])
            y -= h
    count = max(7, int(r * math.pi / 17)) | 1
    cuts = np.linspace(math.pi, math.tau, count + 1)
    for i, (t0, t1) in enumerate(zip(cuts, cuts[1:])):
        out = r + band - 0.8 - rng.uniform(0, 2.4) + (3.0 if i == count // 2 else 0)
        g0, g1 = t0 + 0.018, t1 - 0.018
        mid = (g0 + g1) / 2
        stones.append([(cx + q * math.cos(t), spring + q * math.sin(t)) for q, t in ((r - 1, g0), (out, g0), (out + 0.8, mid), (out, g1), (r - 1, g1))])
    for i, pts in enumerate(stones):
        m = c.mask(lambda p, pts=pts: p.poly(pts))
        m = np.clip(c.soften(m, 0.9) * 2.0 - 0.5, 0, 1)
        tone = scale(stone, rng.uniform(0.70, 0.98))
        solid(c, m, tone, light=0.16, shade=0.34, lip=0.9, foot=0.7)
        c.tone(m * (c.noise(("stone", tag, i), 40, 40, 3) - 0.5), 0.34)


def stair_passage(c, k):
    """The way up to the hub: worn steps climbing into a rock passage, light
    from the top of them."""
    g, x0, x1 = FLOOR, 46, 114
    hole = c.mask(lambda p: p.arch(x0, g - 126, x1, g))
    c.paint(hole, c.ramp([(g - 126, (70, 84, 96)), (g - 60, (32, 40, 50)), (g, (20, 26, 34))]))
    c.light(c.mask(lambda p: p.ellipse(96, g - 104, 30, 26), blur=10) * hole, (190, 214, 220), 0.45)
    for i in reversed(range(7)):
        sx, sy = x0 + 4 + i * 8.6, g - 15 * (i + 1)
        riser = c.mask(box(sx, sy, x1, sy + 15.6)) * hole
        solid(c, riser, mix(ROCK, ROCK_LIGHT, 0.15 + i * 0.12), ink=(22, 26, 32), ink_width=0.6, light=0.1, shade=0.4, lip=0, foot=0)
        tread = c.mask(box(sx, sy, x1, sy + 2.6)) * hole
        c.put(tread, mix(ROCK_LIGHT, (214, 226, 228), 0.2 + i * 0.09))
        c.tone(riser * (c.noise(("tread", i), 10, 6, 2) - 0.5), 0.3)
    rubble_arch(c, x0, g - 126, x1, g, "hub")


def docks_tunnel(c, k):
    """The timbered tunnel to the port's docks, an anchor on its board and a
    lantern on its post."""
    g, ink = FLOOR, (28, 20, 18)
    dark = c.mask(box(798, g - 112, 866, g))
    c.paint(dark, c.ramp([(g - 112, (12, 16, 22)), (g, (34, 40, 48))]))
    # Two more frames recede into the dark.
    for d, t in ((13, 0.34), (7, 0.52)):
        tone = scale((118, 80, 54), t)
        for q in ((798 + d, g - 112 + d, 804 + d, g), (860 - d, g - 112 + d, 866 - d, g), (798 + d, g - 112 + d, 866 - d, g - 106 + d)):
            solid(c, c.mask(box(*q)), tone, ink=(8, 10, 14), ink_width=0.5, light=0.1, shade=0.3, lip=0.5, foot=0)
    for i, y in enumerate((g - 4, g - 9, g - 13)):
        c.put(c.mask(box(804 + i * 7, y, 860 - i * 7, y + 3)), scale((118, 80, 54), 0.7 - i * 0.14))
    for x in (795, 861):
        solid(c, c.mask(box(x, g - 112, x + 9, g)), (118, 80, 54), ink=ink, light=0.2, shade=0.35, lip=0, foot=0, grain=0.24, grain_tag=("tunnel", x), vertical=True)
        c.put(c.mask(box(x, g - 112, x + 1.2, g)), (184, 138, 98), 0.7)
        rod(c, [(x - 1, g - 86), (x + 10, g - 83)], 2.6, ROPE, ink=ink, ink_width=0.4)
        rod(c, [(x - 1, g - 82), (x + 10, g - 79)], 2.6, ROPE, ink=ink, ink_width=0.4)
    solid(c, c.mask(lambda p: p.poly([(786, g - 121), (874, g - 123), (876, g - 109), (788, g - 108)])), (132, 92, 62), ink=ink, light=0.25, shade=0.35, lip=1.0, foot=0.8, grain=0.24, grain_tag="lintel")
    ax, ay = 830, g - 142
    for x in (ax - 14, ax + 14):
        rod(c, [(x, ay - 6), (x, g - 121)], 1.4, ROPE, ink=ink, ink_width=0.4)
    solid(c, c.mask(lambda p: p.poly([(ax - 23, ay - 14), (ax + 22, ay - 15), (ax + 24, ay + 12), (ax - 22, ay + 14)])), (150, 106, 70), ink=ink, light=0.25, shade=0.3, lip=1.0, foot=0.8,
          grain=0.22, grain_tag="anchor board")
    paint = (38, 54, 74)
    c.put(c.mask(lambda p: (p.line([(ax, ay - 7), (ax, ay + 9)], 2.0), p.line(curve([(ax - 9, ay + 2), (ax - 6, ay + 7.6), (ax, ay + 9.6), (ax + 6, ay + 7.6), (ax + 9, ay + 2)], closed=False), 2.0),
                            p.line([(ax - 5, ay - 4), (ax + 5, ay - 4)], 1.6), p.ring(ax, ay - 9, 2.8, 1.2),
                            p.poly([(ax - 11, ay + 3), (ax - 9, ay - 1), (ax - 6.4, ay + 3)]), p.poly([(ax + 11, ay + 3), (ax + 9, ay - 1), (ax + 6.4, ay + 3)]))), paint)
    rod(c, [(868, g - 112), (881, g - 112)], 1.6, (90, 92, 100), ink=ink, ink_width=0.5)
    _cargo.lantern(c, 880, g - 106, 1.0, hook=6)


def arena_mouth(c, k):
    """The scorched mouth of the Mockingbird's arena. Its glow is even and its
    floor is littered; what blows out of it is the room's to animate."""
    g, x0, x1 = FLOOR, 1164, 1250
    hole = c.mask(lambda p: p.arch(x0, g - 150, x1, g))
    c.paint(hole, c.ramp([(g - 150, (28, 12, 10)), (g - 70, (92, 34, 18)), (g, (206, 92, 38))]))
    c.light(c.mask(lambda p: p.ellipse(1207, g - 18, 34, 44), blur=12) * hole, (255, 170, 80), 0.5)
    ribs = c.mask(lambda p: [p.line([(x, g), (1207 + (x - 1207) * 0.45, g - 120)], 1.2) for x in np.arange(1172, 1246, 12)])
    c.put(ribs * hole, (60, 22, 14), 0.4)
    rubble_arch(c, x0, g - 150, x1, g, "arena", stone=(92, 80, 80))
    # The blast has blackened the stones, most of all over the crown.
    char = np.clip(1.0 - (c.y - (g - 165)) / 95, 0, 1) * (0.55 + 0.45 * c.noise("soot", 7, 7, 3))
    c.tint(np.clip(c.alpha - hole, 0, 1) * char, (22, 16, 18), 0.72)
    # Feathers that have settled on the sill.
    for fx, a, size in ((1178, 0.14, 1.0), (1200, -0.2, 0.8), (1229, 0.3, 1.1)):
        ca, sa = math.cos(a) * size, math.sin(a) * size
        def at(u, v, fx=fx, ca=ca, sa=sa):
            return (fx + ca * u - sa * v, g - 3.4 + sa * u + ca * v)
        vane = smooth(c, [at(-11, 0), at(-4, -3.2), at(6, -2.4), at(11, 0), at(6, 2), at(-4, 2.6)])
        solid(c, vane, (206, 210, 220), ink=(40, 40, 48), ink_width=0.5, light=0.2, shade=0.3, lip=0, foot=0)
        c.put(c.mask(lambda p: p.line([at(-14, 0.4), at(10, 0)], 0.6)), (96, 98, 108))


def longboat(c, k):
    """A clinker-built longboat drawn up on its keel and propped, two oars
    shipped across her thwarts."""
    x0, x1, g = 516, 706, FLOOR
    ink, oak = (34, 22, 18), (142, 92, 58)
    # Props under the bilge.
    for a, b in (((552, g), (566, g - 20)), ((668, g), (654, g - 20))):
        rod(c, [a, b], 4, scale(oak, 0.62), ink=ink)
    sheer = curve([(x0, g - 47), (x0 + 40, g - 38), (x0 + 95, g - 35), (x0 + 150, g - 40), (x1, g - 53)], closed=False)
    keel = curve([(x1 - 9, g - 28), (x1 - 26, g - 11), (x0 + 110, g - 4), (x0 + 44, g - 5), (x0 + 12, g - 18)], closed=False)
    hull = c.mask(lambda p: p.poly([*sheer, *keel]))
    # The inside of her far side shows over the near gunwale, with a thwart.
    far = c.mask(lambda p: p.poly([*[(x, y - 5) for x, y in sheer], *reversed(sheer)]))
    solid(c, far, scale(oak, 0.5), ink=ink, ink_width=0.7, light=0.05, shade=0.3, lip=0.8, foot=0)
    solid(c, hull, oak, ink=ink, ink_width=0.9, light=0.12, shade=0.42, lip=0, foot=0, grain=0.2, grain_tag="longboat", grain_cells=(3.0, 20.0))
    strakes = 5
    for i in range(1, strakes + 1):
        t = i / (strakes + 0.6)
        line = []
        for u in np.linspace(0, 1, 40):
            sx, sy = sheer[int(u * (len(sheer) - 1))]
            kx, ky = keel[int((1 - u) * (len(keel) - 1))]
            line.append((sx + (kx - sx) * t, sy + (ky - sy) * t))
        c.put(c.mask(lambda p, line=line: p.line(line, 1.1)) * hull, scale(oak, 0.42), 0.9)
        c.put(c.mask(lambda p, line=line: p.line([(x, y + 1.0) for x, y in line], 0.7)) * hull, mix(oak, (255, 226, 184), 0.45), 0.7)
        c.put(c.mask(lambda p, line=line: [p.ellipse(x, y - 1.8, 0.55, 0.55) for x, y in line[2:-2:3]]) * hull, (60, 48, 44), 0.8)
    # A painted band under the gunwale, and the stem and stern posts.
    band = [(x, y + 3.2) for x, y in sheer]
    c.put(c.mask(lambda p: p.line(band, 3.4)) * hull, (146, 48, 44))
    rod(c, sheer, 3.2, (186, 134, 88), ink=ink, ink_width=0.7)
    rod(c, curve([(x1 + 1, g - 57), (x1 - 5, g - 36), (x1 - 20, g - 14)], closed=False), 4.0, scale(oak, 0.9), ink=ink)
    rod(c, curve([(x0 - 1, g - 50), (x0 + 5, g - 30), (x0 + 16, g - 15)], closed=False), 4.0, scale(oak, 0.9), ink=ink)
    for (ax, ay), (bx, by) in (((540, g - 57), (676, g - 44)), ((560, g - 45), (690, g - 63))):
        d = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / d, (by - ay) / d
        rod(c, [(ax - ux * 8, ay - uy * 8), (bx, by)], 2.6, (176, 128, 84), ink=ink, ink_width=0.5)
        blade = [(ax - ux * 4 - uy * 1, ay - uy * 4 + ux * 1), (ax - ux * 24 - uy * 4, ay - uy * 24 + ux * 4), (ax - ux * 30, ay - uy * 30), (ax - ux * 24 + uy * 4, ay - uy * 24 - ux * 4), (ax - ux * 4 + uy * 1, ay - uy * 4 - ux * 1)]
        solid(c, smooth(c, blade), (190, 140, 92), ink=ink, ink_width=0.6, light=0.3, shade=0.3, lip=0.6, foot=0)


def coin(c, x, y, r, tilt=0.45, tone=1.0):
    c.put(c.mask(lambda p: p.ellipse(x, y + r * 0.22, r * 1.12, r * tilt * 1.2)), (92, 58, 22))
    c.put(c.mask(lambda p: p.ellipse(x, y, r, r * tilt)), scale((230, 178, 66), tone))
    c.put(c.mask(lambda p: p.ellipse(x - r * 0.12, y - r * 0.07, r * 0.62, r * tilt * 0.6)), scale((255, 224, 130), tone))


def treasure(c, k):
    """The quartermaster's heap: an iron-bound chest standing open in a drift
    of coin, with a goblet, a crown and a few stones in it."""
    g, cx = FLOOR, 940
    ink = (34, 20, 16)
    wood = (140, 84, 48)
    iron = (92, 94, 104)
    rng = c.rand("hoard")
    ridge = lambda x: 24 * math.exp(-((x - cx + 14) / 46) ** 2) + 17 * math.exp(-((x - cx - 48) / 30) ** 2)
    # The lid, thrown back.
    lid = smooth(c, [(cx - 25, g - 54), (cx - 25, g - 54), (cx - 22, g - 74), (cx - 12, g - 84), (cx + 20, g - 84), (cx + 31, g - 74), (cx + 34, g - 54), (cx + 34, g - 54)])
    solid(c, lid, scale(wood, 0.62), ink=ink, ink_width=0.9, light=0.1, shade=0.3, lip=1.0, foot=0, grain=0.2, grain_tag="lid")
    for x in (cx - 17, cx + 4, cx + 25):
        band = c.mask(box(x - 2, g - 90, x + 2.6, g - 54)) * lid
        solid(c, band, iron, light=0.3, shade=0.3, lip=0, foot=0)
    # Its hoard, heaped above the rim.
    for _ in range(90):
        x = rng.uniform(cx - 20, cx + 29)
        coin(c, x, g - 50 - rng.uniform(0, 9) * (1 - ((x - cx - 4) / 27) ** 2), rng.uniform(2.0, 2.8), rng.uniform(0.35, 0.8), rng.uniform(0.8, 1.05))
    # The chest.
    chest = c.mask(box(cx - 26, g - 48, cx + 35, g - 6))
    solid(c, chest, wood, ink=ink, ink_width=0.9, light=0.15, shade=0.35, lip=0, foot=0, grain=0.22, grain_tag="chest")
    for y in (g - 36, g - 23):
        c.put(c.mask(box(cx - 26, y, cx + 35, y + 0.9)), scale(wood, 0.45))
    for q in ((cx - 27, g - 51, cx + 36, g - 45), (cx - 27, g - 48, cx - 21, g - 6), (cx + 30, g - 48, cx + 36, g - 6), (cx - 11, g - 45, cx - 6, g - 6), (cx + 15, g - 45, cx + 20, g - 6)):
        solid(c, c.mask(box(*q)), iron, ink=ink, ink_width=0.5, light=0.3, shade=0.35, lip=0.7, foot=0)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.0, 1.0) for x in (cx - 24, cx - 8.5, cx + 17.5, cx + 33) for y in (g - 41, g - 30, g - 19)]), (190, 194, 204))
    lock = smooth(c, [(cx - 1, g - 50), (cx + 10, g - 50), (cx + 11, g - 39), (cx + 4.5, g - 33), (cx - 2, g - 39)])
    contour(c, lock, ink, 0.6)
    relief(c, lock, bump(c, cx + 4.5, g - 42, 8, 10, 3))
    c.put(c.mask(lambda p: (p.ellipse(cx + 4.5, g - 43, 1.4, 1.4), p.rect(cx + 3.9, g - 43, cx + 5.1, g - 38.6))), ink)
    # The drift in front: coin over coin, highest at the back.
    drift = [(x, g - ridge(x)) for x in np.linspace(cx - 84, cx + 96, 60)]
    bank = c.mask(lambda p: p.poly([(cx - 84, g), *drift, (cx + 96, g)]))
    contour(c, bank, ink, 0.7)
    c.put(bank, (150, 98, 34))
    pile = []
    for _ in range(620):
        x = rng.gauss(cx + 6, 40)
        top = ridge(x)
        if not cx - 82 < x < cx + 94 or top < 1.2:
            continue
        pile.append((g - rng.uniform(0.4, 1.0) * top - 0.6 if rng.random() < 0.6 else g - rng.uniform(0.0, 1.0) * top - 0.6, x))
    for y, x in sorted(pile):
        coin(c, x, y, rng.uniform(1.9, 2.9), rng.uniform(0.32, 0.62), rng.uniform(0.76, 1.08))
    for x in (cx - 92, cx - 88, cx + 99, cx + 106, cx + 103):
        coin(c, x, g - 1.2, 2.5, 0.42)
    # A goblet on its side, a crown, cut stones.
    gx, gy = cx - 42, g - 19
    goblet = smooth(c, [(gx - 8, gy - 5), (gx - 2, gy - 6.4), (gx + 4, gy - 2.4), (gx + 10, gy + 0.6), (gx + 13, gy - 1.6), (gx + 14.6, gy + 5), (gx + 9, gy + 3), (gx + 2, gy + 2.6), (gx - 5, gy + 5.4)])
    contour(c, goblet, ink, 0.6)
    relief(c, goblet, bump(c, gx - 1, gy, 9, 6, 3) + bump(c, gx + 11, gy + 1.6, 4, 5, 2))
    kx, ky = cx + 54, g - 18
    crown = c.mask(lambda p: p.poly([(kx - 11, ky + 4), (kx - 13, ky - 7), (kx - 7, ky - 2), (kx - 4, ky - 11), (kx, ky - 3), (kx + 4, ky - 11), (kx + 7, ky - 2), (kx + 13, ky - 7), (kx + 11, ky + 4)]))
    contour(c, crown, ink, 0.7)
    relief(c, crown, bump(c, kx, ky + 1, 13, 14, 5))
    for x, y in ((kx - 13, ky - 8), (kx - 4, ky - 12), (kx + 4, ky - 12), (kx + 13, ky - 8)):
        contour(c, c.mask(lambda p: p.ellipse(x, y, 1.5, 1.5)), ink, 0.4)
        c.put(c.mask(lambda p: p.ellipse(x, y, 1.5, 1.5)), (246, 214, 130))
    for x, y, r, col in ((kx, ky + 0.6, 2.2, (196, 44, 58)), (cx - 18, g - 17, 3.0, (52, 150, 116)), (cx + 26, g - 9, 2.8, (72, 116, 206)), (cx - 60, g - 6, 2.6, (196, 44, 58))):
        gem = c.mask(lambda p: p.poly([(x - r, y - r * 0.2), (x - r * 0.5, y - r * 0.8), (x + r * 0.5, y - r * 0.8), (x + r, y - r * 0.2), (x, y + r)]))
        contour(c, gem, ink, 0.5)
        c.paint(gem, c.ramp([(y - r, mix(col, (255, 255, 255), 0.55)), (y + r, scale(col, 0.6))]))
        c.put(c.mask(lambda p: p.poly([(x - r * 0.5, y - r * 0.7), (x + r * 0.1, y - r * 0.7), (x - r * 0.2, y - r * 0.2), (x - r * 0.8, y - r * 0.2)])), (255, 255, 255), 0.6)


def perch(c, k):
    """The parrot's perch: a turned stand with a feed cup, its bar worn and
    chewed at one end."""
    px, g = 1072, FLOOR
    ink, wood = (34, 22, 18), (134, 90, 58)
    foot = smooth(c, [(px - 23, g), (px - 23, g), (px - 20, g - 4), (px - 6, g - 7), (px + 6, g - 7), (px + 20, g - 4), (px + 23, g), (px + 23, g)])
    solid(c, foot, wood, ink=ink, light=0.3, shade=0.35, lip=0.8, foot=0, grain=0.18, grain_tag="perch foot")
    solid(c, c.mask(box(px - 2.4, g - 97, px + 2.4, g - 6)), wood, ink=ink, ink_width=0.7, light=0.15, shade=0.25, lip=0, foot=0, grain=0.2, grain_tag="perch post", vertical=True)
    c.put(c.mask(box(px - 1.6, g - 97, px - 0.6, g - 7)), mix(wood, (255, 226, 184), 0.5), 0.8)
    for y, r in ((g - 12, 5), (g - 40, 4), (g - 45, 5), (g - 50, 4), (g - 90, 4.4)):
        solid(c, c.mask(lambda p, y=y, r=r: p.ellipse(px, y, r, 2.3)), wood, ink=ink, ink_width=0.5, light=0.4, shade=0.3, lip=0, foot=0)
    bar = smooth(c, [(px - 28, g - 101), (px - 10, g - 102.4), (px + 26, g - 102), (px + 28, g - 99.4), (px + 26, g - 97), (px - 10, g - 97), (px - 27, g - 97.6)])
    solid(c, bar, (158, 110, 72), ink=ink, ink_width=0.7, light=0.35, shade=0.35, lip=0.8, foot=0, grain=0.2, grain_tag="perch bar")
    c.put(c.mask(lambda p: [p.poly([(px - 26 + i * 4.4, g - 102.6), (px - 24.4 + i * 4.4, g - 100), (px - 22.8 + i * 4.4, g - 102.6)]) for i in range(3)]), scale(wood, 0.45))
    rod(c, curve([(px + 17, g - 97), (px + 17, g - 92), (px + 20, g - 90)], closed=False), 1.1, (150, 152, 160), ink=ink, ink_width=0.4)
    cup = smooth(c, [(px + 12, g - 92), (px + 12, g - 92), (px + 28, g - 92), (px + 28, g - 92), (px + 25, g - 85), (px + 15, g - 85)])
    contour(c, cup, ink, 0.5)
    relief(c, cup, bump(c, px + 20, g - 89, 9, 6, 3))
    c.put(c.mask(lambda p: [p.ellipse(px + 14 + i * 2.4, g - 92.6 - (i % 2) * 0.8, 1.4, 1.0) for i in range(6)]), (214, 184, 110))


def skyship_pennant(c, k):
    """The pennant with a sail that marks the skyship door on the upper
    lookout. The lookouts are the room's Structure cells."""
    pennant = c.mask(lambda p: p.poly([(HATCH_X - 23, 188), (HATCH_X + 23, 188),
                                      (HATCH_X + 23, 215), (HATCH_X, 210), (HATCH_X - 23, 215)]))
    c.put(pennant, (49, 91, 114))
    c.put(c.mask(lambda p: p.poly([(HATCH_X - 9, 204), (HATCH_X + 7, 204),
                                  (HATCH_X + 3, 193)])), (231, 219, 177))
    rope_line(c, [(HATCH_X - 24, 187), (HATCH_X + 24, 187)], 2, ROPE)


PIECES: Dict[str, Piece] = {
    "cove_skyship_pennant": Piece((HATCH_X - 32, 180, HATCH_X + 32, 220), skyship_pennant),
    "cove_cave_moon_path": TL.body((556, 364, 724, 424), TL.loop(moon_path), px=3, frames=12, frame_ms=140),
    "cove_cave": Piece((0, 0, W, FLOOR), cove_cave),
    "cove_stair_passage": Piece((30, FLOOR - 144, 130, FLOOR), stair_passage),
    "cove_docks_tunnel": Piece((780, FLOOR - 160, 900, FLOOR), docks_tunnel),
    "cove_arena_mouth": Piece((1148, FLOOR - 168, 1266, FLOOR), arena_mouth),
    "cove_longboat": Piece((500, FLOOR - 70, 716, FLOOR), longboat),
    "cove_treasure": Piece((840, FLOOR - 90, 1052, FLOOR), treasure),
    "cove_perch": Piece((1040, FLOOR - 106, 1104, FLOOR), perch),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
