"""Moving things for scenery, drawn with the cartoon pen: smoke, steam, fire,
cloth in the wind and an electric arc.

A still prop shows none of these (`AGENTS.md`, "First rule for props"). Give
each one its own `Piece` with `frames`, and place it over the still art. Each
function draws one moment of a loop: `t` goes from 0 to 1 and the last frame
meets the first. The outline is thick and dark, the tones are flat.
"""

from __future__ import annotations

import math
import random
from typing import Callable, Sequence, Tuple

from PIL import Image

from ...authoring.toon_pen import RGB, Toon, blend, oval, path, poly
from ._toon_pen import toon

Point = Tuple[float, float]
TAU = math.tau

#: Ink, body, middle and core of a fire.
FIRE = ((74, 26, 24), (232, 92, 34), (255, 176, 54), (255, 240, 176))
#: The same for the small flame behind the glass of a lamp.
LAMP_FIRE = ((176, 84, 34), (242, 138, 52), (255, 184, 74), (255, 238, 176))
#: Ink and body of coal smoke, of wood smoke and of steam.
COAL = ((40, 34, 40), (112, 102, 106))
WOOD = ((58, 50, 54), (176, 168, 164))
STEAM = ((86, 98, 116), (232, 238, 242))


def loop(draw: Callable, ink: RGB = (40, 34, 40)):
    """A `Piece.draw` from `draw(pen, t)`."""
    return toon(draw, ink, (58, 48, 84), (255, 250, 236))


def over(image, draw: Callable, t: float, *, scale: float = 1.0, ink: RGB = (40, 34, 40)):
    """`image` with `draw(pen, t)` on top. The units of `draw` are pixels of
    the image over `scale`, from its top left. For a prop of another kit that
    moves as one piece."""
    pen = Toon(ink, (58, 48, 84), (255, 250, 236))
    draw(pen, t)
    layer = pen.image(0, 0, image.width / scale, image.height / scale, image.size)
    return Image.alpha_composite(image.convert("RGBA"), layer)


def body(frame, draw, *, frames: int, frame_ms: int, **kwargs):
    """A looping `Piece` whose body box is its frame, so that a map can place
    it by the frame alone."""
    from ._district_props import Piece
    return Piece(frame, draw, frames=frames, frame_ms=frame_ms, body=frame, **kwargs)


def _mass(pen: Toon, billows, ink: RGB, tone: RGB, width: float) -> None:
    """Billows as one mass, the oldest first: one contour round all of them,
    and on each a dark side, its body and a lit rim. A billow is (x, y, r,
    tufts), and a tuft on it is (x, y, r)."""
    dark, light = blend(tone, ink, .36), blend(tone, (255, 252, 244), .40)
    ring = lambda spots, size, dx=0.0, dy=0.0: " ".join(oval(round(x + r * dx, 2), round(y + r * dy, 2), round(size(r), 2)) for x, y, r in spots)
    solid = ' fill-rule="nonzero"'
    every = [spot for x, y, r, tufts in billows for spot in ((x, y, r), *tufts)]
    pen.fill(ring(every, lambda r: r + width * min(1.0, r / (width * 2.2))), ink, turn=solid)
    for x, y, r, tufts in billows:
        lump = ((x, y, r), *tufts)
        pen.fill(ring(lump, lambda q: q), dark, turn=solid)
        pen.fill(ring(lump, lambda q: q * .86, -.10, -.14), tone, turn=solid)
        pen.fill(ring(lump[:1], lambda q: q * .74, -.19, -.23), light)
        pen.fill(ring(lump[:1], lambda q: q * .72, -.11, -.13), tone)


