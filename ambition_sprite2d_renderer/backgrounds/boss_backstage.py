"""The Boss dimension behind the scenes: the foyer and the green room.

The show itself is ``boss_stage.py``. The rooms on each side of it are inside
the building, so each has a wall of its own and not the stadium's sky:

* the foyer (the lobby): dark panels, tall doors with the light of the show
  behind them, columns, and a merch counter;
* backstage (the green room): brick, pipes and lamps, mirrors with bulbs,
  road cases and a rail of stage clothes.

A 16:9 view of a room shows about 0.45 of the panel's width and the band
0.37 to 0.63 of its height, so a thing the size of a door is 0.09 high. The
floor of the wall is at ``FLOOR`` as it is drawn, and ``_lowered`` puts it
behind the floor of the room. Nothing is in
front of the play, and nothing is writing: the game draws some
rooms' backdrops mirrored.
"""

from __future__ import annotations

import math

import numpy as np

from .artkit import Art, mix, scale, smoothstep
from .boss_stage import SHOW
from .parts import haze, lamps, solid

FLOOR = 0.600
CEILING = 0.340

WALL = {"top": (24, 14, 40), "body": (52, 30, 74), "trim": (120, 78, 140), "dark": (16, 10, 28), "carpet": (46, 16, 44)}
BRICK = {"body": (74, 48, 58), "light": (112, 76, 80), "dark": (28, 18, 28), "pipe": (92, 84, 104), "warm": (255, 196, 122), "teal": (58, 140, 146)}


def _floor(a: Art, layer: np.ndarray, colour, sheen, strength: float) -> None:
    ground = (a.v > FLOOR).astype(np.float32)
    a.put(layer, ground, a.ramp([(0.0, colour), (FLOOR, mix(colour, sheen, 0.25)), (FLOOR + 0.05, colour), (1.0, scale(colour, 0.4))]))
    a.light(layer, ground * smoothstep(FLOOR + 0.05, FLOOR, a.v), sheen, strength)
    a.shade(layer, a.band(FLOOR + 0.001, 0.003, 1.0), 0.5)


def boss_foyer_wall(art_: Art) -> np.ndarray:
    a = art_
    layer = a.opaque(a.ramp([(0.0, WALL["dark"]), (CEILING, WALL["top"]), (0.46, WALL["body"]), (FLOOR, mix(WALL["body"], WALL["dark"], 0.35)), (1.0, WALL["dark"])]))
    # Panels: a wainscot below and tall fields above.
    lines, pen = a.drawing()
    for k in range(34):
        u = k * 0.03
        pen.rect(u - 0.0005, CEILING + 0.02, u + 0.0005, FLOOR)
    pen.rect(0.0, 0.547, 1.0, 0.549)
    a.shade(layer, a.mask_of(lines), 0.45)
    a.light(layer, a.shift(a.mask_of(lines), 0.0009, 0.0011), WALL["trim"], 0.22)
    a.put(layer, a.band(CEILING + 0.016, 0.004, 1.0), WALL["trim"], 0.55)
    # The doors of the hall: the light of the show comes through their panes
    # and under them.
    doors = [0.10, 0.30, 0.70, 0.90]
    for u in doors:
        glow, glow_pen = a.drawing()
        glow_pen.rect(u - 0.036, 0.456, u + 0.036, FLOOR)
        a.light(layer, a.mask_of(glow, blur=14.0), SHOW["magenta"], 0.55)
        frame, frame_pen = a.drawing()
        frame_pen.rect(u - 0.037, 0.452, u + 0.037, FLOOR)
        frame_pen.ellipse(u, 0.452, 0.037, 0.022)
        a.put(layer, a.mask_of(frame), mix(WALL["dark"], WALL["trim"], 0.30))
        leaf, leaf_pen = a.drawing()
        pane, pane_pen = a.drawing()
        for side in (-1, 1):
            c = u + side * 0.0165
            leaf_pen.rect(c - 0.0150, 0.462, c + 0.0150, FLOOR - 0.002)
            pane_pen.rect(c - 0.0085, 0.474, c + 0.0085, 0.548)
        a.put(layer, a.mask_of(leaf), WALL["dark"])
        fan, fan_pen = a.drawing()
        fan_pen.ellipse(u, 0.452, 0.030, 0.0165)
        light = a.mask_of(pane) + a.mask_of(fan) * (a.v < 0.4515)
        a.put(layer, light, a.ramp([(0.0, SHOW["violet"]), (0.44, SHOW["violet"]), (0.55, mix(SHOW["magenta"], SHOW["amber"], 0.30)), (1.0, SHOW["amber"])]), 0.85)
        handles, handle_pen = a.drawing()
        for side in (-1, 1):
            handle_pen.rect(u + side * 0.0028 - 0.0009, 0.532, u + side * 0.0028 + 0.0009, 0.558)
        a.put(layer, a.mask_of(handles), SHOW["gold"], 0.8)
    _floor(a, layer, WALL["carpet"], SHOW["magenta"], 0.14)
    for u in doors:
        a.light(layer, a.spot(u, FLOOR + 0.006, 0.055, 1.6, squash=3.0) * (a.v > FLOOR), SHOW["amber"], 0.26)
    # Wall lamps between the doors, each with its cone of light up and down.
    for k in range(6):
        u = 0.20 * k
        a.light(layer, a.spot(u, 0.487, 0.055, 1.8, squash=0.6), SHOW["amber"], 0.34)
    lamps(a, layer, [(0.20 * k, 0.488, 0.0032) for k in range(6)], SHOW["amber"], halo=2.6, strength=0.7)
    a.grain(layer, "foyer")
    return layer


