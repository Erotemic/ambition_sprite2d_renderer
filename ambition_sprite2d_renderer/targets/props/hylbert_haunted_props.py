"""The large props of the haunted floors of Hylbert's Hotel.

Each prop is its own target, with its feet on the lower edge of its frame:

- ``hylbert_spectral_gap``: a hole in the floor that keeps the space from
  turning. Two strings of light cross it, the eigenvalues at the edges of the
  gap, each in its own standing wave. Over the hole an armillary turns round a
  level ring that does not tilt. ``idle`` 8 frames.
- ``hylbert_wallpaper_panel``: the wall of the wing, a section of four bays:
  pictures, a worn mirror, a tall window, a tapestry. The section repeats, and
  the opening of its window is almost clear. Its height is the height of the
  room, and its trim is sized to a door of 126 units.
- ``hylbert_room_door``: the door of a guest room, cut from the same stone as
  the trim of the wall.
- ``hylbert_lift_gate``: the service lift's scissor gate, shut and chained,
  with its floor dial and an OUT OF ORDER card.
- ``hylbert_treasury_seal``: the bars of the vault, and a lock of light. The barrier that the Gram Reaper's fall takes away.
  ``idle`` 8.

A prop is an object: no living thing and no reward is painted in one.
What does not move is a ``still`` layer, painted one time for all frames. No
drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np
from PIL import Image

from ._district_props import DoorLeaf, Piece, targets
from ._finish import bump, contour, curve, relief, rod, smooth, solid
from ._flame import GHOST, glow
from ._town_kit import Canvas, box, mix, scale

INK = (24, 14, 34)
WINE = (92, 36, 54)
TUBE = (184, 136, 72)
WEB = (206, 214, 222)
CARD = (226, 212, 176)
ROSE = (226, 92, 206)
#: Five tones each, from the hollow to the glint (`_finish.relief`).
BRASS = ((44, 26, 32), (104, 68, 44), (178, 128, 66), (228, 186, 106), (255, 240, 190))
STONE = ((24, 15, 34), (46, 31, 58), (72, 51, 86), (104, 78, 116), (152, 122, 156))
IRON = ((14, 12, 24), (38, 36, 54), (76, 74, 98), (130, 130, 156), (214, 220, 238))
#: The wall stands behind everything, so its tones stay close together.
WALL = ((22, 14, 32), (40, 27, 52), (60, 42, 74), (84, 62, 98), (120, 94, 128))


# --- shapes ------------------------------------------------------------------------


def inside(c, x0, y0, x1, y1):
    """How far each point is inside a box, in units."""
    return np.minimum(np.minimum(c.x - x0, x1 - c.x), np.minimum(c.y - y0, y1 - c.y))


def lancet(c, x0, y0, x1, y1):
    """How far each point is inside a pointed arch whose tip is at `y0`."""
    w = x1 - x0
    spring = y0 + w * 0.866
    tip = np.minimum(w - np.hypot(c.x - x0, c.y - spring), w - np.hypot(c.x - x1, c.y - spring))
    return np.where(c.y < spring, tip, np.minimum(np.minimum(c.x - x0, x1 - c.x), y1 - c.y))


def cover(c, d):
    """The mask of a distance field."""
    return np.clip(d * c.k + 0.5, 0.0, 1.0).astype(np.float32)


def moulding(c, d, profile, metal, *, ink=0.8, hole=None):
    """Carve a distance field: `profile` gives (depth inside, height) pairs."""
    m = cover(c, d) if hole is None else cover(c, d) * (1.0 - cover(c, hole))
    if ink:
        contour(c, m, INK, ink)
    relief(c, m, np.interp(d, *zip(*profile)).astype(np.float32), metal)
    return m


def loop(x, y, r, tall=1.0, n=40):
    """The hotel's mark, an infinity `2 r` wide."""
    out = []
    for a in np.linspace(0, math.tau, n + 1):
        k = r / (1 + math.sin(a) ** 2)
        out.append((x + k * math.cos(a), y + k * math.sin(a) * math.cos(a) * 1.25 * tall))
    return out


def ellipse(x, y, rx, ry, a0=0.0, a1=math.tau, n=40):
    return [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(a0, a1, n)]


def neon(c, paths, width, amount=1.0, tone=GHOST[1], heart=GHOST[2]):
    """Lines of light: a bloom, the light, and its white heart."""
    def pen(w):
        return lambda p: [p.line(path, w) for path in paths]
    c.put(c.mask(pen(width * 3.4), blur=width * 1.7), tone, 0.55 * amount)
    c.put(c.mask(pen(width * 1.5)), tone, 0.85 * amount)
    c.put(c.mask(pen(width * 0.6)), heart, amount)


def stars(c, spots, t, tone=GHOST[2]):
    """Four-point glints (x, y, size, phase), each on its own clock."""
    for x, y, size, phase in spots:
        beat = max(0.0, math.sin(math.tau * (t + phase)))
        if beat > 0.05:
            r, w = size * beat, size * 0.13
            c.put(c.mask(lambda p: (p.poly([(x - r, y), (x, y - w), (x + r, y), (x, y + w)]),
                                    p.poly([(x, y - r * 1.3), (x + w, y), (x, y + r * 1.3), (x - w, y)]))), tone, 0.4 + 0.6 * beat)


def motes(c, t, tag, n, x0, x1, foot, rise):
    """Sparks that climb `rise` in one loop, and fade in and out."""
    rng = c.rand("motes", tag)
    for _ in range(n):
        x, y, phase, r = rng.uniform(x0, x1), rng.uniform(foot - rise * 0.6, foot), rng.random(), rng.uniform(0.5, 1.2)
        life = (t + phase) % 1.0
        at = (x + 2.0 * math.sin(math.tau * (life + phase)), y - rise * life)
        c.put(c.mask(lambda p: p.ellipse(*at, r)), GHOST[2], 0.9 * math.sin(math.pi * life))


# --- the spectral gap ---------------------------------------------------------------

#: The gap is this wide, and its lip is this far below the top of its frame.
GAP_W, GAP_H, LIP = 256, 224, 224 / 3


