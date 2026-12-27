"""Draw Sage Basin: the herd of sage tortoises, the thorn brake that they walk
through, and the outlaws' hollow.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/sage_basin.py`, and the tortoise's back is the
moving platform that `platform_looks.ron` lays it on.
"""

from __future__ import annotations

import math

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_red_mesa import _beds
from .frontier_slice_props import PAL, PLANK, PLANK_DARK, RAIL_IRON

SAGE, SAGE_LIGHT, SAGE_DARK = (124, 144, 118), (168, 182, 148), (78, 98, 84)
BARK = (88, 68, 56)
THORN, THORN_LIGHT = (92, 76, 66), (150, 128, 104)
SHELL, SHELL_LIGHT, SHELL_DARK = (134, 112, 74), (176, 150, 102), (78, 62, 46)
HIDE, HIDE_DARK = (112, 102, 82), (72, 64, 54)
INK = (40, 32, 32)

#: The tortoise's frame, and the walk line on its back: `(x0, x1, y)`.
TORTOISE = (304, 160)
BACK = (56, 232, 38)


def _sage(c, x, foot, r, tag):
    """A clump of sage on a woody foot, `r` across each way."""
    rng = c.rand("sage", tag, int(x))
    stems = [(x + rng.uniform(-r, r) * .9, foot - r * rng.uniform(.5, 1.25)) for _ in range(7)]
    c.put(c.mask(lambda p: [p.line([(x + (sx - x) * .2, foot), (sx, sy)], 2) for sx, sy in stems]), BARK)
    leaves = []
    for sx, sy in stems:
        leaves += [(sx + rng.gauss(0, r * .28), sy + rng.gauss(0, r * .24), rng.uniform(2.2, 4.6)) for _ in range(int(5 + r / 3))]
    for tone, dx, dy, k in ((SAGE_DARK, 1.5, 2.0, 1.25), (SAGE, 0, 0, 1.0), (SAGE_LIGHT, -1.2, -1.4, .5)):
        c.put(c.mask(lambda p: [p.ellipse(lx + dx, min(ly + dy, foot - 1), lr * k, lr * k * .7) for lx, ly, lr in leaves]), tone)


