"""Recessed burial arcades behind the Barrows' playable masonry.

The reliefs and tomb recesses are distant architecture, not usable doors or
pickups. Keep their light below the foreground terrain's walkable edges.
"""
from math import cos, pi, sin

import numpy as np

from .artkit import Art


# (centre, spring line, outer half-width, rise, foot of the arcade)
BAYS = ((0.16, 0.48, 0.152, 0.210, 0.86),
        (0.50, 0.46, 0.160, 0.220, 0.86),
        (0.84, 0.48, 0.152, 0.210, 0.86))


def arch(cx, base, rx, rise, floor):
    curve = [(cx + rx * cos(pi * i / 32), base - rise * sin(pi * i / 32))
             for i in range(33)]
    return [(cx + rx, floor), *curve, (cx - rx, floor)]


def _mask(art, draw):
    image, pen = art.drawing()
    draw(pen)
    return art.mask_of(image)


def _masonry(art, layer, clip, *, tag, width, height, dark, face, light, alpha):
    """Staggered, worn ashlar; batch faces and bevels into a few masks."""
    rng = art.rand(tag)
    faces = []
    for row in range(-1, int(1 / height) + 2):
        y = row * height
        # Shift joints independently between courses, not within a course.
        offset = (row % 2) * width * 0.5 + rng.uniform(-0.012, 0.012)
        for col in range(-1, int(1 / width) + 2):
            x = col * width + offset
            x0, x1 = x + 0.0015, x + width - 0.0015
            y0, y1 = y + 0.0015, y + height - 0.0015
            cut = rng.uniform(0.0014, 0.0046)
            poly = [(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut),
                    (x1, y1 - cut), (x1 - cut, y1), (x0 + cut, y1),
                    (x0, y1 - cut), (x0, y0 + cut)]
            faces.append((poly, rng.randrange(3)))
    art.put(layer, clip, dark, alpha)
    for k, colour in enumerate((tuple(v - 4 for v in face), face,
                                tuple(v + 4 for v in face))):
        m = _mask(art, lambda p: [p.poly(poly) for poly, i in faces if i == k])
        art.put(layer, m * clip, colour, alpha)
    top = _mask(art, lambda p: [p.line(poly[7:] + poly[:2], 0.0015) for poly, _ in faces])
    art.put(layer, top * clip, light, alpha * 0.64)
    foot = _mask(art, lambda p: [p.line(poly[2:6], 0.0021) for poly, _ in faces])
    art.put(layer, foot * clip, dark, alpha * 0.67)