def bank(c, side):
    """One broken edge of the floor: marble, a brass joist and the stones below."""
    rng = c.rand("bank", side)
    def at(x, y):
        return (x if side < 0 else GAP_W - x, y)
    # The stones come first; the floor lies on them.
    y, k = LIP + 15, 0
    while y < GAP_H:
        high = rng.uniform(15, 21)
        reach = 15 + 8 * math.sin(k * 1.9 + side) + rng.uniform(-2, 4) - k * 0.5
        edges = [-2, reach * rng.uniform(0.35, 0.6), reach]
        for a, b in zip(edges, edges[1:]):
            if b - a < 3:
                continue
            stone = c.mask(lambda p, a=a, b=b, y=y, high=high: p.poly([at(a + 0.6, y + 0.6), at(b - 1.6, y + 0.4), at(b, y + 2.4), at(b - 0.8, y + high - 1.6), at(b - 2.4, y + high), at(a + 0.6, y + high)]))
            solid(c, stone, scale((78, 58, 98), max(0.42, 1.0 - k * 0.09) * rng.uniform(0.92, 1.08)), ink=INK, light=0.12, shade=0.4, lip=1.1)
        y, k = y + high, k + 1
    joist = c.mask(lambda p: p.poly([at(-2, LIP + 8), at(19, LIP + 8), at(23, LIP + 11), at(19, LIP + 16), at(-2, LIP + 16)]))
    contour(c, joist, INK, 0.9)
    relief(c, joist, np.interp(c.y, [LIP + 8, LIP + 9.5, LIP + 14, LIP + 16], [0, 2, 2, 0]).astype(np.float32), BRASS)
    for i, (a, b) in enumerate(((-2, 9), (9, 18), (18, 27))):
        chip = [at(a, LIP), at(b, LIP)] + ([at(b + 3, LIP + 3), at(b - 1, LIP + 5), at(b + 1, LIP + 8)] if i == 2 else [at(b, LIP + 8)]) + [at(a, LIP + 8)]
        tone = (188, 178, 204) if i % 2 == 0 else (74, 66, 106)
        solid(c, c.mask(lambda p, chip=chip: p.poly(chip)), tone, ink=INK, light=0.2, shade=0.25, lip=1.2, lip_colour=(240, 232, 250))
    # The light of the gap on the broken ends.
    lit = np.clip(1.0 - np.abs((c.x if side < 0 else GAP_W - c.x) - 24) / 15, 0, 1) * np.clip(1.0 - (c.y - LIP) / 120, 0.25, 1)
    c.light(lit * c.alpha * (c.y > LIP), GHOST[1], 0.42)


def gap_void(c):
    """The deep: night, two veils of light with the dark between them, stars."""
    hole = cover(c, c.y - LIP - 1)
    c.paint(hole, c.ramp([(LIP, (40, 26, 84)), (LIP + 34, (22, 14, 56)), (LIP + 74, (8, 6, 24)), (LIP + 112, (16, 18, 54)), (GAP_H, (18, 74, 96))]))
    veil = c.noise("veil", 5, 7, 4)
    wave = c.y + 9 * np.sin(c.x / 21.0) + 26 * (veil - 0.5)
    for y, reach, tone, amount in ((LIP + 24, 26, (150, 70, 214), 0.75), (LIP + 34, 13, ROSE, 0.5), (LIP + 118, 32, (32, 150, 170), 0.75)):
        c.light(hole * np.clip(1 - np.abs(wave - y) / reach, 0, 1) ** 1.5 * (0.35 + 0.65 * veil), tone, amount)
    # The far edge of the hole: a thin line of the same floor.
    tiles = [[(x, LIP), (x + 16, LIP), (x + 16 - (x - 120) * 0.02, LIP + 4), (x - (x - 136) * 0.02, LIP + 4)] for x in range(0, GAP_W, 16)]
    c.put(cover(c, inside(c, -4, LIP, GAP_W + 4, LIP + 7)), INK)
    for i in (0, 1):
        c.put(c.mask(lambda p: [p.poly(q) for q in tiles[i::2]]), ((128, 116, 152), (62, 54, 92))[i])
    c.put(cover(c, 0.45 - np.abs(c.y - LIP - 0.5)), (214, 204, 232), 0.8)
    c.put(cover(c, 0.8 - np.abs(c.y - LIP - 5.4)), (92, 62, 128))
    rng = c.rand("stars")
    spots = [(rng.uniform(26, 230), rng.uniform(LIP + 10, GAP_H - 14), rng.choice((0.35, 0.45, 0.6, 0.9))) for _ in range(90)]
    c.put(c.mask(lambda p: [p.ellipse(*s) for s in spots]), (226, 240, 255), 0.8)


def debris(c):
    """What fell in and did not fall down: it hangs level and still."""
    for x, y, turn, tone in ((62, 118, 0.3, (188, 178, 204)), (196, 124, -0.5, (74, 66, 106)), (84, 158, 0.9, (74, 66, 106)), (170, 164, 0.2, (188, 178, 204))):
        ca, sa = math.cos(turn), math.sin(turn)
        tile = [(x + ca * u - sa * v, y + (sa * u + ca * v) * 0.6) for u, v in ((-7, -6), (6, -7), (7, 2), (3, 7), (-6, 6))]
        c.put(c.mask(lambda p, tile=tile: p.poly([(a, b + 2.6) for a, b in tile])), INK)
        solid(c, c.mask(lambda p, tile=tile: p.poly(tile)), tone, ink=INK, ink_width=0.7, light=0.3, shade=0.3, lip=0.8)


def string_of(t, y, half, n, swing, turn=0.0):
    """A string held at each end, in its `n`th standing wave."""
    now = math.cos(math.tau * (t + turn))
    return [(GAP_W / 2 + x, y + swing * now * math.sin(n * math.pi * (x + half) / (2 * half))) for x in np.linspace(-half, half, 16 * n + 1)]


def spectral_gap(c, _k, t):
    c.still("void", gap_void)
    x, level = GAP_W / 2, 34
    # The light the armillary lets down into the hole: it holds the space.
    beam = np.clip(1.0 - np.abs(c.x - x) / (5 + np.clip(c.y - level, 0, 200) * 0.24), 0, 1) * np.clip((c.y - level - 8) / 20, 0, 1) * np.clip((GAP_H - c.y) / 150, 0, 1)
    c.put(beam ** 1.3, GHOST[1], 0.34 + 0.05 * math.sin(math.tau * t))
    c.still("debris", debris)
    for y, half, n, swing, tone, heart in ((LIP + 26, 104, 2, 6.5, ROSE, (255, 232, 252)), (LIP + 100, 107, 3, 6.0, GHOST[1], GHOST[2])):
        # The track of the string: where it was, and where it goes.
        tracks = [string_of(0, y, half, n, swing * k) for k in (1.0, 0.5, -0.5, -1.0)]
        c.put(c.mask(lambda p: [p.line(path, 0.6) for path in tracks]), tone, 0.45)
        neon(c, [string_of(t, y, half, n, swing)], 1.8, 1.0, tone, heart)
    c.still("west", lambda s: bank(s, -1))
    c.still("east", lambda s: bank(s, 1))
    c.still("pins", gap_pins)
    neon(c, [[(27, LIP + 1), (30, LIP + 3), (26, LIP + 5), (28, LIP + 8)], [(229, LIP + 1), (226, LIP + 3), (230, LIP + 5), (228, LIP + 8)]], 0.9, 0.7 + 0.2 * math.sin(math.tau * t))
    armillary(c, x, level, 29, t)
    motes(c, t, "gap", 20, 34, 222, GAP_H - 20, 90)


def gap_pins(c):
    """The brass pins that hold the ends of the strings."""
    for y, half in ((LIP + 26, 104), (LIP + 100, 107)):
        for side in (-1, 1):
            px = GAP_W / 2 + side * half
            boss = bump(c, px, y, 4.2, height=3.6)
            rod(c, [(px + side * 14, y), (px, y)], 3.0, TUBE, ink=INK)
            contour(c, np.clip(boss * 2, 0, 1), INK, 0.7)
            relief(c, np.clip(boss * 2, 0, 1), boss, BRASS)


