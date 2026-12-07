"""Shared materials of Oiler's two effect sheets: brass, oil, steam and chalk.

Private to target discovery (the leading underscore). ``oiler_vfx`` (the
caster at running speed) and ``oiler_buff_vfx`` (the brawler at max power)
draw their newer rows with these parts on an ``fx_motion.Effect`` canvas, so
both forms show one workshop.

Rules for every part here:

- No drop shadow and no ground blob. A dark rim is part of the material (it
  keeps brass and steam legible on a light room), never a detached shape.
- Oil is dark amber and black with a warm sheen. Steam is a near-white
  density field with a cool grey edge. Brass is gold with a dark bronze rim.
- A drawer takes ``(c, p)``: the canvas and the progress of the row, 0 at its
  first frame. A loop row's ``p`` wraps (the drawing at 1 is the one at 0).
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

from ...authoring.fx_motion import Billow, Effect, fade, particles, polar
from ...authoring.rig import clamp, lerp, smoothstep

Point = tuple[float, float]
RGB = tuple[int, int, int]
Drawer = Callable[[Effect, float], None]

INK = (30, 22, 16)
BRASS = (211, 154, 59)
BRASS_HI = (246, 210, 118)
BRASS_DARK = (112, 70, 22)
STEEL = (170, 180, 182)
STEEL_DARK = (76, 86, 90)
CHALK = (236, 226, 196)
CHALK_HI = (255, 251, 236)
CHALK_EDGE = (120, 108, 86)
CREAM = (255, 238, 196)
WHITE = (255, 253, 240)
RED = (206, 56, 38)
RED_HOT = (255, 120, 70)
GAUGE_FACE = (238, 232, 212)
OIL_BLACK = (24, 18, 12)
OIL_DARK = (58, 36, 14)
OIL_AMBER = (138, 84, 26)
OIL_SHEEN = (236, 182, 92)
#: Dark to light. The cool grey low end keeps a plume visible on a pale wall.
STEAM = ((92, 102, 110), (158, 168, 172), (220, 226, 224), (252, 252, 246))
#: Steam lit from inside by a boiler: the hot core of a burst.
HOT_STEAM = ((120, 96, 82), (214, 170, 120), (252, 226, 180), (255, 252, 236))
DUST = ((70, 60, 54), (126, 112, 98), (184, 168, 146), (232, 220, 198))


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def between(a: float, b: float, t: float) -> float:
    """0 before `a`, 1 after `b`, smooth between."""
    return smoothstep((t - a) / max(1e-6, b - a))


def rotate(pts: Sequence[Point], origin: Point, angle: float) -> list[Point]:
    ox, oy = origin
    cs, sn = math.cos(angle), math.sin(angle)
    return [(ox + (x - ox) * cs - (y - oy) * sn, oy + (x - ox) * sn + (y - oy) * cs) for x, y in pts]


def scaled(pts: Sequence[Point], origin: Point, k: float) -> list[Point]:
    ox, oy = origin
    return [(ox + (x - ox) * k, oy + (y - oy) * k) for x, y in pts]


def rimmed(c: Effect, pts: Sequence[Point], fill: RGB, alpha: float, *, rim: RGB = INK, grow: float = 1.3) -> None:
    """A filled shape with its own dark rim: the rim is the shape grown by `grow` px."""
    cx = sum(x for x, _ in pts) / len(pts)
    cy = sum(y for _, y in pts) / len(pts)
    size = max(max(abs(x - cx), abs(y - cy)) for x, y in pts) or 1.0
    c.poly(scaled(pts, (cx, cy), (size + grow) / size), rim, alpha)
    c.poly(list(pts), fill, alpha)


def disc(c: Effect, center: Point, r: float, fill: RGB, alpha: float = 1.0, *, rim: RGB = INK, grow: float = 1.2) -> None:
    c.ellipse(center, r + grow, r + grow, rim, alpha)
    c.ellipse(center, r, r, fill, alpha)


# --- brass ---------------------------------------------------------------------


def gear_points(center: Point, r: float, teeth: int, angle: float, depth: float = 0.22) -> list[Point]:
    """A spur gear's outline: square-shouldered teeth, `depth` of `r` deep."""
    pts: list[Point] = []
    step = math.tau / teeth
    root = r * (1.0 - depth)
    for k in range(teeth):
        a = angle + k * step
        for da, rr in ((-0.5, root), (-0.30, root), (-0.20, r), (0.20, r), (0.30, root)):
            pts.append(polar(center, a + da * step, rr))
    return pts


