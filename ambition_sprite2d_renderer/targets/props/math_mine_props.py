"""The Möbius Mine (`math_mobius_mine`, the Math dimension): under the
Fractal Woods, down a hole in their floor. A mine with one side: at its far
end the half twist turns the world over, and the way back is the ceiling.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/math_town/make_specs.py` (`mobius_mine`):
the floor (y 576), the ceiling's underside (y 64), both walked on; the shaft
down from the woods (x 96..160) and its ladder (x 112..144); the half
twist's switch (x 1480).

- `mine_tunnel`: rock in strata, veins of ore, timber sets every 300 (two
  posts leaning in, a cap and a sill: the same seen either way up), lanterns hung from the caps and stood
  on the floor (one of each, for whichever way is up), the rails along the
  floor that, at the far end, twist up the back wall in a half turn and run
  back along the ceiling; a mine cart on the floor, another on the ceiling;
  the shaft's timbering.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._finish import curve
from ._town_kit import box, mix
from .math_town_terraces import PAL

W, H = 1600, 640
FLOOR, CEIL = 576, 64
SHAFT = (96, 160)
TWIST = (1380, 1560)
SWITCH_CENTER = 1492
ROCK = (86, 76, 70)
ROCK_DARK = (58, 50, 46)
ROCK_LIGHT = (120, 106, 94)
BED = (36, 30, 38)
BED_STONES = ((74, 62, 70), (66, 56, 66), (84, 68, 70))
EDGE, EDGE_LIGHT, EDGE_INK = (206, 160, 98), (246, 214, 150), (24, 18, 22)
TIMBER = (120, 86, 52)
TIMBER_DARK = (84, 58, 36)
RAIL = (150, 150, 160)
LAMP = (255, 210, 130)


def cart(c, x, y, up):
    """A mine cart on the floor (`up`) or hung on the ceiling."""
    s = 1 if up else -1
    body = c.mask(lambda p: p.poly([(x - 28, y - s * 12), (x + 28, y - s * 12), (x + 34, y - s * 40), (x - 34, y - s * 40)]))
    c.put(body, (110, 96, 80))
    c.put(body * c.mask(lambda p: [p.rect(x - 34, yy, x + 34, yy + 2) for yy in (y - s * 22, y - s * 32)]), (80, 70, 60))
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y - s * 7, 7) for dx in (-18, 18)]), (50, 48, 52))
    c.put(c.mask(lambda p: [p.ellipse(x + dx + rx, y - s * 46 + ry, 7, 5) for dx in (-16, 0, 16) for rx, ry in ((0, 0),)]), (190, 160, 90))


def track(c):
    """Draw one track from the floor to the ceiling."""
    start, outer = TWIST
    low, high = FLOOR - 8, CEIL + 8
    center = [(16, low)]
    rails = [[(16, low + offset)] for offset in (-5, 5)]
    ties = [(x, low, 0, 1) for x in range(30, start, 28)]
    for step in range(65):
        t = step / 64
        x = start + (outer - start) * math.sin(math.pi * t)
        y = low + (high - low) * t * t * (3 - 2 * t)
        dx = (outer - start) * math.pi * math.cos(math.pi * t)
        dy = (high - low) * 6 * t * (1 - t)
        length = math.hypot(dx, dy)
        roll = math.cos(math.pi * t)
        nx, ny = -dy / length * roll, dx / length * roll
        center.append((x, y))
        for rail, offset in zip(rails, (-5, 5)):
            rail.append((x + nx * offset, y + ny * offset))
        if step % 3 == 0:
            ties.append((x, y, nx, ny))
    center.append((16, high))
    for rail, offset in zip(rails, (-5, 5)):
        rail.append((16, high + offset))
    ties.extend((x, high, 0, 1) for x in range(30, start, 28))

    c.put(c.mask(lambda p: p.line(center, 17)), ROCK_DARK)
    c.put(c.mask(lambda p: [
        p.line([(x - 11 * nx, y - 11 * ny), (x + 11 * nx, y + 11 * ny)], 4)
        for x, y, nx, ny in ties
    ]), TIMBER)
    c.put(c.mask(lambda p: [p.line(rail, 3) for rail in rails]), RAIL)


def ground(c):
    """What a body walks on, either way up: a dark bed of stones with a thick
    light edge, so that it stands out from the wall behind it."""
    s0, s1 = SHAFT
    rng = c.rand("mine ground")
    for y0, y1, edge, s, spans in ((FLOOR, H, FLOOR, 1, ((16, W - 16),)), (0, CEIL, CEIL, -1, ((16, s0), (s1, W - 16)))):
        for x0, x1 in spans:
            bed = c.mask(box(x0, y0, x1, y1))
            c.put(bed, BED)
            stones = []
            for row in range(3):
                x = x0 - rng.uniform(0, 20)
                while x < x1:
                    wide = rng.uniform(22, 44)
                    y = edge + s * (17 + row * 18)
                    stones.append((x + wide / 2, y, wide / 2 - 1.6, 7.4, rng.choice(BED_STONES)))
                    x += wide
            for x, y, rx, ry, colour in stones:
                stone = c.mask(lambda p: p.poly(curve([(x - rx, y), (x - rx * .7, y - ry), (x + rx * .7, y - ry), (x + rx, y), (x + rx * .7, y + ry), (x - rx * .7, y + ry)]))) * bed
                c.put(stone, colour)
                c.put(stone * c.mask(lambda p: p.line([(x - rx * .6, y - ry + 1.4), (x + rx * .6, y - ry + 1.4)], 1.6)), mix(colour, (255, 240, 214), .3))
            c.put(c.mask(box(x0, min(edge, edge + s * 9), x1, max(edge, edge + s * 9))), EDGE_INK)
            c.put(c.mask(box(x0, min(edge, edge + s * 6.4), x1, max(edge, edge + s * 6.4))), EDGE)
            c.put(c.mask(box(x0, min(edge, edge + s * 2.2), x1, max(edge, edge + s * 2.2))), EDGE_LIGHT)


def switch_mounts(c):
    """Draw the same mount behind each switch."""
    x = SWITCH_CENTER
    for surface, up in ((FLOOR, 1), (CEIL, -1)):
        c.light(c.mask(lambda p: p.ellipse(x, surface - 24 * up, 44, 32), blur=14), LAMP, 0.22)
        c.put(c.mask(lambda p: p.poly([
            (x - 22, surface), (x + 22, surface),
            (x + 17, surface - 38 * up), (x - 17, surface - 38 * up),
        ])), TIMBER_DARK)
        c.put(c.mask(lambda p: p.line([
            (x - 22, surface), (x - 17, surface - 38 * up),
            (x + 17, surface - 38 * up), (x + 22, surface),
        ], 2.5)), (206, 165, 91))
        c.put(c.mask(lambda p: [
            p.ellipse(x + shift, surface - 32 * up, 1.8) for shift in (-12, 12)
        ]), RAIL)


def tunnel(c, k):
    rng = c.rand("mine")
    # Rock in strata, darker at the ends of the face.
    rock = c.mask(box(16, 0, W - 16, H))
    c.put(rock, ROCK)
    c.put(rock * c.mask(lambda p: [p.poly([(16, y), (W - 16, y + rng.uniform(-30, 30)), (W - 16, y + 10), (16, y + 8)]) for y in range(80, FLOOR, 46)]), ROCK_DARK, 0.6)
    c.tone(rock * (c.noise("mine_rock", 14, 8, 3) - 0.5), 0.2)
    c.put(rock * c.mask(lambda p: [p.ellipse(rng.uniform(20, W - 20), rng.uniform(70, FLOOR - 10), rng.uniform(2, 6)) for _ in range(80)]), ROCK_LIGHT, 0.6)
    # Veins of ore in the strata, glinting.
    for _ in range(14):
        vx, vy = rng.uniform(200, TWIST[0] - 40), rng.uniform(CEIL + 60, FLOOR - 60)
        pts = [(vx + i * 14, vy + rng.uniform(-6, 6)) for i in range(6)]
        c.put(c.mask(lambda p: p.line(pts, 2.4)), (200, 170, 90))
        c.put(c.mask(lambda p: [p.ellipse(x_, y_, 1.4) for x_, y_ in pts[::2]]), (255, 240, 180))
    # Keep the rail bed and the half turn on the near face.
    # The openings between the supports look into the deep gallery.
    c.cut(c.mask(lambda p: p.poly([
        (174, 224), (217, 147), (320, 108), (518, 88), (681, 132),
        (795, 122), (912, 83), (1080, 98), (1220, 146), (1302, 225),
        (1328, 385), (1240, 520), (1102, 546), (972, 533), (819, 496),
        (659, 519), (444, 550), (253, 508), (172, 420),
    ])))
    # The shaft up to the woods: its timbering, an opening of light.
    s0, s1 = SHAFT
    c.put(c.mask(box(s0, 0, s1, CEIL)), (190, 200, 150))
    c.light(c.mask(lambda p: p.poly([(s0, 0), (s1, 0), (s1 + 40, 260), (s0 - 40, 260)]), blur=12), (220, 230, 170), 0.3)
    c.put(c.mask(lambda p: [p.rect(x, 0, x + 6, CEIL + 12) for x in (s0 - 6, s1)]), TIMBER_DARK)
    # Timber sets every 300: two posts leaning in, a cap across their tops,
    # a sill under their feet, the same seen either way up.
    for x in range(330, TWIST[0] - 60, 300):
        c.put(c.mask(lambda p: (p.poly([(x - 70, FLOOR), (x - 54, FLOOR), (x - 44, CEIL), (x - 60, CEIL)]),
                                p.poly([(x + 54, FLOOR), (x + 70, FLOOR), (x + 60, CEIL), (x + 44, CEIL)]))), TIMBER)
        c.put(c.mask(lambda p: (p.line([(x - 70, FLOOR), (x - 60, CEIL)], 3), p.line([(x + 54, FLOOR), (x + 44, CEIL)], 3))), mix(TIMBER, (255, 230, 190), 0.25))
        c.put(c.mask(lambda p: [p.rect(x - 80, y, x + 80, y + 14) for y in (CEIL, FLOOR - 14)]), TIMBER_DARK)
        c.put(c.mask(lambda p: [p.poly([(x + s_ * 44, CEIL + 14), (x + s_ * 44, CEIL + 40), (x + s_ * 20, CEIL + 14)]) for s_ in (-1, 1)]), TIMBER_DARK)
    # Lanterns: one hung from a cap, one stood on the floor, by turns.
    for i, x in enumerate(range(480, TWIST[0], 300)):
        y = CEIL + 26 if i % 2 == 0 else FLOOR - 22
        c.put(c.mask(lambda p: p.rect(x - 1, CEIL + 10 if i % 2 == 0 else y, x + 1, y if i % 2 == 0 else FLOOR)), (60, 60, 64))
        c.put(c.mask(lambda p: p.rect(x - 6, y - 8, x + 6, y + 8)), LAMP)
        c.light(c.mask(lambda p: p.ellipse(x, y, 70, 50), blur=20), LAMP, 0.3)
    ground(c)
    track(c)
    switch_mounts(c)
    # A cart on the floor; another, the same way up to whoever is on the
    # ceiling, hung there.
    cart(c, 760, FLOOR - 2, True)
    cart(c, 1080, CEIL + 2, False)


PIECES: Dict[str, Piece] = {
    "mine_tunnel": Piece((16, 0, W - 16, H), tunnel),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