def armillary(c, x, y, r, t):
    """Rings that turn about a level ring. The level ring holds still."""
    glow(c, x, y, y, GHOST[1], 0.5, t)
    near, far = [], []
    for k, (size, tilt) in enumerate(((1.0, 0.5), (0.82, -0.6), (0.64, 1.2))):
        # Half a turn brings a ring back to itself, so one loop is one half turn.
        spin = math.pi * t * (1 if k % 2 == 0 else -1) + k * 1.1
        pts = []
        for a in np.linspace(0, math.tau, 49):
            u, v = r * size * math.cos(a), r * size * math.sin(a)
            px, pz = u * math.cos(spin), u * math.sin(spin)
            pts.append((x + px * math.cos(tilt) - v * math.sin(tilt), y + px * math.sin(tilt) + v * math.cos(tilt), pz))
        for a, b in zip(pts, pts[1:]):
            (near if a[2] + b[2] > 0 else far).append([a[:2], b[:2]])
    c.put(c.mask(lambda p: [p.line(s, 1.5) for s in far]), (34, 120, 140), 0.9)
    level = ellipse(x, y, r * 1.45, r * 0.30)
    c.put(c.mask(lambda p: p.line(level[20:], 1.9)), (150, 104, 60))
    gem = [(x, y - 9), (x + 6, y), (x, y + 9), (x - 6, y)]
    c.put(c.mask(lambda p: p.poly(gem), blur=3.0), ROSE, 0.8)
    contour(c, c.mask(lambda p: p.poly(gem)), INK, 0.8)
    c.put(c.mask(lambda p: p.poly(gem)), (150, 70, 214))
    c.put(c.mask(lambda p: p.poly([gem[0], gem[3], (x, y + 1)])), ROSE)
    c.put(c.mask(lambda p: p.poly([(x, y - 6), (x + 2, y), (x, y + 6), (x - 2, y)])), (255, 246, 255))
    neon(c, near, 1.1, 0.9)
    rod(c, level[:21], 2.2, TUBE, ink=INK, ink_width=0.6)
    for side in (-1, 1):
        c.put(c.mask(lambda p, side=side: p.ellipse(x + side * r * 1.45, y, 2.9)), INK)
        c.put(c.mask(lambda p, side=side: p.ellipse(x + side * r * 1.45, y, 2.2)), (246, 208, 128))
    stars(c, [(x + r * 1.45 * math.cos(math.tau * t), y + r * 0.30 * math.sin(math.tau * t), 6, 0.25 - t)], t)


# --- the wall -----------------------------------------------------------------------

#: The wall is four bays of this width. A unit of it is 1.375 of the room's.
BAY, WALL_H = 288, 512
#: The top of the panelling, and of the skirting. A door's head is at 420.
DADO, SKIRT = 468, 499
PAPER = (66, 46, 82)
FADED = (92, 66, 104)


def area(c, x0, y0, x1, y1, draw, dx=0, dy=0):
    """Paint one part of the wall on a canvas of its own size. The part is
    drawn at these bounds and hung (dx, dy) from there."""
    part = Canvas(c.tag, x1 - x0, y1 - y0, (float(x0), float(y0)), c.k / 2)
    at = (slice(int((y0 + dy - c.o[1]) * c.k), int((y1 + dy - c.o[1]) * c.k)), slice(int((x0 + dx - c.o[0]) * c.k), int((x1 + dx - c.o[0]) * c.k)))
    part.rgb[:], part.alpha[:] = c.rgb[at], c.alpha[at]
    draw(part)
    c.rgb[at], c.alpha[at] = part.rgb, part.alpha


def band(c, y0, y1, profile, metal=WALL):
    """A moulding that runs the length of the wall."""
    m = cover(c, np.minimum(c.y - y0, y1 - c.y))
    contour(c, m, INK, 0.8)
    relief(c, m, np.interp(c.y, *zip(*profile)).astype(np.float32), metal)


def wall_common(c):
    """What each bay has: striped paper, the panelling, the trim, a pilaster
    whose middle is the edge of the bay."""
    c.paint(np.ones_like(c.x), c.ramp([(0, scale(PAPER, 0.62)), (300, PAPER), (DADO, scale(PAPER, 0.92))]))
    c.tone(np.where(np.floor(c.x / 12) % 2 == 0, 1.0, -1.0), 0.035)
    sprigs = []
    for row in range(10):
        for col in range(12):
            x, y = 12 + col * 24, 46 + row * 44 + (col % 2) * 22
            sprigs += [loop(x, y, 4.2, n=20), [(x, y - 9), (x, y + 9)]]
    c.put(c.mask(lambda p: [p.line(path, 0.8) for path in sprigs]), FADED, 0.55)

    def dado(d):
        d.paint(np.ones_like(d.x), d.ramp([(DADO, (62, 40, 60)), (WALL_H, (36, 23, 42))]))
        for k in range(4):
            x = 14 + k * 66
            moulding(d, inside(d, x, DADO + 9, x + 62, SKIRT - 3), ((0, 0), (1.2, 1.6), (2.4, 0.3), (4.4, 0.3), (6.4, 1.6)), WALL, ink=0.6)
        band(d, DADO, DADO + 6, ((DADO, 0), (DADO + 1.5, 2.2), (DADO + 3.5, 2.2), (DADO + 6, 0)))
        d.put(cover(d, 0.45 - np.abs(d.y - DADO - 0.9)), (178, 136, 120), 0.6)
        band(d, SKIRT, WALL_H + 4, ((SKIRT, 0), (SKIRT + 2, 1.8), (SKIRT + 4, 0.8), (WALL_H + 4, 0.8)))
    area(c, 0, DADO - 2, BAY, WALL_H, dado)
    area(c, 0, 0, BAY, 40, lambda d: (band(d, -4, 34, ((-4, 4), (8, 4), (10, 1), (17, 1), (21, 4), (28, 4), (34, 0))),
                                      [relief(d, t, np.clip(d.soften(t, 0.8) * 2.4, 0, 2), WALL) for t in [d.mask(lambda p: [p.rect(x + 2, 11, x + 8, 17) for x in range(0, BAY, 12)])]]))

    def pilaster(side):
        def go(d):
            u = d.x if side == 0 else BAY - d.x
            post = cover(d, 10.0 - u)
            contour(d, post, INK, 0.8)
            flute = 1.0 * np.clip(np.cos(u * math.tau / 5.0), 0, 1) * (u < 8) * (d.y > 74) * (d.y < DADO - 22)
            relief(d, post, (np.interp(10.0 - u, [0, 1.4, 2.6], [0, 2.0, 2.0]) - flute).astype(np.float32), WALL)
            for y0, y1, wide in ((34, 48, 15), (48, 66, 12.5), (DADO - 16, DADO + 7, 13), (SKIRT - 4, WALL_H + 6, 14)):
                moulding(d, np.minimum(wide - u, np.minimum(d.y - y0, y1 - d.y)), ((0, 0), (2, 2.4), (4, 2.4), (5, 1.2)), WALL)
        return go
    area(c, 0, 30, 20, WALL_H, pilaster(0))
    area(c, BAY - 20, 30, BAY, WALL_H, pilaster(1))