def tortoise(c, _kit, t):
    """A tortoise as tall as a robot, with sage on its shell. It walks right."""
    ground = TORTOISE[1]
    sway = 1.2 * math.sin(t * math.tau)

    def leg(hip, phase, shade):
        """One leg, on the ground for most of its step."""
        s = (t + phase) % 1.0
        if s < .7:
            reach, lift = 15 - 30 * s / .7, 0.0
        else:
            u = (s - .7) / .3
            reach, lift = -15 + 30 * u, 11 * math.sin(u * math.pi)
        foot, sole = hip + reach, ground - lift
        shape = [(hip - 15, 100), (hip + 15, 100), (foot + 15, sole - 14), (foot + 17, sole), (foot - 14, sole), (foot - 13, sole - 14)]
        c.put(c.mask(lambda p: p.poly(shape)), INK)
        inner = [(hip - 12.5, 100), (hip + 12.5, 100), (foot + 12.5, sole - 14), (foot + 14, sole - 2.5), (foot - 11.5, sole - 2.5), (foot - 10.5, sole - 14)]
        c.put(c.mask(lambda p: p.poly(inner)), shade)
        c.put(c.mask(lambda p: [p.line([(hip + (foot - hip) * k - 10, 100 + (sole - 100) * k), (hip + (foot - hip) * k + 9, 100 + (sole - 100) * k + 3)], 1.3)
                                for k in (.35, .5, .65)]), scale(shade, .7))
        c.put(c.mask(lambda p: [p.ellipse(foot + dx, sole - 3, 3, 2.6) for dx in (2, 8, 13)]), (196, 180, 142))

    for hip, phase in ((96, .5), (206, 0.0)):
        leg(hip, phase, HIDE_DARK)
    # The tail, and the neck and head, which nod as it walks.
    c.put(c.mask(lambda p: p.poly([(50, 96), (26, 112 + sway), (48, 108)])), INK)
    c.put(c.mask(lambda p: p.poly([(50, 98), (31, 110 + sway), (48, 106)])), HIDE)
    nod = 2.5 * math.sin(t * math.tau * 2)
    hx, hy = 272, 74 + nod
    c.put(c.mask(lambda p: p.poly([(226, 78), (hx - 10, hy - 12), (hx + 2, hy + 12), (228, 112)])), INK)
    c.put(c.mask(lambda p: p.poly([(226, 82), (hx - 10, hy - 9), (hx, hy + 9), (228, 108)])), HIDE)
    c.put(c.mask(lambda p: [p.line([(238 + 8 * n, 84 - n + nod * n / 5), (241 + 8 * n, 105 - 2.4 * n + nod * n / 5)], 1.4) for n in range(4)]), HIDE_DARK)
    c.put(c.mask(lambda p: [p.ellipse(hx + 2, hy, 20, 15), p.poly([(hx + 14, hy - 8), (hx + 29, hy + 1), (hx + 24, hy + 10), (hx + 8, hy + 14)])]), INK)
    head = c.mask(lambda p: [p.ellipse(hx + 2, hy, 17.5, 12.5), p.poly([(hx + 14, hy - 5), (hx + 26, hy + 2), (hx + 22, hy + 8), (hx + 8, hy + 11)])])
    c.put(head, HIDE)
    c.tone(head * np.clip((c.y - hy) / 14, 0, 1), -.25)
    c.put(c.mask(lambda p: p.line([(hx + 26, hy + 4), (hx + 14, hy + 6), (hx + 6, hy + 4)], 1.6)), INK)
    c.put(c.mask(lambda p: p.ellipse(hx + 9, hy - 4, 3.4, 3.8)), INK)
    c.put(c.mask(lambda p: p.ellipse(hx + 10, hy - 5.2, 1.1)), (240, 232, 210))
    c.put(c.mask(lambda p: p.line([(hx + 3, hy - 9), (hx + 14, hy - 8)], 2.2)), HIDE_DARK)
    for hip, phase in ((74, 0.0), (184, .5)):
        leg(hip, phase, HIDE)
    # The shell: flat on top, where earth has settled and the sage grows.
    x0, x1, top = BACK
    dome = [(38, 106), (40, 84), (48, 60), (60, 44), (x0 + 18, top), (x1 - 18, top), (x1 - 2, 46), (240, 62), (248, 86), (250, 106)]
    c.put(c.mask(lambda p: p.poly([*dome, (238, 118), (52, 118)])), INK)
    shell = c.mask(lambda p: p.poly([(41, 104), (43, 85), (51, 62), (62, 47), (x0 + 19, top + 3), (x1 - 19, top + 3), (x1 - 5, 49), (237, 64), (245, 87), (247, 104)]))
    c.put(shell, SHELL)
    c.tone(shell * np.clip((c.y - 60) / 46, 0, 1), -.3)
    c.tone(shell * (c.noise("shell", 26, 12, 3) - .5), .22)
    for n, x in enumerate((74, 114, 154, 194, 230)):
        lean = (x - 146) * .16
        plate = [(x - 18, 98), (x - 21 - lean * .3, 76), (x - 11 - lean, 56), (x + 11 - lean, 56), (x + 21 - lean * .3, 76), (x + 18, 98)]
        c.put(shell * c.mask(lambda p: p.line([*plate, plate[0]], 2.6)), SHELL_DARK)
        c.put(shell * c.mask(lambda p: p.line([(px - 1.4, py + 2) for px, py in plate[1:4]], 1.4)), SHELL_LIGHT, .8)
        c.put(shell * c.mask(lambda p: p.poly([(x - 9 - lean * .5, 88), (x - 10 - lean * .7, 76), (x - lean * .8, 68), (x + 10 - lean * .7, 76), (x + 9 - lean * .5, 88)])), SHELL_LIGHT, .28)
    c.put(c.mask(lambda p: p.line([(40, 107), (249, 107)], 9)), INK)
    c.put(c.mask(lambda p: p.line([(42, 106), (247, 106)], 6)), SHELL_LIGHT)
    c.put(c.mask(lambda p: [p.line([(x, 103), (x, 110)], 1.6) for x in range(56, 246, 19)]), SHELL_DARK)
    # Earth and grass along the walk line.
    rng = c.rand("back")
    earth = [(x0 + 4, top + 12), (x0 + 16, top + 1), (x1 - 16, top + 1), (x1 - 4, top + 12)]
    c.put(c.mask(lambda p: p.poly(earth + [(x, top + 13 + rng.uniform(-2, 5)) for x in range(x1 - 8, x0 + 4, -9)])), (112, 82, 60))
    c.put(c.mask(lambda p: p.line([(x0 + 15, top + 1.5), (x1 - 15, top + 1.5)], 3)), (156, 150, 104))
    blades = [(x, rng.uniform(3, 7), rng.uniform(-2, 2)) for x in range(x0 + 16, x1 - 14, 5)]
    c.put(c.mask(lambda p: [p.line([(x, top + 2), (x + lean, top - h)], 1.3) for x, h, lean in blades]), SAGE)
    _sage(c, x0 + 20, top + 5, 17, "west")
    _sage(c, x1 - 22, top + 5, 13, "east")


