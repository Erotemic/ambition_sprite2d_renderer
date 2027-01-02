"""Paint exposed cuts for earth banks and old masonry."""

from functools import partial

import numpy as np

from . import ornaments, skins


def earth(skin):
    tile = skins.Tile((22, 192), False, True, skin.key, "side_trim")
    x = tile.x
    edge = 7.9 + 8.0 * (tile.noise(1, 9)[:, :1] - 0.5) + 3.0 * (tile.noise(1, 31)[:, :1] - 0.5)
    face = (x >= edge) * np.clip((23 - x) / 7, 0, 1)
    tile.put(face, skins._mix(skin.base, skin.dark, 0.27))
    tile.tone((tile.noise(7, 29) - 0.5) * 0.24)
    tile.put(face * (x < edge + 1.0), skin.dark, 0.86)
    tile.put(face * (x >= edge + 1.0) * (x < edge + 2.4), skin.light, 0.58)

    for index in range(14):
        cy = (index + tile.rng.uniform(0.0, 1.0)) * tile.h / 14
        tip = float(edge[int(cy * skins.K), 0])
        inside = tile.rng.uniform(14.0, 21.0)
        height = tile.rng.uniform(3.0, 9.0)
        points = [(tip - 1.8, cy + height * 0.3), (tip + 1.1, cy - height * 0.5),
                  (inside - 2, cy - height * 0.32), (inside, cy + height * 0.28),
                  (tip + 3, cy + height * 0.66)]
        tile.put(tile.mask(lambda p, dx, dy: skins._poly(p, dx, dy, points)), skin.dark)
        tile.put(tile.mask(lambda p, dx, dy: skins._poly(p, dx, dy, points[:3] + [points[-1]])),
                 skin.base)
        tile.put(tile.mask(lambda p, dx, dy: skins._line(p, dx, dy, points[:3], 0.66)),
                 skin.light, 0.72)

    root = [(9, 12), (7, 34), (9, 51), (6, 65), (6.5, 82)]
    root_fork = [(8, 48), (11, 58), (14, 62)]
    moss = skins._mix(skin.cap_colour, skin.dark, 0.38)
    for dy0 in (0, 96):
        for path, width in ((root, 1.7), (root_fork, 0.9)):
            path = [(px, py + dy0) for px, py in path]
            tile.put(tile.mask(lambda p, dx, dy: skins._line(p, dx, dy, path, width + 0.8)), skin.dark)
            tile.put(tile.mask(lambda p, dx, dy: skins._line(p, dx, dy, path, width)), moss)
    return tile.publish()


def masonry(skin):
    tile = skins.Tile((22, 192), False, True, skin.key, "side_trim")
    x = tile.x
    for top, bottom, lip in ((0, 25, 9), (25, 56, 6), (56, 80, 8), (80, 113, 5),
                             (113, 135, 10), (135, 164, 7), (164, 192, 9)):
        points = [(lip + 2, top), (21, top + 0.6), (22, bottom - 1),
                  (lip + 1, bottom - 1), (lip, bottom - 4), (lip - 0.8, top + 5)]
        slab = tile.mask(lambda p, dx, dy: skins._poly(p, dx, dy, points))
        colour = skins._mix(skin.base, skin.light, tile.rng.uniform(0.08, 0.32))
        tile.put(slab * np.clip((23 - x) / 7, 0, 1), colour)
        tile.put(slab * (x <= lip + 1), skin.dark)
        tile.put(slab * (x > lip + 1) * (x < lip + 2.8), skin.light, 0.55)
        tile.put(tile.mask(lambda p, dx, dy: skins._line(
            p, dx, dy, [(lip, top + 5), (lip + 2, top + 1), (18, top + 1)], 0.9)),
            skin.light, 0.75)
        tile.put(tile.mask(lambda p, dx, dy: skins._line(
            p, dx, dy, [(lip + 2, bottom - 2), (15, bottom - 2), (19, bottom - 3)], 1.25)),
            skin.dark, 0.8)
    tile.tone((tile.noise(6, 32) - 0.5) * 0.20)
    return tile.publish()