def curtain(c, x, way):
    """A heavy curtain, tied back: `way` is the side it is drawn to."""
    def at(u, y):
        return (x + way * u, y)
    for pts in (((0, 138), (0, 138), (-34, 138), (-34, 138), (-27, 250), (-9, 356), (-9, 356), (6, 356), (6, 356), (5, 250)),
                ((6, 356), (6, 356), (-9, 356), (-9, 356), (-18, 410), (-20, DADO - 1), (-20, DADO - 1), (7, DADO - 1), (7, DADO - 1), (9, 410))):
        m = smooth(c, [at(*q) for q in pts])
        solid(c, m, (98, 40, 72), ink=INK, light=0.08, shade=0.45, lip=0)
        pull = np.clip((356 - c.y) / 218, 0, 1) if pts[0][1] < 300 else np.clip((c.y - 356) / 112, 0, 1) * 0.5
        c.tone(m * np.sin((c.x - x) * way / (1.3 + 1.9 * pull) + 2.0 * pull), 0.30)
    tie = c.mask(lambda p: p.poly([at(-10, 351), at(7, 354), at(7, 361), at(-10, 359)]))
    solid(c, tie, (170, 122, 84), ink=INK, ink_width=0.6)
    solid(c, c.mask(lambda p: p.poly([at(3, 360), at(8, 360), at(9, 374), at(2, 374)])), (150, 104, 76), ink=INK, ink_width=0.6)


def wall_window(c):
    x = 144
    d = lancet(c, 86, 128, 202, 452)
    c.put(np.clip(1 - np.abs(d) / 34, 0, 1) ** 2, (84, 120, 150), 0.20)
    moulding(c, d, ((0, 0), (1.5, 2.4), (4, 2.4), (5, 0.9), (8, 0.9), (10, 3.0), (12, 0)), WALL, ink=1.0)
    glass = cover(c, d - 11.5)
    bars = [[(x, 214), (x, 460)], [(90, 330), (198, 330)], [(90, 396), (198, 396)], ellipse(x, 194, 17, 17)]
    bars += [curve([(x0, 286), (x0 + 3, 262), (x0 + 23, 226), (x0 + 23, 226), (x0 + 43, 262), (x0 + 46, 286)], closed=False) for x0 in (98, 144)]
    frame = c.mask(lambda p: [p.line(b, 4.0) for b in bars])
    lead = c.mask(lambda p: [p.line([(u, 215), (u, 460)], 0.8) for u in (121, 167)] + [p.line([(90, v), (198, v)], 0.8) for v in (297, 363, 424)] + [p.line(loop(x, 194, 12), 1.8)])
    clear = glass * (1.0 - frame) * (1.0 - lead)
    c.put(glass, INK)
    relief(c, glass * frame, np.clip(c.soften(frame, 0.9) * 2.4, 0, 2.2), WALL)
    c.alpha *= 1.0 - 0.9 * clear
    c.light(np.clip(1 - np.abs(d - 11) / 3, 0, 1) * (c.x > x) * (1 - clear), (100, 170, 200), 0.26)
    moulding(c, inside(c, 78, 450, 210, 461), ((0, 0), (2, 2.6), (4, 2.6), (5.5, 3.2)), WALL)
    curtain(c, 72, -1)
    curtain(c, 216, 1)
    # The pelmet, with a scalloped edge.
    pelmet = c.mask(lambda p: p.poly([(38, 122), (250, 122), (250, 141)] + [(250 - k * 212 / 64, 141 + 9 * abs(math.sin(k * math.pi / 8))) for k in range(65)]))
    solid(c, pelmet, (110, 44, 78), ink=INK, light=0.12, shade=0.4, lip=0)
    c.tone(pelmet * np.sin(c.x * math.tau / 26.5), 0.16)
    c.put(np.clip(pelmet - np.roll(pelmet, -int(2.0 * c.k), axis=0), 0, 1), (176, 128, 88), 0.8)
    moulding(c, inside(c, 34, 114, 254, 124), ((0, 0), (1.6, 2.2), (3.4, 1.2), (5, 2.2)), BRASS)
    c.tint(cover(c, inside(c, 34, 114, 254, 124)), scale(PAPER, 0.7), 0.45)


def picture(c, x0, y0, x1, y1, paint, wire=True):
    """A framed picture; `paint(c, m)` fills its canvas."""
    if wire:
        c.put(c.mask(lambda p: p.line([(x0 + 6, y0 + 2), ((x0 + x1) / 2, y0 - 12), (x1 - 6, y0 + 2)], 0.7)), scale(PAPER, 0.4))
    d = inside(c, x0, y0, x1, y1)
    m = cover(c, d)
    contour(c, m, INK, 1.0)
    relief(c, m, np.interp(d, [0, 1.6, 3.2, 4.4, 6.6], [0, 2.6, 2.6, 0.8, 1.4]).astype(np.float32), BRASS)
    c.tint(m, scale(PAPER, 0.7), 0.35)
    c.put(cover(c, d - 6.4), INK)
    paint(c, cover(c, d - 7.2))


def night_hill(x, y, r):
    """The hotel on its hill, under a moon."""
    def paint(c, m):
        c.paint(m, c.ramp([(y - r, (44, 48, 84)), (y + r * 0.4, (112, 92, 128)), (y + r, (60, 48, 78))]))
        c.put(m * c.mask(lambda p: p.ellipse(x + r * 0.45, y - r * 0.4, r * 0.2)), (214, 204, 200), 0.85)
        c.put(m * smooth(c, [(x - r * 2, y + r * 1.3), (x - r * 1.6, y + r * 0.5), (x - r * 0.3, y + r * 0.12), (x + r * 1.0, y + r * 0.55), (x + r * 2, y + r * 1.3)]), (40, 32, 56))
        c.put(m * c.mask(lambda p: (p.rect(x - r * 0.55, y - r * 0.2, x - r * 0.05, y + r * 0.25), p.poly([(x - r * 0.62, y - r * 0.2), (x - r * 0.3, y - r * 0.55), (x + r * 0.02, y - r * 0.2)]), p.rect(x - r * 0.05, y, x + r * 0.2, y + r * 0.3))), (40, 32, 56))
        c.put(m * c.mask(lambda p: [p.rect(x - r * 0.42 + u * r * 0.2, y - r * 0.06, x - r * 0.35 + u * r * 0.2, y + r * 0.05) for u in (0, 1)]), (226, 178, 112), 0.8)
    return paint


def figure(x, y, r):
    """An old plate of geometry: a circle, its axes and its infinity."""
    def paint(c, m):
        c.paint(m, c.ramp([(y - r, (164, 144, 134)), (y + r, (126, 106, 110))]))
        lines = [ellipse(x, y, r * 0.62, r * 0.62), ellipse(x, y, r * 0.62, r * 0.24), [(x - r * 0.8, y), (x + r * 0.8, y)], [(x, y - r * 0.8), (x, y + r * 0.8)]]
        c.put(m * c.mask(lambda p: [p.line(q, 0.8) for q in lines]), (74, 48, 70), 0.9)
    return paint


def wall_pictures(c):
    picture(c, 92, 246, 196, 330, night_hill(144, 288, 38))
    picture(c, 58, 382, 100, 436, figure(79, 409, 16))
    picture(c, 116, 392, 166, 430, night_hill(141, 411, 16))
    # One is gone: its nail, and the paper it kept from the light.
    c.put(cover(c, inside(c, 186, 384, 228, 440)), mix(PAPER, (150, 104, 146), 0.30), 0.8)
    c.put(c.mask(lambda p: p.ellipse(207, 379, 1.6)), (190, 160, 130))