def thorns(tag):
    """A stretch of the thorn brake: canes that arch over each other. Each cane
    comes down inside the piece, so pieces stand side by side with no cut."""

    def draw(c, _kit):
        w, h = 248, 64
        rng = c.rand("thorns", tag)
        c.put(c.mask(lambda p: p.poly([(0, h)] + [(x, h - 18 - rng.uniform(0, 12)) for x in range(0, w + 1, 16)] + [(w, h)]), blur=1.2), (58, 46, 46), .85)
        canes = []
        for _ in range(30):
            span, high = rng.uniform(50, 120), rng.uniform(22, 58)
            x = rng.uniform(4, w - 4 - span)
            canes.append([(x + span * u, h - high * math.sin(u * math.pi) ** .8 - 2) for u in np.linspace(0, 1, 13)])
        for n, cane in enumerate(canes):
            near = n / len(canes)
            c.put(c.mask(lambda p: p.line(cane, 4.4)), INK)
            c.put(c.mask(lambda p: p.line(cane, 2.6)), tuple(int(a + (b - a) * near) for a, b in zip(THORN, THORN_LIGHT)))
            spikes = []
            for (ax, ay), (bx, by) in list(zip(cane, cane[1:]))[1:-1]:
                side = 1 if rng.random() < .5 else -1
                length = math.hypot(bx - ax, by - ay) or 1
                nx, ny = -(by - ay) / length * side, (bx - ax) / length * side
                spikes.append([(ax, ay), (ax + nx * 8 + 2, ay + ny * 8)])
            c.put(c.mask(lambda p: [p.line(spike, 1.7) for spike in spikes]), (218, 200, 168))
        berries = [(rng.uniform(6, w - 6), rng.uniform(h - 44, h - 12)) for _ in range(9)]
        c.put(c.mask(lambda p: [p.ellipse(x, y, 3) for x, y in berries]), (170, 52, 58))

    return draw


def brush_wall(c, _kit):
    """Cut sage heaped up in the mouth of the outlaws' hollow."""
    c.put(c.mask(box(4, 12, 60, 112), blur=1.5), (52, 44, 42), .9)
    rng = c.rand("brush")
    poles = [((rng.uniform(4, 58), 112), (rng.uniform(2, 62), rng.uniform(2, 30))) for _ in range(9)]
    c.put(c.mask(lambda p: [p.line(pole, 4) for pole in poles]), INK)
    c.put(c.mask(lambda p: [p.line(pole, 2.2) for pole in poles]), BARK)
    for n, foot in enumerate((40, 58, 76, 94, 112)):
        for x in (16, 34, 50):
            _sage(c, x + rng.uniform(-5, 5), foot, 15, n)


def sage_clump(r, tag):
    def draw(c, _kit):
        w = r * 2 + 24
        for x, k in ((w * .3, .7), (w * .72, .62), (w * .5, 1.0)):
            _sage(c, x, r * 1.4 + 6, r * k, tag)

    return draw


def hollow_wall(c, _kit):
    """The far wall of the outlaws' hollow."""
    wall, _ = _beds(c, 480, 176)
    c.tone(wall, -.22)
    c.light(wall * np.clip(1 - np.hypot(c.x - 210, c.y - 160) / 170, 0, 1), (240, 160, 90), .5)


def _line():
    """The camp's washing line."""
    return [(15 + 288 * u, 24 + 22 * math.sin(u * math.pi)) for u in np.linspace(0, 1, 20)]


def campfire(pen, t):
    """The fire in the ring of stones, under the pot."""
    TL.fire(pen, t, [(148, 111, 17, 6, .2), (158, 111, 20, 7, 2.6), (168, 111, 16, 6, 4.4)], ink=1.5, sparks=2)


