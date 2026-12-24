"""The large props of the haunted floors of Hylbert's Hotel.

Each prop is its own target, with its feet on the lower edge of its frame:

- ``hylbert_spectral_gap``: a hole in the floor that keeps the space from
  turning. Two strings of light cross it, the eigenvalues at the edges of the
  gap, each in its own standing wave. Over the hole an armillary turns round a
  level ring that does not tilt. ``idle`` 8 frames.
- ``hylbert_wallpaper_panel``: the wall of the wing: damask of the hotel's
  mark, lancet windows, carved panels below. Each quarter of it repeats, and
  the openings of its windows are almost clear.
- ``hylbert_room_door``: a guest room. The guest looks out through the
  coloured glass. ``idle`` 8.
- ``hylbert_lift_gate``: the service lift's scissor gate, shut and chained,
  with its floor dial and an OUT OF ORDER card. ``idle`` 8.
- ``hylbert_treasury_seal``: the bars of the vault, the hoard behind them, and
  a lock of light. The barrier that the Gram Reaper's fall takes away.
  ``idle`` 8.

What does not move is a ``still`` layer, painted one time for all frames. No
drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._finish import bump, contour, curve, relief, rod, smooth, solid
from ._flame import GHOST, glow
from ._town_kit import Canvas, box, mix, scale

INK = (24, 14, 34)
WINE = (104, 36, 56)
TUBE = (184, 136, 72)
WEB = (206, 214, 222)
CARD = (226, 212, 176)
ROSE = (226, 92, 206)
#: Five tones each, from the hollow to the glint (`_finish.relief`).
BRASS = ((44, 26, 32), (104, 68, 44), (178, 128, 66), (228, 186, 106), (255, 240, 190))
STONE = ((26, 16, 38), (58, 40, 76), (98, 74, 120), (150, 122, 170), (222, 200, 226))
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


def ghost_hand(c, x, foot, h, lean, amount, side=1):
    """A long thin hand that reaches up, its fingers hooked. `side` puts the
    thumb right (1) or left (-1)."""
    up = math.radians(lean * 1.6)
    wrist = (x + lean * 0.6, foot - h * 0.50)
    def at(u, v):
        """A point of the hand: `u` across the palm, `v` up from the wrist."""
        u *= side
        return (wrist[0] + h * (u * math.cos(up) + v * math.sin(up)), wrist[1] + h * (u * math.sin(up) - v * math.cos(up)))
    fingers = [curve([at(*p) for p in pts], closed=False, n=5) for pts in (
        ((-0.055, 0.13), (-0.105, 0.24), (-0.125, 0.33), (-0.095, 0.38)), ((-0.02, 0.15), (-0.045, 0.30), (-0.050, 0.42), (-0.015, 0.47)),
        ((0.02, 0.15), (0.025, 0.31), (0.035, 0.43), (0.070, 0.47)), ((0.055, 0.12), (0.085, 0.25), (0.110, 0.34), (0.145, 0.36)),
        ((0.05, 0.03), (0.120, 0.09), (0.165, 0.16), (0.170, 0.22)))]
    palm = curve([(x - side * h * 0.10, foot), (x + lean * 0.3 - side * h * 0.05, foot - h * 0.3), at(-0.04, 0.0), at(-0.08, 0.09), at(-0.07, 0.17), at(0.0, 0.185),
                  at(0.07, 0.155), at(0.08, 0.07), at(0.04, 0.0), (x + lean * 0.3 + side * h * 0.05, foot - h * 0.3), (x + side * h * 0.10, foot)], n=4)

    def pen(grow):
        def go(p):
            p.poly(palm)
            if grow:
                p.line([*palm, palm[0]], grow * 2)
            for f in fingers:  # thin toward the tip, with a knuckle
                for i, q in enumerate(f):
                    p.ellipse(*q, h * (0.031 - 0.017 * i / len(f)) + grow)
        return go
    fade = np.clip((foot - c.y) / (h * 0.6), 0.0, 1.0)
    c.put(c.mask(pen(1.2), blur=2.0), GHOST[1], 0.55 * amount)
    c.put(c.mask(pen(0.7)) * fade, (10, 50, 74), 0.8 * amount)
    body = c.mask(pen(0.0))
    c.put(body * fade, (60, 186, 184), 0.9 * amount)
    c.put(body * np.clip((wrist[1] - c.y) / (h * 0.40), 0.0, 1.0), GHOST[2], amount)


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
    # A room key, with its fob.
    ring = np.clip(c.mask(lambda p: p.ellipse(152, 122, 5)) - c.mask(lambda p: p.ellipse(152, 122, 2.6)), 0, 1)
    key = np.maximum(ring, c.mask(lambda p: (p.rect(145, 121, 131, 123.2), p.rect(131, 122, 133, 127), p.rect(135, 122, 137, 126))))
    contour(c, key, INK, 0.8)
    relief(c, key, np.clip(c.soften(key, 0.6) * 2.2, 0, 2), BRASS)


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
    for i, (hx, h) in enumerate(((60, 62), (124, 50), (198, 72))):
        ghost_hand(c, hx, GAP_H, h + 4 * math.sin(math.tau * t + i * 2), 5 * math.sin(math.tau * t + i * 2.4), 0.75 + 0.2 * math.sin(math.tau * t + i), 1 if i % 2 else -1)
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
    glow(c, x, y, r * 1.9, GHOST[1], 0.42, t)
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

BAY = 96


def wall_bay(c):
    """One quarter of the wall. Its left and right edges are the middle of one
    pilaster, and each field here is the same at both."""
    c.paint(np.ones_like(c.x), c.ramp([(0, (36, 24, 50)), (210, (58, 40, 74)), (380, (44, 30, 56))]))
    grime = c.noise("grime", 5, 16, 4)
    grime = (grime + grime[:, ::-1]) / 2
    # The damask: an ogee net, and the hotel's mark in each of its cells.
    net = []
    for row in range(8):
        for col in (0, 1, 2):
            x, y = 24 + col * 24, 22 + row * 44 + (col % 2) * 22
            net += [curve([(x, y), (x + s * 11, y + 12), (x + s * 12, y + 22), (x + s * 11, y + 32), (x, y + 44)], closed=False) for s in (-1, 1)]
            net.append(loop(x, y + 22, 7))
            net.append(ellipse(x, y + 22, 1.2, 9))
    c.put(c.mask(lambda p: [p.line(path, 1.0) for path in net]) * (c.y < 372) * (0.42 + 0.2 * grime), (104, 74, 116))
    c.tone(grime - 0.5, 0.30)
    # The window. The night outside is another layer of the room.
    d = lancet(c, 18, 92, 78, 336)
    moulding(c, d, ((0, 0), (1.5, 2.4), (3.5, 2.4), (4.5, 0.9), (6.5, 0.9), (8.5, 3.0), (10, 0)), WALL, ink=1.0)
    glass = cover(c, d - 9.5)
    bars = [[(48, 144), (48, 340)], [(20, 226), (76, 226)], [(20, 290), (76, 290)], ellipse(48, 134, 9.5, 9.5)]
    bars += [curve([(27, 190), (29, 172), (37.5, 154), (37.5, 154), (46, 172), (48, 190)], closed=False), curve([(48, 190), (50, 172), (58.5, 154), (58.5, 154), (67, 172), (69, 190)], closed=False)]
    frame = c.mask(lambda p: [p.line(b, 3.0) for b in bars])
    clear = glass * (1.0 - frame)
    relief(c, glass * frame, np.clip(c.soften(frame, 0.7) * 2.2, 0, 2), WALL)
    c.alpha *= 1.0 - 0.9 * clear
    c.put(clear, GHOST[1], 0.045)
    c.put(c.mask(lambda p: p.line(loop(48, 134, 7), 1.3)) * glass, (150, 214, 220), 0.55)
    # The night's light on the reveal of the stone.
    c.light(np.clip(1 - np.abs(d - 9) / 3, 0, 1) * (c.x > 48) * (1 - clear), (90, 190, 210), 0.24)
    sill = inside(c, 11, 334, 85, 345)
    moulding(c, sill, ((0, 0), (2, 2.6), (4, 2.6), (5.5, 3.2)), WALL)
    for x in (24, 72):
        scroll = bump(c, x, 349, 4.4, 6.0, height=3.4)
        relief(c, np.clip(scroll * 2, 0, 1), scroll, WALL)
    # A torn curtain, pushed to one side.
    cloth = c.mask(lambda p: p.poly([(20, 112), (40, 104), (38, 140), (33, 176), (35, 206), (30, 232), (29, 268), (25, 250), (22, 296), (18, 262), (17, 200)]))
    c.paint(cloth, c.ramp([(104, (88, 40, 74)), (290, (50, 26, 60))]))
    c.tone(cloth * np.sin((c.x + 4 * np.sin(c.y / 34.0)) * 1.25), 0.24)
    rod(c, [(12, 108), (84, 108)], 2.4, (112, 80, 74), ink=INK)
    for x in (12, 84):
        knob = bump(c, x, 108, 3.6, height=3)
        relief(c, np.clip(knob * 2, 0, 1), knob, BRASS)
        c.tint(np.clip(knob * 2, 0, 1), (60, 42, 74), 0.35)
    # The panels below.
    c.paint(cover(c, c.y - 372), c.ramp([(372, (54, 34, 56)), (GAP_H * 2 + 64, (30, 19, 38))]))
    panel = inside(c, 17, 394, 79, 484)
    moulding(c, panel, ((0, 0), (1.5, 2.2), (3.5, 2.2), (5, 0), (8, 0), (12, 2.4)), WALL)
    medal = 1 - np.hypot((c.x - 48) / 18, (c.y - 439) / 27)
    relief(c, cover(c, medal * 18), np.interp(medal, [0, 0.10, 0.2, 0.26], [0, 2.2, 0.4, 1.4]).astype(np.float32), WALL)
    c.put(c.mask(lambda p: p.line(loop(48, 439, 11), 1.8)), (142, 106, 104), 0.8)
    c.tone(cover(c, c.y - 384) * np.sin(c.noise("grain", 3, 40, 3) * 26) * (cover(c, panel - 4)), 0.10)
    # The pilasters, the cornice, the rail and the skirting.
    side = np.minimum(c.x, BAY - c.x)
    post = cover(c, 9.0 - side)
    contour(c, post, INK, 0.9)
    flutes = np.interp(9.0 - side, [0, 1.2, 2.4], [0, 1.8, 1.8]) - 1.1 * np.clip(np.cos(side * math.tau / 4.4), 0, 1) * (side < 7) * (c.y > 58) * (c.y < 358)
    relief(c, post, flutes.astype(np.float32), WALL)
    for y0, y1, wide in ((28, 54, 13), (354, 368, 12)):
        cap = np.minimum(wide - side, np.minimum(c.y - y0, y1 - c.y))
        moulding(c, cap, ((0, 0), (2, 2.4), (4, 2.4), (5, 1.2)), WALL)
    for y0, y1, profile in ((-4, 28, ((-4, 3), (6, 3), (8, 0.6), (14, 0.6), (18, 3.6), (24, 3.6), (28, 0))),
                            (366, 384, ((366, 0), (368, 2.6), (373, 2.6), (375, 1.0), (380, 1.6), (384, 0))),
                            (492, 516, ((492, 0), (495, 2.4), (499, 1.0), (516, 1.0)))):
        m = cover(c, np.minimum(c.y - y0, y1 - c.y))
        contour(c, m, INK, 0.9)
        relief(c, m, np.interp(c.y, *zip(*profile)).astype(np.float32), WALL)
    teeth = c.mask(lambda p: [p.rect(x + 1.5, 9, x + 6.5, 15) for x in range(0, BAY, 8)])
    relief(c, teeth, np.clip(c.soften(teeth, 0.8) * 2.4, 0, 2), WALL)
    # The rail's edge is the one bright line of the wall.
    c.put(cover(c, 0.7 - np.abs(c.y - 368.4)), (190, 146, 118), 0.55)
    c.tone(np.clip(1 - c.y / 120, 0, 1), -0.38)
    c.tone(np.clip((c.y - 430) / 82, 0, 1), -0.30)


def wallpaper_panel(c, _k):
    bay = Canvas(c.tag, BAY, 512, (0.0, 0.0), c.k / 2)
    wall_bay(bay)
    c.rgb[:] = np.tile(bay.rgb, (1, 4, 1))
    c.alpha[:] = np.tile(bay.alpha, (1, 4))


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


def room_door(c, _k, t):
    turn = math.tau * t
    flicker = 0.82 + 0.12 * math.sin(turn) + 0.06 * math.sin(3 * turn)
    c.still("body", door_body)
    glass = door_glass(c)
    c.paint(glass, c.ramp([(36, (18, 96, 116)), (72, (66, 206, 196)), (100, (196, 255, 240))]), flicker)
    c.put(glass * np.clip(1 - np.hypot(c.x - 48, c.y - 56) / 8, 0, 1) ** 0.4, (255, 120, 220), 0.9)
    # The guest: a dark shape with bright eyes, and a hand on the glass.
    gx, gy = 47 + 4.5 * math.sin(turn), 71 + 1.2 * math.sin(2 * turn)
    shape = smooth(c, [(gx - 15, 104), (gx - 13, gy + 14), (gx - 9, gy + 7), (gx - 9, gy - 4), (gx, gy - 11), (gx + 9, gy - 4), (gx + 9, gy + 7), (gx + 13, gy + 14), (gx + 15, 104)])
    c.put(shape * glass, (12, 40, 62), 0.86)
    shut = 0.7 < t < 0.8
    c.put(c.mask(lambda p: [p.ellipse(gx + s * 3.7, gy - 1, 1.9, 0.4 if shut else 2.5) for s in (-1, 1)]) * glass, (240, 255, 250))
    if not shut:
        c.put(c.mask(lambda p: p.ellipse(gx, gy + 5.5, 1.5, 2.2)) * glass, (96, 216, 206), 0.8)
    hand = [(61, 90), (57.6, 86.5), (59.2, 83.2), (61.6, 82.6), (64, 84.4)]
    c.put(c.mask(lambda p: [p.ellipse(61, 91, 2.8, 3.0)] + [p.line([(61, 91), f], 1.5) for f in hand[1:]]) * glass, (12, 40, 62), 0.92)
    c.still("leads", door_leads)
    c.light(np.clip(1 - np.abs(lancet(c, 28, 36, 68, 100) + 2) / 8, 0, 1) * (1 - glass) * c.alpha, GHOST[1], 0.20 * flicker)
    # Its light comes under the door and through the keyhole.
    neon(c, [[(17, 167.4), (79, 167.4)]], 1.7, flicker)
    c.put(np.clip(1 - (168 - c.y) / 26, 0, 1) ** 2 * cover(c, inside(c, 16, 100, 80, 180)), GHOST[1], 0.42 * flicker)
    neon(c, [[(73, 115.6), (73, 117.6)]], 1.0, flicker)
    # DO NOT DISTURB, on the knob.
    swing = 0.16 * math.sin(turn)
    ca, sa = math.cos(swing), math.sin(swing)
    def hang(pts):
        return [(73 + u * ca - v * sa, 109 + u * sa + v * ca) for u, v in pts]
    tag = np.clip(c.mask(lambda p: p.poly(hang([(-4.6, -1), (-3, -5.4), (3, -5.4), (4.6, -1), (4.6, 23), (-4.6, 23)]))) - c.mask(lambda p: p.ellipse(*hang([(0, -0.4)])[0], 3.0)), 0, 1)
    solid(c, tag, CARD, ink=INK, ink_width=0.6, light=0.25, shade=0.2, lip=0)
    c.put(c.mask(lambda p: p.poly(hang([(-2.8, 14), (-2.8, 8.4), (-1.6, 6.2), (0, 5.4), (1.6, 6.2), (2.8, 8.4), (2.8, 14), (1.4, 12.6), (0, 14), (-1.4, 12.6)]))), (150, 44, 62))
    c.put(c.mask(lambda p: [p.ellipse(*q, 0.55) for q in hang([(-1.1, 9), (1.1, 9)])]), CARD)
    c.put(c.mask(lambda p: [p.line(hang([(-2.8, v), (2.8, v)]), 0.7) for v in (17, 19.4)]), (150, 44, 62), 0.8)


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


def lift_gate(c, _k, t):
    turn = math.tau * t
    c.still("shaft", lift_shaft)
    # Something rides the dead lift: its eyes, and the light that comes up.
    motes(c, t, "shaft", 9, 16, 80, 160, 70)
    ey, shut = 62 + 2.0 * math.sin(turn), 0.5 < t < 0.6
    c.put(c.mask(lambda p: [p.ellipse(48 + s * 9, ey, 3.4, 0.6 if shut else 4.2) for s in (-1, 1)], blur=1.5), GHOST[1], 0.8)
    c.put(c.mask(lambda p: [p.ellipse(48 + s * 9, ey, 2.4, 0.4 if shut else 3.2) for s in (-1, 1)]), GHOST[2])
    c.still("gate", lambda s: (scissors(s), lift_portal(s), lift_chain(s)))
    # The hand of the dial shakes at the last floor.
    a = math.radians(-30 + 5 * math.sin(2 * turn) + 3 * math.sin(3 * turn))
    c.put(c.mask(lambda p: p.line([(48, 30), (48 + 17 * math.cos(a), 30 + 17 * math.sin(a))], 2.0)), (150, 40, 58))
    c.put(c.mask(lambda p: p.ellipse(48, 30, 3.0)), INK)
    pulse = 0.75 + 0.25 * math.sin(turn)
    c.put(c.mask(lambda p: p.ellipse(48, 108, 6), blur=2.5), GHOST[1], 0.6 * pulse)
    c.put(c.mask(lambda p: (p.ellipse(48, 106.4, 2.6), p.poly([(47, 107), (49, 107), (50.2, 113.6), (45.8, 113.6)]))), INK)
    c.put(c.mask(lambda p: (p.ellipse(48, 106.4, 1.6), p.poly([(47.4, 107), (48.6, 107), (49.3, 112.8), (46.7, 112.8)]))), GHOST[2], pulse)
    # The card swings from one corner of the lock.
    swing = 0.07 * math.sin(turn) - 0.05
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


def hoard(c):
    """The gold in the dark behind the bars."""
    c.paint(cover(c, inside(c, -4, -4, 100, 172)), c.ramp([(0, (18, 11, 30)), (92, (34, 20, 44)), (168, (92, 50, 44))]))
    glow(c, 48, 150, 62, (255, 176, 72), 0.36)
    rng = c.rand("coins")
    coins = []
    for row in range(9):
        y = 133 + row * 5
        half = 8 + row * 7.5
        coins += [(48 + u + rng.uniform(-2, 2), y + rng.uniform(-1.5, 1.5)) for u in np.arange(-half, half + 1, 7.0)]
    for x, y in coins:
        c.put(c.mask(lambda p: p.ellipse(x, y, 5.0, 3.4)), INK)
        c.put(c.mask(lambda p: p.ellipse(x, y, 4.3, 2.7)), (150, 92, 44))
        c.put(c.mask(lambda p: p.ellipse(x, y - 0.7, 4.0, 2.1)), scale((232, 178, 84), rng.uniform(0.82, 1.08)))
        c.put(c.mask(lambda p: p.ellipse(x - 1, y - 1.2, 1.9, 0.8)), (255, 238, 178), 0.8)
    # A crown on the top of it, and gems in it.
    crown = c.mask(lambda p: p.poly([(36, 144), (33.5, 128), (41, 135), (48, 124), (55, 135), (62.5, 128), (60, 144)]))
    contour(c, crown, INK, 0.9)
    relief(c, crown, np.clip(c.soften(crown, 1.0) * 2.6, 0, 2.4), BRASS)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2.4) for x, y in ((33.5, 127), (48, 123), (62.5, 127))]), INK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.7) for x, y in ((33.5, 127), (48, 123), (62.5, 127))]), (255, 226, 150))
    for x, y, tone in ((48, 138.5, ROSE), (40.5, 139.5, GHOST[1]), (55.5, 139.5, GHOST[1]), (20, 153, ROSE), (74, 147, GHOST[1]), (70, 163, (150, 90, 230))):
        gem = [(x, y - 3.2), (x + 2.9, y), (x, y + 3.2), (x - 2.9, y)]
        c.put(c.mask(lambda p: p.poly([(x + (u - x) * 1.35, y + (v - y) * 1.35) for u, v in gem])), INK)
        c.put(c.mask(lambda p: p.poly(gem)), tone)
        c.put(c.mask(lambda p: p.poly([gem[0], gem[3], (x, y)])), (255, 250, 255), 0.6)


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
    c.still("hoard", hoard)
    stars(c, [(30, 146, 7, 0.1), (62, 127, 8, 0.45), (58, 150, 6, 0.75), (78, 156, 7, 0.3), (18, 160, 6, 0.6)], t, (255, 246, 206))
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


_HOTEL = ("scenery", "hylberts_hotel", "math")
PIECES: Dict[str, Piece] = {
    "hylbert_spectral_gap": Piece((0, 0, GAP_W, GAP_H), spectral_gap, px=2.5, traits=_HOTEL, frames=8, frame_ms=120),
    "hylbert_wallpaper_panel": Piece((0, 0, BAY * 4, 512), wallpaper_panel, px=2, traits=_HOTEL),
    "hylbert_room_door": Piece((0, 0, 96, 168), room_door, px=2.5, traits=_HOTEL, frames=8, frame_ms=150),
    "hylbert_lift_gate": Piece((0, 0, 96, 168), lift_gate, px=2.5, traits=_HOTEL, frames=8, frame_ms=140),
    "hylbert_treasury_seal": Piece((0, 0, 96, 168), treasury_seal, px=2.5, traits=_HOTEL, frames=8, frame_ms=120),
}
PAL: dict = {}
TARGETS = targets(PIECES, PAL)