def wall_tapestry(c):
    x, top, foot = 144, 172, 424
    cloth = c.mask(lambda p: p.poly([(94, top), (194, top), (194, foot - 26), (x + 25, foot - 13), (x, foot), (x - 25, foot - 13), (94, foot - 26)]))
    solid(c, cloth, (52, 66, 98), ink=INK, light=0.1, shade=0.42, lip=0)
    hem = c.mask(lambda p: [p.line(q, 3.0) for q in ([(101, top), (101, foot - 34), (x, foot - 10), (187, foot - 34), (187, top)], [(101, top + 26), (187, top + 26)], [(101, foot - 66), (187, foot - 66)])])
    c.put(hem * cloth, (160, 118, 92), 0.85)
    c.put(c.mask(lambda p: [p.line(q, 2.0) for q in (ellipse(x, 278, 34, 34), ellipse(x, 278, 34, 13), ellipse(x, 278, 13, 34))]), (142, 106, 104), 0.7)
    c.put(c.mask(lambda p: p.line(loop(x, 278, 22, 1.1), 5.0)), (198, 158, 112), 0.9)
    c.put(c.mask(lambda p: [p.poly([(u, top + 6), (u + 6, top + 13), (u, top + 20), (u - 6, top + 13)]) for u in range(114, 180, 15)]), (142, 106, 104), 0.7)
    c.tone(cloth * np.sin(c.x / 5.2 + 1.2 * np.sin(c.y / 60.0)), 0.13)
    c.tone(cloth * np.sin(c.x * 3.6) * np.sin(c.y * 3.6), 0.06)
    rod(c, [(84, top - 2), (204, top - 2)], 4.0, (138, 100, 74), ink=INK)
    for u in (84, 204):
        knob = bump(c, u, top - 2, 5, height=4)
        contour(c, np.clip(knob * 2, 0, 1), INK, 0.7)
        relief(c, np.clip(knob * 2, 0, 1), knob, BRASS)
    for u, v in ((x, foot), (94, foot - 26), (194, foot - 26)):
        solid(c, c.mask(lambda p: p.poly([(u - 2.4, v), (u + 2.4, v), (u + 3.6, v + 13), (u - 3.6, v + 13)])), (150, 108, 84), ink=INK, ink_width=0.6)


def wall_torn(c):
    # Paper that came away from the wall, and the plaster behind it.
    torn = [(212, 216), (221, 210), (229, 214), (243, 208), (247, 226), (243, 239), (250, 256), (243, 275), (246, 290), (237, 301), (222, 296), (216, 279), (219, 262), (210, 247), (214, 232)]
    patch = c.mask(lambda p: p.poly(torn))
    c.put(c.mask(lambda p: p.poly([(u + (u - 230) * 0.06, v + (v - 255) * 0.04) for u, v in torn])), (122, 96, 128), 0.8)
    c.paint(patch, c.ramp([(208, (84, 68, 90)), (301, (72, 58, 80))]))
    c.put(c.mask(lambda p: [p.line(q, 0.8) for q in ([(220, 216), (228, 236), (224, 250), (234, 268)], [(228, 236), (242, 244)])]) * patch, (44, 32, 52), 0.9)
    flap = c.mask(lambda p: p.poly([(222, 296), (237, 301), (241, 316), (234, 324), (226, 316), (220, 304)]))
    solid(c, flap, (128, 102, 132), ink=INK, ink_width=0.7, light=0.15, shade=0.35)


def wall_mirror(c):
    # The mirror: an oval, its silver gone at the edge, a crack across it.
    e = (1 - np.hypot((c.x - 118) / 48, (c.y - 366) / 74)) * 56
    m = cover(c, e)
    leaf = np.maximum(np.maximum(bump(c, 118, 290, 17, 9, height=5), bump(c, 100, 297, 13, 5, 3.4, -0.45)), bump(c, 136, 297, 13, 5, 3.4, 0.45))
    whole = np.maximum(m, np.clip(leaf * 2, 0, 1))
    contour(c, whole, INK, 1.0)
    relief(c, whole, np.maximum(np.interp(e, [0, 2, 5, 7, 9], [0, 3.2, 3.2, 1, 1.8]), leaf).astype(np.float32), BRASS)
    c.tint(whole, scale(PAPER, 0.7), 0.35)
    c.put(cover(c, e - 9), INK)
    glass = cover(c, e - 10)
    c.paint(glass, c.ramp([(300, (96, 104, 132)), (430, (56, 54, 84))]))
    c.put(glass * (np.abs((c.x - 118) + (c.y - 366) * 0.6 + 14) < 7), (150, 160, 186), 0.28)
    c.put(glass * (np.abs((c.x - 118) + (c.y - 366) * 0.6 - 4) < 2), (150, 160, 186), 0.28)
    c.put(glass * np.clip(1 - (e - 10) / 9, 0, 1) ** 1.5, (46, 34, 52), 0.75)
    crack = [[(86, 398), (106, 380), (112, 384), (130, 356), (150, 344)], [(112, 384), (116, 404), (126, 416)], [(130, 356), (128, 338)]]
    c.put(c.mask(lambda p: [p.line(q, 0.9) for q in crack]) * glass, (196, 204, 222), 0.7)