def _voussoirs():
    """Wedge-shaped arch stones and staggered jamb blocks."""
    stones = []
    for cx, base, rx, rise, floor in BAYS:
        band = 0.029
        count = 13
        for i in range(count):
            # Leave a mortar joint between adjacent wedges.
            a = pi * i / count + 0.010
            b = pi * (i + 1) / count - 0.010
            outer = [(cx + rx * cos(t), base - rise * sin(t))
                     for t in (a, (a + b) / 2, b)]
            inner = [(cx + (rx - band) * cos(t), base - (rise - band) * sin(t))
                     for t in (b, (a + b) / 2, a)]
            stones.append((outer + inner, 2 if i == count // 2 else (i % 3)))
        for side in (-1, 1):
            left, right = sorted((cx + side * rx, cx + side * (rx - band)))
            for j in range(6):
                y0 = base + j * (floor - base) / 6 + 0.0012
                y1 = base + (j + 1) * (floor - base) / 6 - 0.0012
                stones.append(([(left, y0), (right, y0), (right, y1), (left, y1)], j % 3))
    return stones


def _reliefs(art, layer):
    """Carved funerary stelae, integrated into the rear walls of each bay."""
    panels = []
    motifs = []
    for i, (cx, base, _, _, _) in enumerate(BAYS):
        # The rear wall is offset to give the recess a visible reveal.
        x, y = cx + 0.017, base + 0.072
        panels.append(arch(x, y - 0.037, 0.043, 0.049, y + 0.079))
        # Shallow carving of a cloaked figure, clasped hands, and a circlet.
        # The central bay's crown is only a carved motif, not an item.
        head = [(x + 0.011 * cos(t * pi / 8), y - 0.022 + 0.014 * sin(t * pi / 8))
                for t in range(16)]
        body = [(x - 0.011, y - 0.006), (x - 0.022, y + 0.009),
                (x - 0.026, y + 0.060), (x + 0.025, y + 0.060),
                (x + 0.020, y + 0.011), (x + 0.010, y - 0.006)]
        motifs.extend((head, body))
        if i == 1:
            motifs.append([(x - 0.016, y - 0.031), (x - 0.016, y - 0.044),
                           (x - 0.006, y - 0.037), (x, y - 0.050),
                           (x + 0.006, y - 0.037), (x + 0.016, y - 0.044),
                           (x + 0.016, y - 0.031)])
    panel = _mask(art, lambda p: [p.poly(poly) for poly in panels])
    art.put(layer, panel, (43, 40, 35), 0.95)
    art.put(layer, art.rim(panel, -0.002, -0.002), (88, 78, 60), 0.68)
    art.put(layer, art.rim(panel, 0.002, 0.002), (23, 25, 24), 0.8)
    relief = _mask(art, lambda p: [p.poly(poly) for poly in motifs])
    art.put(layer, relief, (70, 62, 48), 0.82)
    art.put(layer, art.rim(relief, 0.0017, 0.0017), (104, 88, 65), 0.55)
    art.put(layer, art.rim(relief, -0.0017, -0.0017), (34, 33, 29), 0.75)
    def folds(p):
        for cx, base, _, _, _ in BAYS:
            x, y = cx + 0.017, base + 0.072
            p.line([(x - 0.013, y + 0.012), (x, y + 0.027), (x + 0.013, y + 0.012)], 0.0024)
            for dx in (-0.013, 0, 0.013):
                p.line([(x + dx * 0.45, y + 0.030), (x + dx, y + 0.055)], 0.0017)
            p.line([(x - 0.006, y - 0.022), (x + 0.006, y - 0.022)], 0.0015)
    art.put(layer, _mask(art, folds) * relief, (36, 34, 29), 0.65)


def barrow_vault(layer_key: str, art: Art):
    if layer_key == "sky":
        layer = art.opaque(art.ramp([
            (0.0, (19, 23, 26)), (0.30, (42, 42, 39)),
            (0.70, (61, 54, 45)), (1.0, (26, 30, 30)),
        ]))
        grain = art.noise("old limestone", cells=13, octaves=4, stretch=1.6)
        layer[..., :3] *= (0.90 + 0.20 * grain[..., None])
        art.grain(layer, "weathered ashlar", 1.8)
        return layer

    layer = art.blank()
    if layer_key == "far_backplate":
        outside = _mask(art, lambda p: [p.poly(arch(*bay)) for bay in BAYS])
        inside = _mask(art, lambda p: [p.poly(arch(cx, base, rx - 0.029, rise - 0.029, floor))
                                      for cx, base, rx, rise, floor in BAYS])
        rear = _mask(art, lambda p: [p.poly(arch(cx + 0.017, base + 0.019, rx - 0.059,
                                                rise - 0.055, floor - 0.035))
                                    for cx, base, rx, rise, floor in BAYS]) * inside
        wall = (1 - outside) * np.clip((art.v - 0.09) / 0.12, 0, 1)
        _masonry(art, layer, wall, tag="arcade wall", width=0.102, height=0.064,
                 dark=(34, 35, 32), face=(59, 55, 47), light=(78, 69, 55), alpha=0.64)
        # Recesses have a dark reveal and a second, smaller rear wall.
        art.put(layer, outside, (31, 31, 28), 0.88)
        art.put(layer, inside, (25, 28, 29), 0.96)
        _masonry(art, layer, rear, tag="recess wall", width=0.067, height=0.045,
                 dark=(25, 28, 28), face=(42, 44, 41), light=(59, 57, 49), alpha=0.9)
        _reliefs(art, layer)
        stones = _voussoirs()
        for i, colour in enumerate(((79, 71, 57), (86, 77, 61), (95, 83, 65))):
            m = _mask(art, lambda p: [p.poly(poly) for poly, k in stones if k == i])
            art.put(layer, m, colour, 0.92)
        edges = _mask(art, lambda p: [p.line(poly[:3], 0.0017) for poly, _ in stones])
        art.put(layer, edges, (125, 108, 81), 0.45)
        art.put(layer, art.rim(inside, 0.004, 0.003), (21, 24, 24), 0.72)
        # A few restrained relief bands in the piers, not another play layer.
        bands = _mask(art, lambda p: [p.rect(x - 0.022, y, x + 0.022, y + 0.008)
                                      for x in (0.33, 0.67) for y in (0.395, 0.414, 0.755)])
        art.put(layer, bands * wall, (90, 79, 60), 0.55)
        for cx, _, _, _, _ in BAYS:
            art.light(layer, art.spot(cx - 0.055, 0.48, 0.24, 2.0), (133, 95, 54), 0.12)
        mottling = art.noise("stone wear", cells=17, octaves=3, stretch=1.4)
        layer[..., :3] *= 0.94 + 0.12 * mottling[..., None]
        art.grain(layer, "stone pores", 1.4)
    elif layer_key == "near_background":
        # The base courses and plinths are deeper than the front terrain.
        ledge = _mask(art, lambda p: p.rect(0, 0.836, 1, 0.924))
        _masonry(art, layer, ledge, tag="plinth", width=0.15, height=0.042,
                 dark=(32, 32, 29), face=(53, 48, 40), light=(80, 68, 50), alpha=0.76)
        rim = _mask(art, lambda p: (p.line([(0, 0.837), (1, 0.837)], 0.004),
                                    p.line([(0, 0.878), (1, 0.878)], 0.003)))
        art.put(layer, rim, (102, 84, 62), 0.38)
    elif layer_key == "foreground_atmosphere":
        # A light dusty haze only; authored room lights are still dynamic.
        art.put(layer, art.spot(0.38, 0.77, 0.36, 2.0), (105, 82, 58), 0.065)
    return layer