def boss_foyer_columns(art_: Art) -> np.ndarray:
    a = art_
    image, pen = a.drawing()
    brass, brass_pen = a.drawing()
    for k in range(4):
        u = 0.02 + 0.32 * k
        pen.rect(u - 0.013, 0.0, u + 0.013, FLOOR + 0.008)
        pen.poly([(u - 0.013, 0.395), (u + 0.013, 0.395), (u + 0.024, 0.372), (u - 0.024, 0.372)])
        pen.rect(u - 0.018, FLOOR - 0.018, u + 0.018, FLOOR + 0.008)
        for v in (0.396, FLOOR - 0.020):
            brass_pen.rect(u - 0.0145, v - 0.0016, u + 0.0145, v + 0.0016)
    # The merch counter: shirts on a rack over it, under a striped awning.
    c0, c1 = 0.415, 0.575
    pen.rect(c0, 0.565, c1, FLOOR + 0.008)
    pen.rect(c0 + 0.004, 0.478, c0 + 0.007, 0.565)
    pen.rect(c1 - 0.007, 0.478, c1 - 0.004, 0.565)
    pen.rect(c0 + 0.004, 0.502, c1 - 0.004, 0.504)
    brass_pen.rect(c0 - 0.003, 0.5625, c1 + 0.003, 0.5660)
    awning, awning_pen = a.drawing()
    stripe, stripe_pen = a.drawing()
    n = 10
    w = (c1 - c0 + 0.020) / n
    for k in range(n):
        u = c0 - 0.010 + k * w
        (stripe_pen if k % 2 else awning_pen).poly([(u + 0.003, 0.462), (u + w + 0.003 * (k < n - 1), 0.462), (u + w, 0.482), (u, 0.482)])
        (stripe_pen if k % 2 else awning_pen).ellipse(u + w / 2, 0.482, w / 2, 0.005)
    shirts = []
    for k in range(6):
        u = c0 + 0.024 + k * 0.0225
        shirt, shirt_pen = a.drawing()
        shirt_pen.poly([(u - 0.0050, 0.507), (u + 0.0050, 0.507), (u + 0.0100, 0.514), (u + 0.0078, 0.521), (u + 0.0056, 0.518),
                        (u + 0.0056, 0.540), (u - 0.0056, 0.540), (u - 0.0056, 0.518), (u - 0.0078, 0.521), (u - 0.0100, 0.514)])
        shirts.append((u, a.mask_of(shirt)))
    mask = np.maximum.reduce([a.mask_of(image), a.mask_of(brass), a.mask_of(awning), a.mask_of(stripe)] + [m for _, m in shirts])
    layer = solid(a, mask, (70, 44, 92), (30, 18, 44), 0.37, FLOOR, "columns", 0.05)
    # The columns are round: the light is at one side and the edge is dark.
    columns = a.mask_of(image)
    a.light(layer, a.rim(columns, 0.003, 0.0, 0.8) * columns, SHOW["magenta"], 0.45)
    a.shade(layer, a.rim(columns, -0.004, 0.0, 1.0) * columns, 0.45)
    a.put(layer, a.mask_of(brass), SHOW["gold"], 0.8)
    a.put(layer, a.mask_of(awning), scale(SHOW["red"], 0.72))
    a.put(layer, a.mask_of(stripe), (212, 184, 176))
    for k, (u, m) in enumerate(shirts):
        a.put(layer, m, ((30, 26, 40), (160, 38, 100), (44, 120, 140))[k % 3])
        # A triangle on each: the tour's mark.
        mark, mark_pen = a.drawing()
        mark_pen.poly([(u, 0.5205), (u + 0.0032, 0.5270), (u - 0.0032, 0.5270)])
        a.put(layer, a.mask_of(mark), (SHOW["gold"], SHOW["spot"], SHOW["gold"])[k % 3], 0.9)
    a.light(layer, mask * a.spot(0.495, 0.520, 0.09, 1.6), SHOW["amber"], 0.28)
    haze(a, layer, WALL["body"], 0.10)
    return layer