def cog(c: Effect, center: Point, r: float, angle: float, alpha: float = 1.0, *, teeth: int = 9, hot: float = 0.0) -> None:
    """A brass cog: rimmed teeth, a lit upper face, spokes and a dark hub hole."""
    if alpha <= 0.003 or r < 1.0:
        return
    rimmed(c, gear_points(center, r, teeth, angle), BRASS, alpha, grow=max(1.0, r * 0.08))
    # The lit face: a lighter disc offset toward the light (up and left).
    c.ellipse((center[0] - r * 0.08, center[1] - r * 0.1), r * 0.66, r * 0.66, BRASS_HI, alpha * 0.85)
    c.ellipse(center, r * 0.56, r * 0.56, BRASS, alpha)
    for k in range(4):
        a = angle * 1.0 + k * math.tau / 4 + math.pi / 4
        c.line([polar(center, a, r * 0.2), polar(center, a, r * 0.54)], BRASS_DARK, max(0.8, r * 0.1), alpha)
    disc(c, center, r * 0.2, BRASS_HI, alpha, rim=BRASS_DARK, grow=max(0.6, r * 0.05))
    c.ellipse(center, r * 0.1, r * 0.1, INK, alpha)
    if hot > 0.0:
        c.glow(center, r * 1.5, CREAM, 0.35 * hot * alpha)


def shrapnel(c: Effect, origin: Point, t: float, *, seed: int, count: int, speed: float,
             angle: float = 0.0, spread: float = math.tau, gravity: float = 40.0, size: float = 2.4,
             alpha: float = 1.0, colors: Sequence[RGB] = (BRASS_HI, BRASS, STEEL)) -> None:
    """Small tumbling brass flakes thrown from `origin`; they fall as they fly."""
    for i, part in enumerate(particles(seed, count, angle, spread)):
        local = max(0.0, t - part.delay)
        if local <= 0.0:
            continue
        dist = speed * part.speed * (1.0 - math.exp(-2.6 * local)) / 2.6
        x, y = polar(origin, part.angle, dist)
        y += gravity * local * local
        s = size * part.size * (1.0 - 0.35 * local)
        a = alpha * fade(local, 0.45, 1.0)
        spin = part.spin * local * 3.0 + i
        flake = [polar((x, y), spin + k * math.tau / 4, s * (1.0 if k % 2 == 0 else 0.5)) for k in range(4)]
        rimmed(c, flake, colors[i % len(colors)], a, grow=0.7)


def hex_ring(c: Effect, center: Point, r: float, width: float, color: RGB, alpha: float, *, angle: float = 0.0, aspect: float = 1.0) -> None:
    """A nut-shaped (hexagonal) shock ring."""
    pts = [polar(center, angle + k * math.tau / 6, r, aspect) for k in range(7)]
    c.line(pts, color, width, alpha)


def rivets(c: Effect, pts: Sequence[Point], r: float, alpha: float) -> None:
    for p in pts:
        disc(c, p, r, BRASS_HI, alpha, rim=BRASS_DARK, grow=0.5)


# --- steam ---------------------------------------------------------------------


def steam(c: Effect, billows: list[Billow], *, phase: float, opacity: float = 0.95, palette=STEAM,
          detail: float = 1.6, threshold: float = 0.16, ground: float | None = None) -> None:
    """Steam that goes out by thinning: as `opacity` falls the density
    threshold rises, so the cloud breaks into wisps and does not turn into a
    flat grey ghost of itself on a dark room."""
    if opacity <= 0.003:
        return
    k = clamp(opacity)
    c.cloud(billows, palette, phase=phase, detail=detail, opacity=k ** 0.25,
            threshold=threshold + 0.42 * (1.0 - k), ground=ground)


def jet_billows(start: Point, end: Point, head: float, tail: float, *, r0: float, r1: float,
                count: int = 9, wobble: float = 2.0, phase: float = 0.0, weight: float = 1.0) -> list[Billow]:
    """Billows along a jet from `start` toward `end`, present between `tail` and
    `head` (fractions of the way). Each widens as it goes, as steam does."""
    out: list[Billow] = []
    if head <= tail:
        return out
    for i in range(count):
        u = lerp(tail, head, (i + 0.5) / count)
        x = lerp(start[0], end[0], u)
        y = lerp(start[1], end[1], u)
        # Sideways wobble across the jet.
        nx, ny = end[1] - start[1], start[0] - end[0]
        n = math.hypot(nx, ny) or 1.0
        w = wobble * math.sin(i * 2.3 + phase) * u
        r = lerp(r0, r1, u)
        out.append(Billow((x + nx / n * w, y + ny / n * w), r, r * 0.9, weight * (0.85 + 0.15 * math.sin(i * 1.7))))
    return out


def speed_lines(c: Effect, y_values: Sequence[float], x0: float, x1: float, color: RGB, alpha: float, width: float = 1.2) -> None:
    """Thin taper lines along +x: thick at `x1` (the leading end), a point at `x0`."""
    for i, y in enumerate(y_values):
        a0 = x0 + (x1 - x0) * 0.12 * (i % 3)
        c.ribbon([(a0, y), ((a0 + x1) / 2, y), (x1, y)], [0.05, width * 0.6, width], color, alpha)


# --- oil -----------------------------------------------------------------------


