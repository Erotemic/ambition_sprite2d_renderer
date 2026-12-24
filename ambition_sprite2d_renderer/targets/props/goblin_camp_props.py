"""The goblin raiders' camp: hide tents, a war banner and sharpened stakes.

The goblins make their things of what they take: patched hides, stolen rope,
fence posts. Each big piece has their grin in red daub, as the freight crate
that they stole has (`hill_goblins_crate`).

Each piece is drawn about its own origin with its ground at the bottom of its
frame. The ridge of a tent is level, so a room can put a ledge on it:

- `goblin_war_tent`: 224 by 144, its ridge x 72..152 at y 16.
- `goblin_tent`: 128 by 80, its ridge x 40..88 at y 16.
- `goblin_war_banner`: 56 by 152, 12 frames. The cloth moves in the wind.
- `goblin_stakes`: 96 by 44.
"""
from __future__ import annotations

import math

import numpy as np

from ._district_props import INK, Piece, targets
from ._finish import curve
from ._town_kit import box, mix, scale

PAL = {
    "stone": (140, 134, 122), "stone_light": (196, 188, 170), "trim": (170, 150, 116), "dark": (28, 24, 24),
    "glass_top": (120, 140, 150), "glass_low": (80, 96, 104), "lamp": (255, 190, 110), "wood": (104, 74, 48),
    "leaf": (84, 112, 60), "iron": (50, 48, 48), "brass": (170, 132, 70), "glaze": (150, 120, 70),
}
HIDE = (158, 122, 82)
HIDE_PALE = (190, 158, 112)
HIDE_DARK = (112, 80, 54)
HIDE_GREY = (128, 118, 100)
POLE = (104, 74, 48)
ROPE = (188, 160, 106)
DAUB = (164, 44, 36)
BONE = (222, 210, 180)
INSIDE = (34, 25, 26)


def _pole(c, a, b, w=4.0, colour=POLE):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    c.put(c.mask(lambda p: p.line([a, b], w)), scale(colour, 0.68))
    c.put(c.mask(lambda p: p.line([a, b], w * 0.62)), colour)
    side = -1 if nx + ny > 0 else 1
    lit = [(x + nx * side * w * 0.26, y + ny * side * w * 0.26) for x, y in (a, b)]
    c.put(c.mask(lambda p: p.line(lit, w * 0.18)), scale(colour, 1.5))


def _lash(c, x, y, w=8.0):
    """Turns of rope round a joint."""
    c.put(c.mask(box(x - w / 2, y - 3.4, x + w / 2, y + 3.4)), scale(ROPE, 0.55))
    c.put(c.mask(lambda p: [p.line([(x - w / 2, y + d + 0.8), (x + w / 2, y + d - 0.8)], 1.3) for d in (-2.2, 0.0, 2.2)]), ROPE)


def _grin(c, cx, cy, s, inside):
    """The mark of the raiders: two slanted eyes and a mouth full of teeth."""
    mouth = [(cx - 14 * s, cy - 1 * s), (cx - 8 * s, cy + 8 * s), (cx, cy + 10 * s), (cx + 8 * s, cy + 8 * s), (cx + 14 * s, cy - 1 * s),
             (cx + 7 * s, cy + 2 * s), (cx - 7 * s, cy + 2 * s)]
    c.put(c.mask(lambda p: p.poly(mouth)) * inside, DAUB)
    teeth = lambda p: [p.poly([(x - 1.5 * s, cy + 1.8 * s), (x + 1.5 * s, cy + 1.8 * s), (x, cy + 6.4 * s)]) for x in (cx + d * s for d in (-6, -2, 2, 6))]
    c.put(c.mask(teeth) * inside, HIDE_PALE)
    c.put(c.mask(lambda p: [p.poly([(cx + d * 3 * s, cy - 4 * s), (cx + d * 12 * s, cy - 11 * s), (cx + d * 10 * s, cy - 3.4 * s)]) for d in (-1, 1)]) * inside, DAUB)
    # Daub that ran before it was dry.
    c.put(c.mask(lambda p: [p.line([(cx + x * s, cy + 7 * s), (cx + x * s, cy + (7 + d) * s)], 1.1 * s) for x, d in ((-7, 6), (1, 9), (6, 4))]) * inside, DAUB, 0.85)