def washing(pen, t):
    """The outlaws' washing: a shirt, long johns and a blanket."""
    for n, (u, colour, w, h) in enumerate(((.2, (150, 56, 44), 30, 34), (.42, (206, 194, 170), 26, 40), (.68, (70, 84, 112), 34, 30))):
        x, y = 15 + 288 * u, 24 + 22 * math.sin(u * math.pi)
        at = TL.hanging(t, n * 1.9, x, y, 6.5, h)
        edge = lambda pts: [at(a * w, b * h) for a, b in pts]
        if n == 0:
            shape = [(.14, 0), (.36, .02), (.5, .10), (.64, .02), (.86, 0), (1.12, .30), (.95, .42), (.84, .33), (.86, 1), (.14, 1), (.16, .33), (.05, .42), (-.12, .30)]
        elif n == 1:
            shape = [(.06, 0), (.94, 0), (.98, .5), (.96, 1), (.60, 1), (.52, .52), (.44, 1), (.04, 1), (.02, .5)]
        else:
            shape = [(0, 0), (1, 0), (1, .5), (1, 1), (.5, 1), (0, 1), (0, .5)]

        def folds():
            for k in (.3, .66):
                pen.line(TL.path(edge([(k, .16), (k + .03, .5), (k - .02, .9)])), 1.5, scale(colour, .7))
            if n == 2:
                pen.fill(TL.poly(edge([(0, .66), (1, .66), (1, .8), (0, .8)])), (214, 190, 140))

        pen.shape(TL.poly(edge(shape)), colour, ink=1.6, shade=(4, 1.5), lit=0, marks=folds)
        for k in (.2, .8):
            px, py = at(k * w, 0)
            pen.shape(f"M {px - 1.5},{py - 3} h 3 v 7 h -3 Z", (216, 178, 118), ink=1, shade=0, lit=0)


def camp(c, _kit):
    """What the outlaws keep in the hollow: a ring of stones with a coffee pot
    over it, two bedrolls and a line. The fire (`frontier_sage_campfire`) and
    the washing (`frontier_sage_washing`) move."""
    foot = 120
    # The line, between two poles.
    for x in (12, 300):
        c.put(c.mask(lambda p: p.line([(x, foot), (x + 3, 20)], 5)), INK)
        c.put(c.mask(lambda p: p.line([(x, foot), (x + 3, 22)], 3)), PLANK)
    c.put(c.mask(lambda p: p.line(_line(), 1.6)), (206, 184, 140))
    # Bedrolls.
    for x, colour in ((26, (122, 78, 60)), (216, (84, 96, 80))):
        c.put(c.mask(lambda p: [p.rect(x, foot - 13, x + 70, foot), p.ellipse(x + 70, foot - 9, 9)]), INK)
        c.put(c.mask(lambda p: [p.rect(x + 2, foot - 11, x + 70, foot - 2), p.ellipse(x + 70, foot - 9, 7)]), colour)
        c.put(c.mask(lambda p: p.ellipse(x + 70, foot - 9, 3.4)), scale(colour, .6))
        c.put(c.mask(lambda p: [p.rect(xx, foot - 12, xx + 3, foot - 1) for xx in (x + 16, x + 44)]), PLANK_DARK)
    # The light of the fire, its logs and stones, and the pot over it.
    c.put(c.mask(lambda p: p.ellipse(158, foot - 14, 40, 28), blur=10), (255, 170, 80), .4)
    c.put(c.mask(lambda p: [p.line([(140, foot - 3), (176, foot - 9)], 5), p.line([(176, foot - 3), (140, foot - 9)], 5)]), BARK)
    c.put(c.mask(lambda p: [p.ellipse(x, foot - 4, 7, 5) for x in range(134, 186, 12)]), INK)
    c.put(c.mask(lambda p: [p.ellipse(x - .5, foot - 5, 5.4, 3.6) for x in range(134, 186, 12)]), (138, 120, 112))
    c.put(c.mask(lambda p: [p.line([(134, foot), (158, 62)], 3), p.line([(182, foot), (158, 62)], 3), p.line([(158, 62), (158, 72)], 1.6)]), RAIL_IRON)
    c.put(c.mask(lambda p: p.poly([(149, 72), (167, 72), (170, 90), (146, 90)])), INK)
    c.put(c.mask(lambda p: p.poly([(151, 74), (165, 74), (167, 88), (149, 88)])), (92, 100, 112))


PIECES = {
    "frontier_sage_tortoise": Piece((0, 0, *TORTOISE), tortoise, px=2.0, frames=12, frame_ms=140),
    **{f"frontier_sage_thorns_{n}": Piece((0, 0, 248, 64), thorns(n)) for n in (1, 2, 3)},
    "frontier_sage_brush_wall": Piece((0, 0, 64, 112), brush_wall),
    "frontier_sage_clump_low": Piece((0, 0, 68, 37), sage_clump(22, "low")),
    "frontier_sage_clump_high": Piece((0, 0, 96, 57), sage_clump(36, "high")),
    "frontier_sage_hollow": Piece((0, 0, 480, 176), hollow_wall),
    "frontier_sage_camp": Piece((0, 0, 320, 120), camp),
    "frontier_sage_campfire": TL.body((134, 80, 182, 116), TL.loop(campfire, TL.FIRE[0]), px=4, frames=12, frame_ms=80),
    "frontier_sage_washing": TL.body((60, 30, 258, 94), TL.loop(washing), px=3, frames=14, frame_ms=110),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