def wallpaper_panel(c, _k):
    common = Canvas("wall", BAY, WALL_H, (0.0, 0.0), c.k / 2)
    wall_common(common)
    # Each bay, and where its parts hang. A door can stand at the left of a
    # bay, so only the window comes lower than a door's head there.
    bays = (((wall_pictures, (52, 230, 236, 444), 0, -44),),
            ((wall_torn, (200, 200, 260, 330), -166, -112), (wall_mirror, (60, 276, 176, 446), 56, -46)),
            ((wall_window, (28, 104, 260, 470), 0, 0),),
            ((wall_tapestry, (76, 160, 212, 444), 14, -34),))
    for i, parts in enumerate(bays):
        at = slice(int(i * BAY * c.k), int((i + 1) * BAY * c.k))
        c.rgb[:, at], c.alpha[:, at] = common.rgb, common.alpha
        bay = Canvas("wall", BAY, 2, (0.0, 0.0), c.k / 2)
        bay.H, bay.rgb, bay.alpha = c.H, c.rgb[:, at], c.alpha[:, at]
        for draw, bounds, dx, dy in parts:
            area(bay, *bounds, draw, dx, dy)
    # Damp and age, on a field that meets itself at the ends of the section.
    rng = np.random.default_rng(11)
    age = np.zeros((c.H, c.W), np.float32)
    for rows, cols, weight in ((4, 9, 0.55), (9, 22, 0.30), (20, 46, 0.15)):
        grid = np.tile((rng.random((rows, cols)) * 255).astype(np.uint8), (1, 3))
        age += weight * np.asarray(Image.fromarray(grid).resize((c.W * 3 // 4, c.H // 4), Image.BICUBIC).crop((c.W // 4, 0, c.W // 2, c.H // 4)).resize((c.W, c.H), Image.BILINEAR), np.float32) / 255.0
    down = np.interp(np.arange(c.H) / c.k, [0, 90, 260, 440, WALL_H], [0.52, 0.66, 0.92, 1.0, 0.80]).astype(np.float32)[:, None]
    c.rgb *= ((0.80 + 0.36 * age) * down)[:, :, None]


# --- the door -----------------------------------------------------------------------


def door_glass(c):
    return cover(c, lancet(c, 28, 36, 68, 100))


def door_body(c):
    surround = inside(c, 3, 12, 93, 172)
    moulding(c, surround, ((0, 0), (1.5, 2.6), (4, 2.6), (5.5, 0.8), (8, 0.8), (10, 2.8), (12, 0)), STONE)
    c.put(cover(c, surround - 11.5), INK)
    for x in (9.5, 86.5):  # a block at the foot of each jamb
        moulding(c, inside(c, x - 7.5, 152, x + 7.5, 172), ((0, 0), (2, 2.4), (4, 1.0), (5, 2.2)), STONE)
    lintel = inside(c, 0.8, 9, 95.2, 19)
    moulding(c, lintel, ((0, 0), (2, 2.8), (3.6, 1.6), (4.6, 2.6)), STONE)
    crest = np.maximum(np.maximum(bump(c, 48, 11, 15, 9.5, height=5), bump(c, 31, 14, 8, 4, 2.6, -0.2)), bump(c, 65, 14, 8, 4, 2.6, 0.2))
    m = np.clip(crest * 1.6, 0, 1)
    contour(c, m, INK, 0.8)
    relief(c, m, crest, BRASS)
    c.tint(m, STONE[1], 0.22)
    c.put(c.mask(lambda p: p.line(loop(48, 11, 9.5), 3.0)), INK)
    leaf = inside(c, 16, 23, 80, 172)
    wood = cover(c, leaf)
    c.paint(wood, c.ramp([(23, mix(WINE, (255, 190, 160), 0.16)), (100, WINE), (168, scale(WINE, 0.62))]))
    c.tone(wood * np.sin(c.noise("grain", 26, 3, 3) * 34), 0.10)
    c.put(cover(c, 0.6 - np.abs(leaf - 1.0)), (196, 104, 104), 0.6)
    for x0, x1 in ((22, 46), (50, 74)):
        moulding(c, inside(c, x0, 122, x1, 152), ((0, 0), (1.4, 1.8), (2.6, 0), (4, 0), (7.5, 1.8)),
                 ((44, 14, 30), (78, 24, 42), (112, 40, 60), (156, 70, 82), (226, 146, 132)), ink=0.6)
    kick = inside(c, 19, 157, 77, 172)
    moulding(c, kick, ((0, 0), (1.2, 1.2), (3, 1.2)), BRASS, ink=0.6)
    ring = lancet(c, 23.5, 28.2, 72.5, 104.5)
    moulding(c, ring, ((0, 0), (1.4, 2.0), (3.0, 2.0), (4.4, 0)), BRASS)
    c.put(cover(c, ring - 4.2), INK)
    plate = inside(c, 31, 107, 65, 118)
    moulding(c, plate, ((0, 0), (1.2, 1.4), (2.4, 1.4), (3.0, 0.8)), BRASS, ink=0.7)
    c.put(c.mask(lambda p: p.line(loop(48, 112.5, 9), 1.5)), INK)


def door_leads(c):
    """The leads of the coloured glass, and the lock."""
    glass = door_glass(c)
    bars = [[(48, 64), (48, 102)], [(28, 84), (68, 84)], ellipse(48, 56, 7.5, 7.5), curve([(28, 72), (36, 62), (41, 57)], closed=False), curve([(68, 72), (60, 62), (55, 57)], closed=False)]
    c.put(c.mask(lambda p: [p.line(b, 2.2) for b in bars]) * glass, INK)
    c.put(c.mask(lambda p: [p.line([(x - 0.3, y - 0.3) for x, y in b], 0.8) for b in bars]) * glass, (212, 164, 92))
    lock = inside(c, 69, 104, 77, 121)
    moulding(c, lock, ((0, 0), (1.2, 1.4), (4, 1.4)), BRASS, ink=0.7)
    knob = bump(c, 73, 109, 4.2, height=4.4)
    contour(c, np.clip(knob * 2, 0, 1), INK, 0.7)
    relief(c, np.clip(knob * 2, 0, 1), knob, BRASS)


def room_door(c, _k):
    door_body(c)
    glass = door_glass(c)
    c.paint(glass, c.ramp([(36, (30, 44, 74)), (76, (58, 104, 124)), (100, (112, 152, 150))]))
    c.put(glass * (np.abs((c.x - 48) + (c.y - 70) * 0.7 + 6) < 3.4), (190, 220, 220), 0.22)
    c.put(glass * cover(c, 7.5 - np.hypot(c.x - 48, c.y - 56)), (168, 78, 130), 0.85)
    door_leads(c)
    c.put(np.clip(1 - np.abs(c.y - 167) / 1.4, 0, 1) * cover(c, inside(c, 17, 100, 79, 180)), (150, 206, 196), 0.6)


# --- the lift -----------------------------------------------------------------------

#: Strokes of the few capitals of the lift's card, in a box one unit square.
_O = ellipse(0.5, 0.5, 0.5, 0.5, n=12)
_R = [(0, 1), (0, 0), (0.7, 0), (1, 0.25), (0.7, 0.5), (0, 0.5), (1, 1)]
LETTERS = {"O": [_O], "U": [[(0, 0), (0, 0.8), (0.3, 1), (0.7, 1), (1, 0.8), (1, 0)]], "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
           "F": [[(1, 0), (0, 0), (0, 1)], [(0, 0.5), (0.8, 0.5)]], "R": [_R], "D": [[(0, 0), (0, 1), (0.6, 1), (1, 0.6), (1, 0.4), (0.6, 0), (0, 0)]],
           "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, 0.5), (0.8, 0.5)]]}


def lift_shaft(c):
    c.paint(cover(c, inside(c, 4, 24, 92, 172)), c.ramp([(24, (12, 8, 22)), (90, (18, 14, 36)), (168, (16, 62, 78))]))
    courses = [[(12, y), (84, y)] for y in range(40, 168, 13)] + [[(x + (i % 2) * 12, y), (x + (i % 2) * 12, y + 13)] for i, y in enumerate(range(40, 160, 13)) for x in (14, 38, 62)]
    c.put(c.mask(lambda p: [p.line(s, 1.0) for s in courses]), (44, 36, 66), 0.6)
    for x in (41, 55):
        rod(c, [(x, 24), (x, 170)], 2.0, (92, 90, 112), ink=INK)


def scissors(c):
    """The lattice, as three masks for all of its bars."""
    x0, x1, y0, y1, cols, rows = 13, 83, 41, 161, 4, 5
    dx, dy = (x1 - x0) / cols, (y1 - y0) / rows
    down = [[(x0 + i * dx, y0 + j * dy), (x0 + (i + 1) * dx, y0 + (j + 1) * dy)] for i in range(cols) for j in range(rows)]
    up = [[(x0 + i * dx, y0 + (j + 1) * dy), (x0 + (i + 1) * dx, y0 + j * dy)] for i in range(cols) for j in range(rows)]
    posts = [[(x0 + i * dx, y0 - 3), (x0 + i * dx, y1 + 3)] for i in range(cols + 1)]
    for bars, w, tone in ((down, 2.2, scale(TUBE, 0.72)), (up, 2.2, scale(TUBE, 0.95)), (posts, 3.2, TUBE)):
        c.put(c.mask(lambda p: [p.line(b, w + 1.5) for b in bars]), INK)
        c.put(c.mask(lambda p: [p.line(b, w) for b in bars]), tone)
        c.put(c.mask(lambda p: [p.line([(x - 0.45, y - 0.45) for x, y in b], w * 0.3) for b in bars]), mix(tone, (255, 246, 214), 0.55))
    pins = [(x0 + (i + 0.5) * dx, y0 + (j + 0.5) * dy) for i in range(cols) for j in range(rows)] + [(x0 + i * dx, y0 + j * dy) for i in range(cols + 1) for j in range(rows + 1)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2.5) for x, y in pins]), INK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.8) for x, y in pins]), (222, 178, 100))
    c.put(c.mask(lambda p: [p.ellipse(x - 0.5, y - 0.6, 0.7) for x, y in pins]), (255, 246, 214))


