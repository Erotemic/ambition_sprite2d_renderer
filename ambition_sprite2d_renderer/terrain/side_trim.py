"""Paint exposed cuts for earth banks and old masonry."""

from functools import partial

import numpy as np

from . import skins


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


PAINTERS = {
    (skin.key, "side_trim"): partial(earth if skin.material == "earth" else masonry, skin)
    for skin in skins.SKINS
    if skin.key in {"hobford", "hobford_woods", "barrow_vault"}
}
