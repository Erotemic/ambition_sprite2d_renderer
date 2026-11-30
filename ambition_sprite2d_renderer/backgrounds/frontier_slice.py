"""The scenes of the Frontier's first slice, west of Dry Dock (Ambition's
`docs/planning/game/techno-western-frontier-first-slice.md`).

`frontier_siding`: Halfway Siding on the rim of the gulch, mid-morning. A
pale blue sky going to dust at the horizon, the ringed planet low in it; the
far rim of the gulch in red and buff bands, buttes beyond it; nearer, the
backs of a few houses, a windmill and a line of telegraph poles. The trestle
itself is in the play plane (its own room's art), so it is not here.

`frontier_rails`: the floor of the gulch seen from a train at speed. The
rooms of the freight scroll it (`sky_scroll`), each layer at its own rate
and wrapped every two panels (every other one mirrored), so nothing on it is
writing and its two edges need not match. Walls of banded rock close in on
both sides, a strip of sky above; nearer, boulders and telegraph poles.

`frontier_works`: Clinker Flats, the smelter town down the line, at noon
under its own smoke. Stacks and furnace houses on a terrace, slag heaps with
a glowing pour down one, cranes; nearer, tin shacks and a water tank.

Nothing on a backdrop is writing (the game draws some backdrops mirrored).
"""

from __future__ import annotations

import numpy as np

from .artkit import Art, Pen, mix, scale, smoothstep
from .frontier import FRONTIER, _flare, _mesa, _pole, _sky, _strata, _water_tower
from .parts import HORIZON, fog, haze, solid

SIDING = dict(
    FRONTIER,
    top=(46, 92, 150),
    high=(110, 156, 196),
    mid=(196, 186, 168),
    low=(232, 206, 168),
    haze=(236, 214, 186),
    mesa=(170, 104, 74),
    mesa_light=(220, 168, 120),
    mesa_dark=(108, 64, 50),
)

RAILS = dict(
    FRONTIER,
    top=(70, 110, 160),
    high=(140, 170, 196),
    mid=(220, 190, 150),
    low=(236, 200, 150),
    haze=(226, 190, 150),
    rock=(150, 82, 56),
    rock_light=(206, 136, 92),
    rock_dark=(86, 44, 34),
)

WORKS = dict(
    FRONTIER,
    top=(66, 70, 92),
    high=(122, 112, 118),
    mid=(176, 140, 116),
    low=(206, 160, 118),
    haze=(170, 140, 120),
    smoke=(92, 84, 84),
    slag=(64, 56, 58),
    slag_light=(118, 100, 96),
    glow=(255, 140, 50),
    iron=(70, 64, 66),
    iron_light=(140, 124, 116),
    tin=(128, 120, 112),
)


# ---------------------------------------------------------------------------
# Halfway Siding
# ---------------------------------------------------------------------------


def _buttes(pen: Pen, rng, u0: float, u1: float, base: float, h0: float, h1: float) -> None:
    """Far mesas and buttes: a flat cap rock, sheer cliffs down most of the
    height, then a straight talus slope out to the foot, which runs under the
    far rim. Mostly broad mesas, now and then a narrow butte."""
    u = u0 + rng.uniform(0.0, 0.05)
    while u < u1:
        w = rng.uniform(0.03, 0.06) if rng.random() < 0.3 else rng.uniform(0.1, 0.24)
        top = base - rng.uniform(h0, h1) * (0.75 if w < 0.07 else 1.0)
        cliff = top + (base - top) * 0.72
        talus = (base - top) * 0.4
        pen.poly([(u - talus, base + 0.04), (u - 0.004, cliff), (u, top), (u + w, top), (u + w + 0.004, cliff),
                  (u + w + talus, base + 0.04)])
        u += w + talus + rng.uniform(0.05, 0.2)