def oil_lobe(c: Effect, center: Point, rx: float, ry: float, alpha: float, *, sheen: float = 1.0, angle: float = 0.0) -> None:
    """One oil mass: black body, an amber inner body, a warm sheen on its upper side."""
    if alpha <= 0.003 or rx < 0.4:
        return
    c.ellipse(center, rx + 0.9, ry + 0.9, OIL_BLACK, alpha)
    c.ellipse((center[0], center[1] + ry * 0.12), rx * 0.82, ry * 0.7, OIL_DARK, alpha)
    c.ellipse((center[0] - rx * 0.1, center[1] - ry * 0.05), rx * 0.55, ry * 0.42, OIL_AMBER, alpha * 0.55)
    hx, hy = center[0] - rx * 0.3, center[1] - ry * 0.45
    c.ellipse((hx, hy), max(0.5, rx * 0.28), max(0.4, ry * 0.18), OIL_SHEEN, alpha * 0.9 * sheen)
    c.ellipse((hx - rx * 0.06, hy - ry * 0.04), max(0.3, rx * 0.1), max(0.3, ry * 0.08), WHITE, alpha * 0.8 * sheen)


def droplet(c: Effect, head: Point, tail: Point, r: float, alpha: float) -> None:
    """A flying oil drop: a round head with a tapered tail behind it."""
    if alpha <= 0.003:
        return
    c.ribbon([tail, ((tail[0] + head[0]) / 2, (tail[1] + head[1]) / 2), head], [0.1, r * 0.75, r + 0.8], OIL_BLACK, alpha)
    c.ribbon([tail, ((tail[0] + head[0]) / 2, (tail[1] + head[1]) / 2), head], [0.05, r * 0.45, r * 0.8], OIL_DARK, alpha)
    c.ellipse(head, r + 0.8, r + 0.8, OIL_BLACK, alpha)
    c.ellipse(head, r * 0.8, r * 0.8, OIL_DARK, alpha)
    c.ellipse((head[0] - r * 0.3, head[1] - r * 0.35), r * 0.35, r * 0.3, OIL_SHEEN, alpha)


# --- chalk ---------------------------------------------------------------------


def chalk_stroke(c: Effect, pts: Sequence[Point], width: float, alpha: float) -> None:
    """A dry chalk line: a dark grain edge (for a pale room), the chalk, a bright dry core."""
    if alpha <= 0.003 or len(pts) < 2:
        return
    c.line(pts, CHALK_EDGE, width + 1.4, alpha * 0.55)
    c.line(pts, CHALK, width, alpha)
    grain = [(x + 0.4 * math.sin(i * 2.1), y + 0.35 * math.cos(i * 1.7)) for i, (x, y) in enumerate(pts)]
    c.line(grain, CHALK_HI, max(0.5, width * 0.4), alpha * 0.8)


def chalk_dust(c: Effect, pts: Sequence[Point], t: float, *, seed: int, alpha: float, fall: float = 16.0) -> None:
    """Grains that leave a spent chalk line and fall behind it."""
    if not pts:
        return
    for i, part in enumerate(particles(seed, 14)):
        local = max(0.0, t - part.delay)
        if local <= 0.0:
            continue
        x, y = pts[int(part.tone * (len(pts) - 1))]
        x += math.cos(part.angle) * 6 * local * part.speed - 5 * local
        y += math.sin(part.angle) * 3 * local + fall * local * local * part.speed
        r = 0.9 * part.size * (1 - 0.4 * local)
        c.ellipse((x, y), r + 0.5, r + 0.5, CHALK_EDGE, alpha * fade(local, 0.3, 1.0) * 0.5)
        c.ellipse((x, y), r, r, CHALK, alpha * fade(local, 0.3, 1.0))


# --- gauge ---------------------------------------------------------------------


def gauge(c: Effect, center: Point, r: float, needle: float, alpha: float, *, red_from: float = 0.72, glow: float = 0.0) -> None:
    """A pressure gauge: brass bezel, cream face, ink ticks, a red zone, a needle.

    `needle` is 0 at the low stop and 1 at the high stop (a 270-degree dial)."""
    if alpha <= 0.003:
        return
    start, span = math.radians(135.0), math.radians(270.0)
    if glow > 0.0:
        c.glow(center, r * 1.7, RED_HOT, 0.4 * glow * alpha)
    disc(c, center, r, BRASS, alpha, grow=max(1.0, r * 0.06))
    c.ellipse((center[0] - r * 0.06, center[1] - r * 0.08), r * 0.9, r * 0.9, BRASS_HI, alpha * 0.7)
    disc(c, center, r * 0.8, GAUGE_FACE, alpha, rim=BRASS_DARK, grow=max(0.6, r * 0.03))
    c.arc(center, r * 0.66, start + span * red_from, span * (1 - red_from), r * 0.09, RED, alpha)
    for k in range(10):
        a = start + span * k / 9
        long = k % 3 == 0
        c.line([polar(center, a, r * (0.56 if long else 0.62)), polar(center, a, r * 0.74)], INK, max(0.7, r * (0.05 if long else 0.03)), alpha)
    a = start + span * clamp(needle, -0.05, 1.05)
    tip = polar(center, a, r * 0.7)
    back = polar(center, a + math.pi, r * 0.16)
    c.ribbon([back, center, tip], [r * 0.05, r * 0.07, 0.2], RED if needle > red_from else INK, alpha)
    disc(c, center, r * 0.1, BRASS_HI, alpha, rim=INK, grow=0.6)