def _seam(c, points, inside):
    """A sewn join: a dark line with cross stitches."""
    c.put(c.mask(lambda p: p.line(points, 1.0)) * inside, scale(HIDE_DARK, 0.6), 0.8)
    (x0, y0), (x1, y1) = points[0], points[-1]
    length = math.hypot(x1 - x0, y1 - y0)
    count = max(2, int(length / 7))
    nx, ny = -(y1 - y0) / length, (x1 - x0) / length

    def stitches(p):
        for i in range(1, count):
            x, y = x0 + (x1 - x0) * i / count, y0 + (y1 - y0) * i / count
            p.line([(x - nx * 2.4, y - ny * 2.4), (x + nx * 2.4, y + ny * 2.4)], 0.9)

    c.put(c.mask(stitches) * inside, ROPE)


def _hide_wall(c, outline, folds, tag, x0, x1):
    """The stretched hide in `outline`: sag folds from the ridge to the pegs,
    stains, and the light from the left."""
    skin = c.mask(lambda p: p.poly(outline))
    c.put(skin, HIDE)
    c.tone(skin * (c.noise((tag, "stain"), 6, 5, 3) - 0.5), 0.42)
    c.tone(skin * (c.noise((tag, "grain"), 46, 22, 2) - 0.5), 0.14)
    for (ax, ay), (bx, by) in folds:
        mid = ((ax + bx) / 2 + (3 if bx > ax else -3), (ay + by) / 2)
        line = curve([(ax, ay), mid, (bx, by)], closed=False)
        c.put(c.mask(lambda p: p.line(line, 5.0), blur=1.6) * skin, HIDE_DARK, 0.5)
        c.put(c.mask(lambda p: p.line([(x - 2.6, y) for x, y in line], 1.8), blur=0.7) * skin, HIDE_PALE, 0.55)
    c.tone(skin * np.clip(((x0 + x1) / 2 - c.x) / (x1 - x0), -0.5, 0.5), 0.42)
    return skin


def _patch(c, points, colour, tag, inside):
    m = c.mask(lambda p: p.poly(points)) * inside
    c.put(m, colour)
    c.tone(m * (c.noise((tag, "patch"), 14, 10, 2) - 0.5), 0.3)
    closed = [*points, points[0]]
    for a, b in zip(closed, closed[1:]):
        _seam(c, [a, b], inside)


def _ragged_hem(points, rng, depth):
    """A bottom edge from the first point to the last, in torn tongues."""
    (x0, y0), (x1, _) = points
    out, x = [], x0
    while x < x1:
        out.append((x, y0 - rng.uniform(0, depth)))
        x += rng.uniform(5, 11)
    return [*out, (x1, y0)]


def _ridge(c, x0, x1, y, over):
    """The ridge pole with the hide lashed over it: its top is the walk line."""
    _pole(c, (x0 - over, y + 3), (x1 + over, y + 3), 6.0)
    c.put(c.mask(box(x0, y, x1, y + 6.4)), scale(HIDE, 0.8))
    c.put(c.mask(box(x0, y, x1, y + 1.8)), HIDE_PALE)
    for x in np.linspace(x0 + 6, x1 - 6, max(2, int((x1 - x0) / 20))):
        _lash(c, x, y + 3.2, 5.0)