def boss_backstage_wall(art_: Art) -> np.ndarray:
    a = art_
    layer = a.opaque(a.ramp([(0.0, BRICK["dark"]), (CEILING, BRICK["dark"]), (0.48, BRICK["body"]), (FLOOR, mix(BRICK["body"], BRICK["dark"], 0.35)), (1.0, BRICK["dark"])]))
    # Brick, in running bond, with some bricks lighter.
    joints, joint_pen = a.drawing()
    faces, face_pen = a.drawing()
    rng = a.rand("bricks")
    h, w = 0.0092, 0.0250
    row = 0
    v = CEILING - 0.02
    while v < FLOOR:
        joint_pen.rect(0.0, v - 0.0005, 1.0, v + 0.0005)
        u = -w * 0.5 * (row % 2)
        while u < 1.0:
            joint_pen.rect(u - 0.0005, v, u + 0.0005, v + h)
            if rng.random() < 0.20:
                face_pen.rect(u + 0.001, v + 0.001, u + w - 0.001, v + h - 0.001, value=rng.randint(60, 190))
            u += w
        v += h
        row += 1
    a.light(layer, a.mask_of(faces), BRICK["light"], 0.45)
    a.shade(layer, a.mask_of(joints), 0.42)
    # A door to the loading dock: ribs of steel, and a wedge of night light.
    dock, dock_pen = a.drawing()
    dock_pen.rect(0.66, 0.455, 0.80, FLOOR)
    door = a.mask_of(dock)
    a.put(layer, door, mix(BRICK["teal"], BRICK["dark"], 0.55))
    a.shade(layer, door * (np.sin(a.v * math.tau * 170.0) > 0.4), 0.30)
    a.shade(layer, a.rim(door, 0.0, -0.004, 0.8) * door, 0.5)
    a.light(layer, a.band(FLOOR - 0.002, 0.003, 1.0) * door, SHOW["cyan"], 0.55)
    # Pipes and a duct along the top.
    pipes, pipe_pen = a.drawing()
    for v, r in ((0.392, 0.0040), (0.404, 0.0024), (0.412, 0.0024)):
        pipe_pen.rect(0.0, v - r, 1.0, v + r)
    for k in range(9):
        pipe_pen.rect(0.05 + k * 0.115, 0.385, 0.054 + k * 0.115, 0.416)
    for u in (0.31, 0.90):
        pipe_pen.rect(u - 0.0024, 0.412, u + 0.0024, FLOOR)
    pm = a.mask_of(pipes)
    a.shade(layer, a.shift(pm, 0.002, 0.004), 0.45)
    a.put(layer, pm, scale(BRICK["pipe"], 0.62))
    a.light(layer, a.rim(pm, 0.0, 0.0014, 0.3) * pm, BRICK["warm"], 0.45)
    _floor(a, layer, (48, 40, 52), BRICK["warm"], 0.22)
    # Caged lamps on the wall.
    for u in (0.16, 0.45, 0.60, 0.86):
        a.light(layer, a.spot(u, 0.468, 0.085, 1.7, squash=0.8), BRICK["warm"], 0.42)
    lamps(a, layer, [(u, 0.446, 0.0034) for u in (0.16, 0.45, 0.60, 0.86)], BRICK["warm"], halo=2.4, strength=0.8)
    a.grain(layer, "backstage")
    return layer


