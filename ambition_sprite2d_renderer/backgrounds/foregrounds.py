"""The foreground of a scene: a few drawn things between the eye and the play.

The game draws this layer in front of the play, on a panel 2.2 views wide
that moves a little more than the room does when the camera goes along the
room. It follows the height of the camera only a little: a 16:9 view shows
`v` 0.372 to 0.628 of the panel (`REST_TOP`, `REST_BOTTOM`) at the middle of
its room, and no more than 0.04 lower at the floor of a tall room or higher
at its roof. So a thing that hangs from above is seen at the top of each view.

What is here must not hide the play:

- Each thing ends in the top quarter of the view at rest, or in the bottom
  quarter. The rest of the view is empty.
- Most hang from above: a thing that stands from below covers the floor.
- There are few of them, and each is a thing the place would hang there.
- Each is drawn as the rest of the game is: an ink line and flat colours.

Few scenes have one. A scene with no entry in `FOREGROUNDS` has none, and
`draw` publishes an empty picture for it. Each scene had a dark blurred
silhouette (chains, cables, tufts of grass); it read as dirt on the view, and
Jon let them go (2026-12-25).

The scenes of Mary-O have none: a string of stars went over the blocks and the
coins of a room that has play at each height of the view (Jon, 2026-10-11).
"""

from __future__ import annotations

import math
from typing import Callable

import numpy as np

from .artkit import Art, scale
from .fantasy_landscape import LandscapeBrush
from .forest_grove import foreground as _forest
from .noodly import foreground as _noodly
from .skybridge_landscape import foreground as _skybridge

SIZE = 1024

REST_TOP = 0.372
REST_BOTTOM = 0.628


def _layer(brush: LandscapeBrush) -> np.ndarray:
    pixels = np.asarray(brush.image, dtype=np.float32).copy()
    pixels[:, :, 3] /= 255.0
    return pixels


def _hub(art: Art) -> np.ndarray:
    """Three swags of cable with lamp bulbs, as over a street market."""
    brush = LandscapeBrush(art)
    ink, cable, cap = (24, 26, 40), (62, 66, 88), (92, 98, 122)
    glass, core, lit = (255, 196, 96), (255, 232, 168), (255, 250, 226)
    for a, b, sag in ((-0.08, 0.36, 0.036), (0.36, 0.71, 0.028), (0.71, 1.10, 0.034)):
        def at(t: float) -> tuple[float, float]:
            return a + (b - a) * t, 0.374 + sag * 4.0 * t * (1.0 - t)
        points = [at(i / 60.0) for i in range(61)]
        brush.line(points, 0.0030, ink)
        brush.line(points, 0.0014, cable)
        for k in range(1, 9):
            u, v = at(k / 9.0)
            brush.polygon([(u - 0.0032, v - 0.001), (u + 0.0032, v - 0.001), (u + 0.0038, v + 0.0076), (u - 0.0038, v + 0.0076)], ink)
            brush.polygon([(u - 0.0020, v), (u + 0.0020, v), (u + 0.0026, v + 0.0066), (u - 0.0026, v + 0.0066)], cap)
            brush.ellipse(u, v + 0.0130, 0.0066, 0.0074, ink)
            brush.ellipse(u, v + 0.0130, 0.0054, 0.0062, glass)
            brush.ellipse(u, v + 0.0138, 0.0034, 0.0040, core)
            brush.ellipse(u - 0.0020, v + 0.0104, 0.0012, 0.0017, lit)
    return _layer(brush)


def _frond(brush: LandscapeBrush, root, ctrl, tip, colours) -> None:
    """One leaf of a palm: leaflets along a bent rib, ink under two greens."""
    ink, dark, light = colours

    def at(t: float) -> tuple[float, float]:
        return tuple((1 - t) ** 2 * p + 2 * (1 - t) * t * q + t * t * r for p, q, r in zip(root, ctrl, tip))

    leaflets = []
    for i in range(2, 14):
        t = i / 14.0
        (x, y), (nx, ny) = at(t), at(min(1.0, t + 0.04))
        along = math.atan2(ny - y, nx - x)
        length = 0.046 * math.sin(math.pi * min(1.0, t * 0.82 + 0.16))
        for side in (-1, 1):
            # Leaflets hang: each one bends toward the ground.
            angle = along + side * 0.80
            ex, ey = x + math.cos(angle) * length, y + math.sin(angle) * length + length * 0.35
            wx, wy = math.cos(along) * 0.0030, math.sin(along) * 0.0030
            leaflets.append(((x - wx, y - wy), (x + wx, y + wy), (ex, ey), side))
    for a, b, end, _ in leaflets:
        brush.line([a, end, b], 0.0026, ink)
    for a, b, end, side in leaflets:
        brush.polygon([a, b, end], light if side < 0 else dark)
    rib = [at(i / 24.0) for i in range(25)]
    brush.line(rib, 0.0042, ink)
    brush.line(rib, 0.0020, scale(light, 1.18))


def _cove(art: Art) -> np.ndarray:
    """The leaves of palms that stand over the view."""
    brush = LandscapeBrush(art)
    colours = ((14, 38, 42), (30, 104, 84), (62, 150, 96))
    for u, turn in ((0.10, 1), (0.40, -1), (0.72, 1), (0.95, -1)):
        root = (u, 0.335)
        for reach, drop, bend in ((0.105, 0.052, 0.000), (0.074, 0.074, 0.012), (-0.070, 0.058, 0.004)):
            tip = (u + turn * reach, 0.335 + drop)
            ctrl = (u + turn * reach * 0.62, 0.335 + bend)
            _frond(brush, root, ctrl, tip, colours)
    return _layer(brush)


FOREGROUNDS: dict[str, Callable[[Art], np.ndarray]] = {
    "hub": _hub,
    "cove": _cove,
    "noodly": _noodly,
    "forest": _forest,
    "skybridge": _skybridge,
}


def render(theme_key: str, size: int | None = None, *, output_size: int | None = None):
    """The published picture of the foreground of a scene, or `None` for a
    scene that has none."""
    draw = FOREGROUNDS.get(theme_key)
    if draw is None:
        return None
    art = Art(size or SIZE, theme_key, "foreground")
    return art.publish(draw(art), blur=0.5 * art.size / SIZE, output_size=output_size)