def _mouth(c, cx, top, half, ground, inside):
    """The way in: dark, with one flap tied back."""
    way = [(cx - 3, top), (cx + 3, top), (cx + half, ground), (cx - half, ground)]
    m = c.mask(lambda p: p.poly(way)) * inside
    c.put(m, INSIDE)
    c.tone(m * np.clip((c.y - top) / (ground - top), 0, 1), 0.5)
    flap = [(cx + 1, top), (cx + 5, top + 3), (cx + half * 0.72 + 9, top + (ground - top) * 0.56), (cx + half + 5, ground - 1), (cx + half * 0.55, top + (ground - top) * 0.62)]
    f = c.mask(lambda p: p.poly(flap))
    c.put(f, HIDE_PALE)
    c.tone(f * (c.noise(("flap", cx), 8, 8, 2) - 0.5), 0.3)
    c.put(c.mask(lambda p: p.line([flap[0], flap[4], flap[3]], 1.0)), scale(HIDE_DARK, 0.7))
    _lash(c, cx + half * 0.72 + 5, top + (ground - top) * 0.58, 6.0)


def _guy(c, a, b):
    """A rope to its peg."""
    c.put(c.mask(lambda p: p.line([a, b], 1.5)), scale(ROPE, 0.6))
    c.put(c.mask(lambda p: p.line([a, b], 0.8)), ROPE)
    _pole(c, (b[0] - 1.5, b[1] - 7), (b[0] + 1.5, b[1]), 2.6)


def _skull(c, x, y, s=1.0):
    c.put(c.mask(lambda p: (p.ellipse(x, y, 5.2 * s, 4.6 * s), p.poly([(x - 3 * s, y + 2 * s), (x + 3 * s, y + 2 * s), (x + 1.8 * s, y + 9 * s), (x - 1.8 * s, y + 9 * s)]))), BONE)
    c.put(c.mask(lambda p: [p.ellipse(x + d * 2.2 * s, y + 0.6 * s, 1.4 * s, 1.6 * s) for d in (-1, 1)]), INSIDE)
    horn = lambda d: curve([(x + d * 4 * s, y - 2 * s), (x + d * 9 * s, y - 4 * s), (x + d * 11 * s, y - 10 * s)], closed=False)
    c.put(c.mask(lambda p: [p.line(horn(d), 2.2 * s) for d in (-1, 1)]), scale(BONE, 0.8))


def war_tent(c, _):
    g, y = 144, 16
    for a, b in (((62, 4), (30, g)), ((162, 4), (196, g))):
        _pole(c, a, b, 5.0)
    _guy(c, (72, y + 6), (5, g))
    _guy(c, (152, y + 6), (219, g))
    rng = c.rand("hem")
    outline = [(70, y + 2), (154, y + 2), (172, 58), (206, g - 4), *reversed(_ragged_hem([(18, g), (206, g)], rng, 5)), (52, 58)]
    folds = [((80, y + 6), (44, g)), ((92, y + 6), (72, g)), ((134, y + 6), (152, g)), ((146, y + 6), (184, g))]
    skin = _hide_wall(c, outline, folds, "war", 18, 206)
    _patch(c, [(156, 74), (180, 80), (186, 106), (162, 104)], HIDE_GREY, "east", skin)
    _patch(c, [(40, 92), (62, 86), (66, 110), (38, 116)], HIDE_DARK, "west", skin)
    _seam(c, [(100, y + 8), (88, 66)], skin)
    _mouth(c, 112, 84, 25, g, skin)
    _grin(c, 112, 58, 1.7, skin)
    for a, b in (((74, y + 12), (52, 2)), ((150, y + 12), (174, 2))):
        _pole(c, a, b, 5.0)
    _ridge(c, 72, 152, y, 10)
    _skull(c, 112, y + 12, 1.0)