def smoke(pen: Toon, t: float, root: Point, drift: Point, size: Tuple[float, float], *, count: int = 9, look=COAL, ink: float = 1.6, seed: int = 1, wobble: float = .12, curve: float = 1.6, fade: float = .62) -> None:
    """Puffs that leave `root`, grow from the first `size` to the second, and
    break up when they have gone `drift`, from the share `fade` of the way on.
    The wind takes them more the longer they are up (`curve`)."""
    rng = random.Random(seed)
    parts = []
    for i in range(count):
        u = (t + i / count) % 1.0
        big, turn = rng.uniform(.84, 1.18), rng.uniform(0, TAU)
        r = (size[0] + (size[1] - size[0]) * u ** .8) * big
        # It swells out of the flue, and it is gone at the end of the path.
        r *= min(1.0, .45 + u * 6.0) * (1.0 - max(0.0, (u - fade) / (1.0 - fade)) ** 1.7)
        sway = math.sin(turn + TAU * u) * wobble * u
        x = root[0] + drift[0] * u ** curve - drift[1] * sway
        y = root[1] + drift[1] * u + drift[0] * sway
        # Two small tufts ride on each puff, so that the edge is lumpy.
        tufts = [(x + math.cos(turn + k + u * 1.4) * r * .72, y + math.sin(turn + k + u * 1.4) * r * .62, r * share) for k, share in ((0, .56), (2.3, .48))]
        parts.append((u, x, y, r, tufts))
    billows = [(x, y, r, tufts) for _, x, y, r, tufts in sorted(parts, reverse=True) if r >= .5]
    if billows:
        _mass(pen, billows, look[0], look[1], ink)


def _tongue(x: float, foot: float, high: float, half: float, t: float, phase: float) -> str:
    """One tongue of flame on (x, foot). Its tip follows its root."""
    turn = TAU * t + phase
    left, right = [], []
    for i in range(13):
        up = i / 12
        lean = high * (.13 * up ** 1.4 * math.sin(turn - up * 2.4) + .05 * up * math.sin(2 * turn + 1.3 - up * 4))
        wide = half * 1.62 * (up + .16) ** .5 * (1 - up) ** .82 * (1 + .12 * math.sin(2 * turn - up * 6))
        y = foot - up * high
        left.append((x + lean - wide, y))
        right.append((x + lean + wide, y))
    return path([*left, *reversed(right[:-1])], close=True)


def fire(pen: Toon, t: float, tongues: Sequence[Tuple[float, float, float, float, float]], *, look=FIRE, ink: float = 1.8, sparks: int = 0) -> None:
    """`tongues` of (x, foot, height, half width, phase) as one fire. `sparks`
    is the number of flakes of flame that leave the tops."""
    line, *tones = look
    beat = lambda phase: 1 + .11 * math.sin(TAU * t + phase * 1.7) + .06 * math.sin(2 * TAU * t + phase)
    flakes = []
    for i in range(sparks):
        x, foot, high, half, phase = tongues[(i * 2 + 1) % len(tongues)]
        u = (t + i / sparks + phase * .1) % 1.0
        grow = math.sin(math.pi * min(1, u * 1.25 + .06)) if u < .76 else 0
        if grow > .25:
            flakes.append(_tongue(x + half * .7 * math.sin(phase + u * 5), foot - high * (.72 + .5 * u), half * 1.15 * grow, half * .26 * grow, t, phase))
    for tone, tall, narrow in zip((line, *tones), (1.0, 1.0, .70, .40), (1.0, 1.0, .66, .36)):
        shapes = [_tongue(x, foot, high * tall * beat(phase), half * narrow, t, phase) for x, foot, high, half, phase in tongues]
        if tone is line:
            for d, wide in [(d, ink * 2) for d in shapes] + [(d, ink * 1.3) for d in flakes]:
                pen.line(d, wide, line)
        else:
            for d in shapes + (flakes if tone is tones[0] else []):
                pen.fill(d, tone)


