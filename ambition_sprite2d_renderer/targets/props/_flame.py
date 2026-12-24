"""Fire that moves: tongues of flame drawn from a time `t` in [0, 1) that
loops. Candles, hearths and ghost lamps all burn with these."""

from __future__ import annotations

import math

import numpy as np

#: Outer, middle and core colour of a flame.
FIRE = ((222, 88, 34), (252, 164, 58), (255, 236, 160))
GHOST = ((24, 128, 140), (72, 214, 200), (206, 255, 242))


def _window(c, x0, y0, x1, y1):
    """The slices of the canvas that hold these world units."""
    cols = [max(0, min(c.W, int((x - c.o[0]) * c.k) + pad)) for x, pad in ((x0, -2), (x1, 3))]
    rows = [max(0, min(c.H, int((y - c.o[1]) * c.k) + pad)) for y, pad in ((y0, -2), (y1, 3))]
    return slice(*rows), slice(*cols)


def _tongue(c, x, foot, h, half, t, phase):
    """The cover of one tongue: a teardrop on (x, foot), `h` tall, whose tip
    lags its root as it sways. Gives its slices of the canvas and its values
    there."""
    side = half * 1.9 * 1.15 + h * 0.16
    at = _window(c, x - side, foot - h, x + side, foot + h * 0.02)
    v = (foot - c.y[at]) / h
    up = np.clip(v, 0.0, 1.0)
    turn = math.tau * t + phase
    lean = h * 0.11 * up ** 1.4 * np.sin(turn - up * 2.6) + h * 0.04 * up * np.sin(2 * turn + 1.3 - up * 4.0)
    wide = half * 1.9 * (up + 0.10) ** 0.5 * (1.0 - up) ** 0.85
    wide = wide * (1.0 + 0.13 * np.sin(2 * turn - up * 7.0))
    edge = (wide - np.abs(c.x[at] - x - lean)) * c.k
    return at, np.clip(edge + 0.5, 0.0, 1.0) * (v > -0.02) * (v < 1.0)


def flames(c, tongues, t, tones=FIRE, *, amount=1.0):
    """Draw `tongues` (x, foot, height, half width, phase) as one fire: each
    colour covers all of them before the next, so they join at the root."""
    for tone, tall, narrow, alpha in zip(tones, (1.0, 0.74, 0.44), (1.0, 0.66, 0.36), (0.94, 0.96, 1.0)):
        cover = np.zeros_like(c.x)
        for x, foot, h, half, phase in tongues:
            beat = 1.0 + 0.09 * math.sin(math.tau * t + phase * 1.7) + 0.05 * math.sin(2 * math.tau * t + phase)
            at, tongue = _tongue(c, x, foot, h * tall * beat, half * narrow, t, phase)
            cover[at] = np.maximum(cover[at], tongue)
        c.put(c.soften(cover, 0.22), tone, alpha * amount)


def glow(c, x, y, radius, colour, amount=0.35, t=0.0):
    """Light round a flame, brightest at the flame itself."""
    r = np.hypot(c.x - x, c.y - y) / radius
    c.put(np.clip(1.0 - r, 0, 1) ** 2, colour, amount * (1.0 + 0.10 * math.sin(math.tau * t)))