def tent(c, _):
    g, y = 80, 16
    _guy(c, (42, y + 5), (4, g))
    _guy(c, (86, y + 5), (124, g))
    rng = c.rand("hem")
    outline = [(38, y + 2), (90, y + 2), (98, 40), (114, g - 3), *reversed(_ragged_hem([(14, g), (114, g)], rng, 4)), (30, 40)]
    folds = [((44, y + 5), (26, g)), ((78, y + 5), (90, g)), ((84, y + 5), (104, g))]
    skin = _hide_wall(c, outline, folds, "small", 14, 114)
    _patch(c, [(80, 42), (96, 46), (98, 62), (82, 60)], HIDE_GREY, "side", skin)
    _seam(c, [(52, y + 6), (42, 50)], skin)
    _mouth(c, 62, 36, 16, g, skin)
    for a, b in (((44, y + 9), (30, 2)), ((84, y + 9), (98, 2))):
        _pole(c, a, b, 4.0)
    _ridge(c, 40, 88, y, 7)


def banner(c, _, t):
    """A long hide on a crossed pole. Its foot swings more than its head."""
    _pole(c, (28, 8), (28, 152), 5.0)
    _pole(c, (6, 22), (50, 20), 4.0)
    rows = [i / 10 for i in range(11)]
    sway = [math.sin(math.tau * (t - v * 0.8)) * 5.0 * v ** 1.4 for v in rows]
    left = [(10 + d, 23 + 82 * v) for v, d in zip(rows, sway)]
    right = [(46 + d * 0.9, 22 + 82 * v) for v, d in zip(rows, sway)]
    foot = sway[-1]
    tails = [(46 + foot, 106), (39 + foot * 1.15, 117), (34 + foot, 107), (28 + foot * 1.2, 122), (22 + foot, 107), (16 + foot * 1.15, 116), (10 + foot, 105)]
    cloth = c.mask(lambda p: p.poly([*right, *tails, *left[::-1]]))
    c.put(cloth, HIDE_DARK)
    c.tone(cloth * (c.noise("cloth", 10, 16, 3) - 0.5), 0.36)
    for i in range(10):
        # The band that turns to the light goes down the cloth with the wave.
        lit = math.cos(math.tau * (t - rows[i] * 0.8)) * rows[i]
        band = c.mask(lambda p: p.poly([left[i], right[i], right[i + 1], left[i + 1]])) * cloth
        c.tone(band, 0.2 * lit)
    _grin(c, 28 + sway[5] * 0.95, 60, 1.05, cloth)
    c.put(c.mask(lambda p: [p.line(side, 1.4) for side in (left, right)]) * cloth, HIDE_PALE, 0.6)
    for x in (12, 28, 44):
        _lash(c, x, 22, 5.0)
    _skull(c, 28, 13, 1.0)


def stakes(c, _):
    """Fence posts cut to points and leaned west, at whoever comes."""
    g = 44
    _pole(c, (6, g - 13), (90, g - 11), 4.4)
    for i, (x, tip, w) in enumerate(((24, 14, 6.2), (40, 6, 7.0), (56, 15, 6.4), (71, 5, 7.2), (87, 13, 6.2))):
        lean = 15 + (i % 2) * 4
        colour = scale(POLE, 1.0 + 0.12 * (i % 3 - 1))
        foot, head = (x + 3, g), (x - lean + 3, tip + 8)
        _pole(c, foot, head, w, colour)
        dx, dy = head[0] - foot[0], head[1] - foot[1]
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        cut = [(head[0] - uy * w / 2, head[1] + ux * w / 2), (head[0] + ux * 11, head[1] + uy * 11), (head[0] + uy * w / 2, head[1] - ux * w / 2)]
        c.put(c.mask(lambda p: p.poly(cut)), scale(ROPE, 1.12))
        c.put(c.mask(lambda p: p.poly([cut[0], cut[1], head])), scale(ROPE, 1.3))
        _lash(c, x + 3 - lean * 0.36, g - 12, 7.5)


PIECES = {
    "goblin_war_tent": Piece.foreground((0, 0, 224, 144), war_tent, ink=INK),
    "goblin_tent": Piece.foreground((0, 0, 128, 80), tent, ink=INK),
    "goblin_war_banner": Piece((0, 0, 56, 152), banner, px=3, frames=12, frame_ms=110, ink=INK),
    "goblin_stakes": Piece.foreground((0, 0, 96, 44), stakes, ink=INK),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