def lift_portal(c):
    for x0, x1 in ((1, 13), (83, 95)):
        d = inside(c, x0, 26, x1, 172)
        flute = 0.9 * np.clip(np.cos((c.x - (x0 + x1) / 2) * math.tau / 3.4), 0, 1) * (c.y > 46) * (c.y < 156)
        m = cover(c, d)
        contour(c, m, INK, 0.8)
        relief(c, m, (np.interp(d, [0, 1.5, 3], [0, 2.2, 2.2]) - flute).astype(np.float32), BRASS)
        for y0, y1 in ((36, 44), (158, 172)):
            moulding(c, inside(c, x0 - 0.6, y0, x1 + 0.6, y1), ((0, 0), (1.6, 2.4), (3, 1.4), (4, 2.4)), BRASS, ink=0.7)
    for y0, y1 in ((29, 38), (162, 172)):
        moulding(c, inside(c, 0.8, y0, 95.2, y1), ((0, 0), (1.6, 2.2), (3.2, 1.2), (4.5, 2.2)), BRASS)
    # The dial: a half round over the gate, its last floor the hotel's mark.
    face = np.minimum(31 - np.hypot(c.x - 48, c.y - 32), 32 - c.y)
    moulding(c, face, ((0, 0), (1.6, 2.6), (3.4, 2.6), (5, 0)), BRASS)
    c.paint(cover(c, face - 4.6), c.ramp([(4, (232, 220, 190)), (32, (176, 158, 140))]))
    ticks = [[(48 + r * math.cos(a), 32 + r * math.sin(a)) for r in (18, 24)] for a in np.linspace(math.pi * 1.1, math.pi * 1.72, 6)]
    c.put(c.mask(lambda p: [p.line(s, 1.4) for s in ticks]), INK)
    c.put(c.mask(lambda p: p.line(loop(67, 21, 5.2), 1.5)), (150, 40, 58))


def lift_chain(c):
    """A crossed chain, link by link, and the lock."""
    face, edge, glint = [], [], []
    for a, b in (((13, 76), (83, 116)), ((83, 76), (13, 116))):
        n = 15
        for k in range(n):
            u = (k + 0.5) / n
            x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + 5 * math.sin(math.pi * u)
            (face if k % 2 else edge).append((x, y, math.atan2(b[1] - a[1], b[0] - a[0])))
    def link(x, y, turn, long, wide):
        return [(x + long * math.cos(q) * math.cos(turn) - wide * math.sin(q) * math.sin(turn), y + long * math.cos(q) * math.sin(turn) + wide * math.sin(q) * math.cos(turn)) for q in np.linspace(0, math.tau, 15)]
    rings = [link(*f, 3.5, 2.2) for f in face]
    sides = [[(x - 3.4 * math.cos(q), y - 3.4 * math.sin(q)), (x + 3.4 * math.cos(q), y + 3.4 * math.sin(q))] for x, y, q in edge]
    for grow, tone in ((1.3, INK), (0.0, (134, 134, 160)), (-1.1, (226, 230, 244))):
        c.put(c.mask(lambda p: [p.line(r, 1.7 + grow) for r in rings] + [p.line(s, 2.3 + grow) for s in sides]), tone)
    rod(c, curve([(41, 101), (41, 92), (48, 86), (55, 92), (55, 101)], closed=False), 3.2, (150, 150, 176), ink=INK)
    lock = inside(c, 36, 98, 60, 119)
    moulding(c, lock, ((0, 0), (1.8, 2.4), (3.6, 2.4), (4.6, 1.4)), BRASS, ink=0.9)


def lift_gate(c, _k):
    lift_shaft(c)
    scissors(c)
    lift_portal(c)
    lift_chain(c)
    a = math.radians(-32)
    c.put(c.mask(lambda p: p.line([(48, 30), (48 + 17 * math.cos(a), 30 + 17 * math.sin(a))], 2.0)), (150, 40, 58))
    c.put(c.mask(lambda p: p.ellipse(48, 30, 3.0)), INK)
    c.put(c.mask(lambda p: (p.ellipse(48, 106.4, 2.6), p.poly([(47, 107), (49, 107), (50.2, 113.6), (45.8, 113.6)]))), INK)
    # The card hangs a little crooked.
    swing = -0.05
    ca, sa = math.cos(swing), math.sin(swing)
    def hang(pts):
        return [(48 + u * ca - v * sa, 119 + u * sa + v * ca) for u, v in pts]
    c.put(c.mask(lambda p: [p.line(hang([(0, -2), (s * 15, 7)]), 0.9) for s in (-1, 1)]), WEB)
    card = c.mask(lambda p: p.poly(hang([(-20, 6), (20, 6), (20, 27), (13, 28.4), (6, 27), (-20, 28)])))
    solid(c, card, CARD, ink=INK, ink_width=0.8, light=0.3, shade=0.25, lip=0)
    strokes = []
    for word, y, x0 in (("OUT", 9, -14.6), ("OF", 9, 5.0), ("ORDER", 18, -14.6)):
        for i, letter in enumerate(word):
            strokes += [hang([(x0 + i * 6.2 + u * 4.2, y + v * 6.4) for u, v in s]) for s in LETTERS[letter]]
    c.put(c.mask(lambda p: [p.line(s, 1.25) for s in strokes]), (158, 36, 52))


# --- the treasury -------------------------------------------------------------------


def vault_dark(c):
    """The dark behind the bars. It does not show what the vault holds."""
    c.paint(cover(c, inside(c, -4, -4, 100, 172)), c.ramp([(0, (18, 11, 30)), (84, (26, 18, 44)), (168, (12, 8, 22))]))