def corner(skin, variant):
    """The top corner of the block is at (11, 8)."""
    tile = skins.Tile((64, 52), False, False, skin.key, "ledge_end", variant)

    def face(points, colour):
        tile.put(tile.mask(lambda p, x, y: skins._poly(p, x, y, points)), colour)

    def stroke(points, width, colour):
        tile.put(tile.mask(lambda p, x, y: skins._line(p, x, y, points, width)), colour)

    if skin.material == "earth":
        # Roots divide below the stones. The grass follows the top of the bank.
        for index in range(4):
            x = 10 + index * 9
            y = tile.rng.randint(24, 46)
            bend = tile.rng.randint(-6, 5)
            root = [(x + bend * np.sin(t * 4.0), 12 + t * (y - 12)) for t in np.linspace(0, 1, 13)]
            stroke(root, 2, skin.dark)
            stroke(root[:8], 0.7, skin.light)
            stroke([root[4], (x + 5, 16 + (y - 12) * 0.4), (x + 7, y - 3)], 1, skin.dark)
        for index in range(5):
            x = 6 + index * 10
            y = tile.rng.randint(16, 25)
            stone = [(x, 10), (x + 13, 10), (x + 10, y - 2), (x + 5, y), (x, y - 5)]
            face(stone, skin.dark)
            face([(x, 10), (x + 11, 10), (x + 7, y - 4), (x + 2, y - 5)], skin.base)
            stroke([(x, y - 6), (x + 2, 12), (x + 9, 12)], 1.1, skin.light)
        for x in range(5, 58, 3):
            y = tile.rng.randint(10, 18)
            face([(x - 2, y), (x, 8), (x - 1, tile.rng.randint(2, 7)), (x + 4, 8),
                  (x + 3, y - 2)], skin.cap_colour)
            if tile.rng.random() < 0.45:
                stroke([(x, y - 3), (x + 2, 7)], 1, skins._mix(skin.cap_colour, skin.accent, 0.55))
            if tile.rng.random() < 0.22:
                stroke([(x + 1, 7), (x + 3, tile.rng.randint(3, 6))], 1, skin.accent)
    else:
        # A stepped stone bracket with a bronze pin.
        length = (40, 51, 32)[variant]
        for i, (left, right, y, height) in enumerate([
            (11, 21, 29, 12), (9, 29, 19, 13), (6, length, 12, 10), (5, length + 6, 7, 7),
        ]):
            bottom = y + height
            face([(left, y), (right, y), (right, bottom - 3), (right - 5, bottom),
                  (left + 3, bottom), (left, bottom - 2)], skin.dark)
            face([(left + 1, y), (right - 1, y), (right - 4, bottom - 4),
                  (left + 2, bottom - 3)], skin.base)
            stroke([(left + 1, bottom - 4), (left + 1, y + 1), (right - 2, y + 1)],
                   1.3, skin.light if i != 3 else skin.accent)
        face([(12, 20), (18, 14), (24, 20), (18, 27)], skin.dark)
        face([(14, 20), (18, 16), (22, 20), (18, 24)], skin.accent)
        stroke([(14, 20), (18, 16), (22, 20)], 1, (246, 220, 156))
    tile.tone((tile.noise(22, 20) - 0.5) * 0.14)
    return tile


def ends(skin):
    return ornaments.strip([corner(skin, variant) for variant in range(3)])


PAINTERS = {
    (skin.key, "side_trim"): partial(earth if skin.material == "earth" else masonry, skin)
    for skin in skins.SKINS
    if skin.key in {"hobford", "hobford_woods", "barrow_vault"}
}

PAINTERS.update({
    (skin.key, "ledge_end"): partial(ends, skin)
    for skin in skins.SKINS
    if (skin.key, "side_trim") in PAINTERS
})