def boss_backstage_things(art_: Art) -> np.ndarray:
    a = art_
    foot = FLOOR + 0.006
    layer = a.blank()

    def lay(draw, top, bottom, v0: float) -> np.ndarray:
        image, pen = a.drawing()
        draw(pen)
        mask = a.mask_of(image)
        a.put(layer, mask, a.ramp([(0.0, top), (v0, top), (foot, bottom), (1.0, bottom)]))
        a.light(layer, a.rim(mask, 0.0, 0.0016, 0.3) * mask, BRICK["warm"], 0.45)
        return mask

    # Make-up tables: a mirror ringed with bulbs over each.
    for u in (0.10, 0.215, 0.849):
        lay(lambda pen: (pen.rect(u - 0.042, 0.566, u + 0.042, 0.572), pen.rect(u - 0.038, 0.572, u - 0.034, foot), pen.rect(u + 0.034, 0.572, u + 0.038, foot),
                         pen.rect(u + 0.004, 0.572, u + 0.034, 0.584)), (112, 78, 70), (52, 34, 40), 0.566)
        lay(lambda pen: pen.rect(u - 0.031, 0.503, u + 0.031, 0.562), (92, 62, 60), (62, 40, 46), 0.503)
        glass, glass_pen = a.drawing()
        glass_pen.rect(u - 0.024, 0.510, u + 0.024, 0.557)
        a.put(layer, a.mask_of(glass), a.ramp([(0.0, (120, 128, 150)), (0.51, (126, 134, 156)), (0.557, (66, 62, 92)), (1.0, (66, 62, 92))]))
        shine, shine_pen = a.drawing()
        shine_pen.poly([(u - 0.012, 0.510), (u - 0.004, 0.510), (u - 0.016, 0.557), (u - 0.024, 0.557), (u - 0.024, 0.556)])
        a.light(layer, a.mask_of(shine), SHOW["spot"], 0.22)
        bulbs = [(u + s * 0.0275, 0.511 + i * 0.0115, 0.0021) for s in (-1, 1) for i in range(5)] + [(u + (i - 1.5) * 0.013, 0.5065, 0.0021) for i in range(4)]
        lamps(a, layer, bulbs, BRICK["warm"], halo=2.2, strength=0.75)
        # A stool.
        lay(lambda pen: (pen.ellipse(u - 0.012, 0.585, 0.011, 0.0036), pen.rect(u - 0.0132, 0.585, u - 0.0108, foot), pen.rect(u - 0.021, foot - 0.002, u - 0.003, foot)), (150, 50, 84), (54, 34, 48), 0.580)
    # A rail of stage clothes.
    lay(lambda pen: (pen.rect(0.345, 0.500, 0.465, 0.503), pen.rect(0.347, 0.500, 0.350, foot), pen.rect(0.460, 0.500, 0.463, foot), pen.rect(0.338, foot - 0.003, 0.358, foot), pen.rect(0.452, foot - 0.003, 0.472, foot)),
        (150, 142, 160), (84, 76, 94), 0.50)
    rng = a.rand("clothes")
    colours = ((152, 38, 96), (46, 112, 134), (190, 150, 74), (70, 44, 104), (170, 60, 54), (40, 36, 54))
    for k in range(11):
        u = 0.358 + k * 0.0092
        long = rng.uniform(0.565, 0.590)
        lay(lambda pen: pen.poly([(u - 0.0016, 0.504), (u + 0.0016, 0.504), (u + 0.0050, 0.512), (u + rng.uniform(0.005, 0.0075), long), (u - 0.0055, long), (u - 0.0050, 0.512)]),
            colours[k % 6], scale(colours[k % 6], 0.5), 0.505)
    # Road cases in a stack: dark sides, steel edges, and corners that shine.
    for u0, u1, v0, v1 in ((0.525, 0.605, 0.563, foot), (0.535, 0.588, 0.530, 0.562), (0.612, 0.652, 0.575, foot), (0.900, 0.975, 0.556, foot), (0.912, 0.952, 0.527, 0.555)):
        lay(lambda pen: pen.rect(u0, v0, u1, v1), (58, 50, 74), (28, 24, 38), v0)
        edges, edge_pen = a.drawing()
        for b0, b1, c0, c1 in ((u0, u1, v0, v0 + 0.0018), (u0, u1, v1 - 0.0018, v1), (u0, u0 + 0.0018, v0, v1), (u1 - 0.0018, u1, v0, v1), (u0, u1, v0 + (v1 - v0) * 0.36, v0 + (v1 - v0) * 0.36 + 0.0010)):
            edge_pen.rect(b0, c0, b1, c1)
        a.put(layer, a.mask_of(edges), (150, 144, 164), 0.8)
        corners, corner_pen = a.drawing()
        for cu in (u0 + 0.002, u1 - 0.002):
            for cv in (v0 + 0.002, v1 - 0.002):
                corner_pen.ellipse(cu, cv, 0.0032)
        corner_pen.rect((u0 + u1) / 2 - 0.0030, v0 + (v1 - v0) * 0.30, (u0 + u1) / 2 + 0.0030, v0 + (v1 - v0) * 0.46)
        a.put(layer, a.mask_of(corners), (206, 200, 214), 0.9)
    haze(a, layer, BRICK["body"], 0.10)
    return layer


#: How far down the walls go, so that their floor meets the room's floor.
DROP = 0.085


def _lowered(draw):
    """``draw`` with its picture ``DROP`` lower; its top row goes on up."""
    def lowered(art_: Art) -> np.ndarray:
        layer = draw(art_)
        rows = int(DROP * art_.n)
        return np.concatenate([np.repeat(layer[:1], rows, axis=0), layer[:-rows]])
    return lowered


CARDS = {
    "boss_foyer_wall": ("far_backplate", _lowered(boss_foyer_wall)),
    "boss_foyer_columns": ("near_background", _lowered(boss_foyer_columns)),
    "boss_backstage_wall": ("far_backplate", _lowered(boss_backstage_wall)),
    "boss_backstage_things": ("near_background", _lowered(boss_backstage_things)),
}