def _windmill(pen: Pen, u: float, base: float, h: float) -> None:
    """A stock windmill: a lattice tower, its wheel of vanes and its tail."""
    w = h * 0.22
    pen.line([(u - w * 0.5, base), (u - w * 0.1, base - h)], h * 0.018)
    pen.line([(u + w * 0.5, base), (u + w * 0.1, base - h)], h * 0.018)
    for k in range(4):
        y = base - h * (k + 1) / 5.0
        f = 1.0 - (k + 1) / 5.0
        pen.line([(u - w * 0.5 * f - w * 0.1, y), (u + w * 0.5 * f + w * 0.1, y)], h * 0.01)
    cu, cv = u, base - h - h * 0.02
    for k in range(12):
        a = k * np.pi / 6.0
        pen.line([(cu, cv), (cu + np.cos(a) * h * 0.16, cv + np.sin(a) * h * 0.16)], h * 0.012)
    pen.ring(cu, cv, h * 0.15, h * 0.012)
    pen.poly([(cu, cv - h * 0.01), (cu + h * 0.22, cv - h * 0.04), (cu + h * 0.22, cv + h * 0.03), (cu, cv + h * 0.01)])


def _houses(pen: Pen, wins: Pen, rng, u0: float, u1: float, foot: float) -> None:
    """The backs of a few houses with pitched tin roofs and stovepipes, spread
    out, with yard between them."""
    u = u0
    while u < u1:
        w = rng.uniform(0.06, 0.1)
        h = rng.uniform(0.06, 0.1)
        top = foot - h
        pen.rect(u, top, u + w, foot + 0.2)
        pen.poly([(u - w * 0.06, top), (u + w * 1.06, top), (u + w * 0.5, top - w * 0.32)])
        pen.rect(u + w * 0.75, top - w * 0.38, u + w * 0.8, top - w * 0.1)
        if rng.random() < 0.7:
            wins.rect(u + w * 0.3, top + h * 0.3, u + w * 0.45, top + h * 0.6)
        u += w + rng.uniform(0.05, 0.16)


def frontier_siding(layer_key: str, art: Art) -> np.ndarray:
    from . import frontier_landscape

    p = SIDING
    if layer_key == "sky":
        layer = _sky(art, p, (0.78, HORIZON - 0.22), planet=False)
        frontier_landscape.ringed_planet(art, layer, p, siding=True)
        frontier_landscape.mesas(art, layer, p, siding=True)
        art.tint(layer, fog(art, "far haze", HORIZON - 0.01, 0.05), p["haze"], 0.35)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        return frontier_landscape.gulch(art, p)
    if layer_key == "near_background":
        return frontier_landscape.settlement(art, p, siding=True)
    layer = art.blank()
    art.put(layer, fog(art, "rim dust", 0.76, 0.08, cells=3.0), p["dust"], 0.2)
    return layer


# ---------------------------------------------------------------------------
# The gulch at speed
# ---------------------------------------------------------------------------


def frontier_rails(layer_key: str, art: Art) -> np.ndarray:
    from .frontier_railway import paint

    return paint(layer_key, art, RAILS)


# ---------------------------------------------------------------------------
# Clinker Flats
# ---------------------------------------------------------------------------


def frontier_works(layer_key: str, art: Art) -> np.ndarray:
    from .frontier_smelter import paint

    return paint(layer_key, art, WORKS)


# ---------------------------------------------------------------------------
# Foregrounds
# ---------------------------------------------------------------------------


def siding_foreground(art: Art, pen: Pen, layer_lights: list) -> None:
    """A telegraph wire across the top, a fence post and dry grass below."""
    for a, b, sag in ((-0.1, 0.5, 0.03), (0.5, 1.1, 0.03)):
        pen.curve((a, 0.37), (b, 0.37), sag, 0.0016)
    rng = art.rand("siding grass")
    for u in (0.3, 0.8):
        pen.rect(u, 0.61, u + 0.008, 0.70)
    for _ in range(12):
        u = rng.random()
        h = rng.uniform(0.012, 0.03)
        for k in range(3):
            lean = rng.uniform(-0.008, 0.008)
            pen.poly([(u + k * 0.003, 0.70), (u + k * 0.003 + 0.0015, 0.70), (u + k * 0.003 + lean, 0.70 - h)])


def rails_foreground(art: Art, pen: Pen, layer_lights: list) -> None:
    from .frontier_railway import foreground

    foreground(art, pen)


def works_foreground(art: Art, pen: Pen, layer_lights: list) -> None:
    from .frontier_smelter import foreground

    foreground(art, pen)