def bars(c):
    """Iron, wrought: posts with a twist in them, and three straps."""
    for x in range(8, 96, 16):
        d = inside(c, x - 3.2, -6, x + 3.2, 176)
        m = cover(c, d)
        twist = 0.5 * np.sin((c.y + (c.x - x) * 1.6) * 1.1) * (((c.y > 26) & (c.y < 50)) | ((c.y > 118) & (c.y < 142)))
        contour(c, m, INK, 0.9)
        relief(c, m, (np.interp(d, [0, 1.6, 3.2], [0, 2.4, 3.0]) + twist).astype(np.float32), IRON)
    for y in (12, 84, 156):
        d = inside(c, -6, y - 5.5, 102, y + 5.5)
        moulding(c, d, ((0, 0), (1.6, 2.2), (3, 1.4), (5.5, 1.4)), IRON, ink=0.9)
        for x in range(8, 96, 16):
            boss = bump(c, x, y, 3.4, height=3.2)
            contour(c, np.clip(boss * 2, 0, 1), INK, 0.6)
            relief(c, np.clip(boss * 2, 0, 1), boss, BRASS)
    # The light of the seal on the iron.
    c.light(np.clip(1 - np.abs(np.hypot(c.x - 48, c.y - 84) - 33) / 22, 0, 1) * c.alpha, GHOST[1], 0.32)


def treasury_seal(c, _k, t):
    x, y, turn = 48, 84, math.tau * t
    pulse = 0.85 + 0.15 * math.sin(turn)
    c.still("dark", vault_dark)
    c.still("bars", bars)
    # Bolts of light from the corners hold the lock.
    bolts = []
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        a, b = (x + sx * 24, y + sy * 25), (x + sx * 46, y + sy * 80)
        jag = [(a[0] + (b[0] - a[0]) * u + 2.6 * math.sin(u * 11 + turn + sx + 2 * sy) * math.sin(math.pi * u), a[1] + (b[1] - a[1]) * u) for u in np.linspace(0, 1, 9)]
        bolts.append(jag)
    neon(c, bolts, 1.1, 0.8 * pulse)
    c.put(c.mask(lambda p: p.ellipse(x, y, 35)), (10, 30, 48), 0.72)
    neon(c, [ellipse(x, y, 35, 35, n=60), ellipse(x, y, 26, 26, n=50)], 1.5, pulse)
    # Marks run round between the rings; an eighth of a turn is one loop.
    marks, dots = [], []
    for k in range(8):
        a = math.tau * (k + t * 2) / 8
        def out(r, da=0.0, a=a):
            return (x + r * math.cos(a + da), y + r * math.sin(a + da))
        if k % 2:
            marks += [[out(28.4), out(32.8)], [out(30.6, -0.09), out(30.6, 0.09)]]
        else:
            marks.append([out(28.2), out(30.6, 0.10), out(33), out(30.6, -0.10), out(28.2)])
    for k in range(3):  # a slow triangle inside, a third of a turn in one loop
        a, b = (math.tau * (k + j - t) / 3 - math.pi / 2 for j in (0, 1))
        dots.append([(x + 25 * math.cos(a), y + 25 * math.sin(a)), (x + 25 * math.cos(b), y + 25 * math.sin(b))])
    neon(c, marks, 0.9, 0.9)
    neon(c, dots, 0.6, 0.55, (150, 90, 230), (222, 190, 255))
    neon(c, [loop(x, y, 17, 1.15)], 2.6, pulse)
    motes(c, t, "seal", 8, 14, 82, 130, 60)


# --- the lens of the crystals ---------------------------------------------------------


def cut(x, y, w, h):
    """The six sides of the wing's crystals (`_basis_crystal.py`)."""
    return [(x + w * u, y + h * v) for u, v in ((0, -1), (.83, -.42), (1, .2), (0, 1), (-1, .2), (-.83, -.42))]


def lens_socket(c):
    """An iron ring with four claws round a dark glass. A crystal's shape is
    cut in the glass, so a player knows what it waits for."""
    x = y = 32
    r = np.hypot(c.x - x, c.y - y)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        claw = [(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in ((30.5, 0), (24, 5.4), (15, 0), (24, -5.4))]
        m = c.mask(lambda p, claw=claw: p.poly(claw))
        contour(c, m, INK, 1.1)
        solid(c, m, IRON[3], light=0.4, shade=0.3, lip=0.8, foot=0.8)
    glass = c.mask(lambda p: p.ellipse(x, y, 20))
    c.paint(glass, c.ramp([(10, (44, 34, 68)), (34, (22, 15, 38)), (54, (34, 26, 56))]))
    ring = np.minimum(r - 18.5, 26 - r)
    moulding(c, ring, ((0, 0), (1.4, 2.4), (2.6, 1.6), (3.8, 3.0)), IRON, ink=1.0)
    c.put(c.mask(lambda p: p.poly(cut(x, y, 9.4, 14.6))), (12, 7, 24))
    c.put(c.mask(lambda p: p.line(cut(x, y, 9.4, 14.6) + cut(x, y, 9.4, 14.6)[:1], 0.9)), (112, 100, 158))
    c.put(c.mask(lambda p: p.line(ellipse(x, y, 16, 16, math.pi * 1.08, math.pi * 1.42, n=14), 1.3)), (150, 140, 196), 0.7)


def basis_lens(c, _k):
    lens_socket(c)


def basis_lens_lit(c, _k, t):
    x = y = 32
    pulse = 0.85 + 0.15 * math.sin(math.tau * t)
    c.still("socket", lens_socket)
    c.put(c.mask(lambda p: p.ellipse(x, y, 18), blur=2.5), GHOST[1], 0.55 * pulse)
    stone = cut(x, y, 9.4, 14.6)
    core = [(x + (px - x) * .46, y + (py - y) * .46) for px, py in stone]
    for i, tone in enumerate(((150, 214, 250), (96, 158, 224), (62, 104, 178), (96, 158, 224), (150, 214, 250), (214, 242, 255))):
        j = (i + 1) % 6
        c.put(c.mask(lambda p, i=i, j=j: p.poly([stone[i], stone[j], core[j], core[i]])), tone)
    c.put(c.mask(lambda p: p.poly(core)), (244, 252, 255))
    neon(c, [stone + stone[:1], ellipse(x, y, 18, 18, n=40)], 0.9, pulse)
    # One glint goes round the ring in a loop.
    a = math.tau * t
    stars(c, [(x + 22 * math.cos(a), y + 22 * math.sin(a), 6, 0.25 - t)], t)


_HOTEL = ("scenery", "hylberts_hotel", "math")
PIECES: Dict[str, Piece] = {
    "hylbert_spectral_gap": Piece((0, 0, GAP_W, GAP_H), spectral_gap, px=2.5, traits=_HOTEL, frames=8, frame_ms=120),
    "hylbert_wallpaper_panel": Piece((0, 0, BAY * 4, WALL_H), wallpaper_panel, px=2, traits=_HOTEL),
    "hylbert_room_door": Piece((0, 0, 96, 168), room_door, px=2.5, traits=_HOTEL, leaves=(DoorLeaf((17, 23, 79.5, 157), hinge="left", dark=(40, 26, 52), glow=(150, 206, 196)),)),
    "hylbert_lift_gate": Piece((0, 0, 96, 168), lift_gate, px=2.5, traits=_HOTEL),
    "hylbert_treasury_seal": Piece((0, 0, 96, 168), treasury_seal, px=2.5, traits=_HOTEL, frames=8, frame_ms=120),
    "hylbert_basis_lens": Piece((0, 0, 64, 64), basis_lens, px=2.5, traits=_HOTEL),
    "hylbert_basis_lens_lit": Piece((0, 0, 64, 64), basis_lens_lit, px=2.5, traits=_HOTEL, frames=8, frame_ms=120),
}
PAL: dict = {}
TARGETS = targets(PIECES, PAL)