class Cloth:
    """Cloth on a pole at its left edge, in a steady wind. `at(u, v)` is the
    place of a point of it: `u` along the fly, `v` down the hoist, 0 to 1."""

    def __init__(self, t: float, x: float, y: float, w: float, h: float, *, wave: float, waves: float = 1.2, droop: float = 0.0, taper: float = 0.0):
        self.t, self.x, self.y, self.w, self.h = t, x, y, w, h
        self.wave, self.waves, self.droop, self.taper = wave, waves, droop, taper

    def at(self, u: float, v: float) -> Point:
        phase = TAU * (u * self.waves - self.t)
        lift = self.wave * min(1.0, u * 1.6) ** 1.2 * math.sin(phase + v * .5)
        pull = self.wave * .22 * u * math.cos(phase)
        mid = .5 + (v - .5) * (1 - self.taper * u)
        return self.x + self.w * u + pull, self.y + self.h * mid + lift + self.droop * u * u

    def area(self, points: Sequence[Point]) -> str:
        """A shape given in (u, v), its sides bent with the cloth."""
        out = []
        for (a, b), (c, d) in zip(points, [*points[1:], points[0]]):
            n = max(1, int(abs(c - a) * 16))
            out += [self.at(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
        return poly(out)

    def draw(self, pen: Toon, outline: Sequence[Point], colour: RGB, ink: float = 1.8, marks: Callable[["Cloth"], None] | None = None) -> None:
        """The cloth, `marks` on it, and a hard shade in each fold."""
        d = self.area(outline)

        def inside():
            if marks:
                marks(self)
            n = 48
            hollow = [i > 2 and math.cos(TAU * ((i + .5) / n * self.waves - self.t)) > .42 for i in range(n)] + [False]
            start = None
            for i, dark in enumerate(hollow):
                if dark and start is None:
                    start = i
                elif not dark and start is not None:
                    pen.fill(self.area([(start / n, -.1), (i / n, -.1), (i / n, 1.1), (start / n, 1.1)]), blend(colour, pen.ink, .6), .36)
                    start = None

        pen.shape(d, colour, ink=ink, shade=0, lit=0, marks=inside)


def hanging(t: float, phase: float, x: float, y: float, sway: float, high: float) -> Callable[[float, float], Point]:
    """Cloth that hangs from a line at (x, y): the place of the point `dx`
    across and `dy` down. Its foot swings, its top does not."""
    def at(dx: float, dy: float) -> Point:
        v = max(0.0, dy) / high
        turn = TAU * t + phase
        return x + dx + sway * v ** 1.2 * (.35 + .65 * math.sin(turn - v * .9)), y + dy - sway * .16 * v * (1 + math.sin(turn + dx * .12))
    return at


def bolt(pen: Toon, t: float, a: Point, b: Point, *, frames: int, jag: float, width: float, seed: int, forks: int = 1, points: int = 9) -> None:
    """An electric arc from `a` to `b`: a new path in each frame, and none in
    one frame of five."""
    frame = int(round(t * frames)) % frames
    if frame % 5 == 4:
        return
    rng = random.Random(seed * 97 + frame)
    length = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length

    def way(p, q, n, size):
        out = []
        for i in range(n + 1):
            u = i / n
            off = rng.uniform(-size, size) * math.sin(math.pi * u) ** .5
            out.append((p[0] + (q[0] - p[0]) * u + nx * off, p[1] + (q[1] - p[1]) * u + ny * off))
        return out

    ways = [(way(a, b, points, jag), 1.0)]
    for _ in range(forks):
        start = ways[0][0][rng.randrange(2, points - 1)]
        side = rng.choice((-1, 1)) * rng.uniform(1.6, 2.6) * jag
        ways.append((way(start, (start[0] + (b[0] - a[0]) * .26 + nx * side, start[1] + (b[1] - a[1]) * .26 + ny * side), 4, jag * .4), .6))
    for colour, wide in (((44, 60, 122), 3.0), ((132, 182, 255), 1.9), ((250, 252, 255), .8)):
        for pts, k in ways:
            pen.line("M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in pts), width * wide * k, colour)


__all__ = ["COAL", "Cloth", "FIRE", "LAMP_FIRE", "STEAM", "WOOD", "body", "bolt", "fire", "hanging", "loop", "over", "smoke"]
