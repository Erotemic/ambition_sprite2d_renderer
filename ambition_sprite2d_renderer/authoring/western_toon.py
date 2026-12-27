"""The look of the Western dimension, drawn with the cartoon pen.

One bold plum contour, flat colour, one hard shade on the right, and a few
large marks. The sky is turquoise and butter, the rock coral with cream beds,
the shade plum: the sky and the rock are opposite colours, so each shape is
seen at once.

A rock of the background is not a place to stand. Its top has no straight
lit line, and its face has no ledge, no shelf and no hollow.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageFilter

from .toon_pen import RGB, Toon, blend, box, oval, path, poly, spiral  # noqa: F401  (the props use them through this module)

INK: RGB = (66, 28, 52)
COOL: RGB = (116, 44, 92)
WARM: RGB = (255, 244, 206)

CORAL: RGB = (236, 116, 82)
CREAM: RGB = (255, 206, 142)
ROSE: RGB = (208, 82, 84)
SAND: RGB = (250, 190, 120)
PLUM: RGB = (134, 58, 96)
SALT: RGB = (246, 224, 222)

TURQUOISE: RGB = (40, 164, 178)
TEAL: RGB = (24, 116, 128)
LEAF: RGB = (70, 160, 124)
LEAF_DARK: RGB = (30, 104, 98)
FLOWER: RGB = (246, 86, 122)
GOLD: RGB = (252, 184, 62)
WOOD: RGB = (176, 96, 62)

#: The beds of a rock, from the top down: colour, and share of the height.
SANDSTONE = ((CORAL, .15), (CREAM, .07), (ROSE, .17), (CORAL, .16), (CREAM, .05), (CORAL, .13), (ROSE, .20), (CORAL, .20))
PALE = ((SAND, .14), (WARM, .06), (blend(SAND, CORAL, .45), .20), (SAND, .18), (WARM, .05), (blend(SAND, CORAL, .55), .37))
EARTH = ((SAND, .16), (CORAL, .26), (ROSE, .24), (blend(ROSE, PLUM, .45), .34))


def pen() -> Toon:
    return Toon(INK, COOL, WARM)


def paint(canvas, draw) -> None:
    """Draw `draw(pen)` over a prop's `Canvas`, in its own units."""
    p = pen()
    draw(p)
    canvas.image.alpha_composite(p.image(0, 0, *canvas.size, canvas.image.size))
    canvas.western = True


def soft(points, step: float = 34.0, amp: float = 3.0, seed: int = 0):
    """`points` with the straight runs broken: a level run becomes a worn top
    that rises and falls."""
    rng = random.Random(seed)
    out = [points[0]]
    for (a, b), (u, v) in zip(points, points[1:]):
        n = max(1, int(math.hypot(u - a, v - b) / step))
        for i in range(1, n + 1):
            t = i / n
            lift = 0.0 if i == n and (u, v) == points[-1] else rng.uniform(-amp, amp)
            out.append((a + (u - a) * t, b + (v - b) * t + lift))
    return out


def worn(profile, share: float = .3, least: float = 40.0):
    """`profile` with each level step of a flank worn to a slope. A step with a
    level top is a stair, and a stair asks to be climbed."""
    out = [tuple(p) for p in profile]
    crown = min(y for _, y in out)
    peak = next(i for i, (_, y) in enumerate(out) if y == crown)
    for i, ((a, b), (u, v)) in enumerate(zip(profile, profile[1:])):
        if b == v and u - a >= least and b > crown + 30:
            drop = (u - a) * share
            # The slope goes on down the flank, so no point stands over it.
            if i < peak:
                out[:i + 1] = [(x, max(y, b + drop)) for x, y in out[:i + 1]]
            else:
                out[i + 1:] = [(x, max(y, v + drop)) for x, y in out[i + 1:]]
    return out


def _wave(x0, x1, y, seed, amp):
    rng = random.Random(seed)
    k0, k1, f0, f1 = rng.uniform(.006, .012), rng.uniform(.021, .034), rng.uniform(0, 6), rng.uniform(0, 6)
    return [(x, y + amp * math.sin(x * k0 + f0) + amp * .45 * math.sin(x * k1 + f1)) for x in _steps(x0, x1, 22)]


def _steps(a, b, step):
    n = max(2, int(abs(b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def rock(p: Toon, profile, bottom: float, seed: int, beds=SANDSTONE, ink: float = 6.0, hole=None, joints: int | None = None, open_ends: bool = False) -> None:
    """A landform: `profile` is its upper edge from left to right. The foot has
    no contour, because the game carries the last row down as the ground.
    `hole` is the lower edge of an opening, from right to left. A land with
    `open_ends` goes on at each side: its ends have no light and no shade, so
    that a mirrored copy joins it."""
    rng = random.Random(seed)
    top = soft(worn(profile), seed=seed, amp=ink * .55)
    x0, x1 = top[0][0], top[-1][0]
    crown = min(y for _, y in top)
    under = list(hole or ())
    edge = path(top)
    d = edge + " L " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in [(x1, bottom)] + under + [(x0, bottom)]) + " Z"
    high = bottom - crown

    def marks():
        y = crown - 8
        for k, (tone, share) in enumerate(beds):
            thick = share * high * rng.uniform(.88, 1.12)
            wave = _wave(x0 - 20, x1 + 20, y, seed * 31 + k, min(10.0, high * .018 + 2))
            if k:
                p.fill(poly(wave + [(x1 + 20, bottom + 4), (x0 - 20, bottom + 4)]), tone)
                p.line(poly(wave)[:-2], ink * .34, blend(tone, COOL, .55))
            y += thick
        # Joints: long wedges of hard shade from the crown to the foot.
        n = joints if joints is not None else max(1, round((x1 - x0) / 340))
        for k in range(n):
            u = x0 + (x1 - x0) * (k + rng.uniform(.35, .75)) / n
            v = _height(top, u)
            if bottom - v < high * .3:
                continue
            w, run = rng.uniform(16, 30) * high / 640 + 6, bottom - v
            lean = rng.uniform(-.05, .05) * run
            p.fill(path([(u, v - 4), (u + w * .8, v + run * .22), (u + w * .45 + lean * .5, v + run * .48), (u + w * 1.25 + lean, v + run * .74),
                         (u + w * .9 + lean, bottom + 6)]) + f" L {u - w * .5 + lean},{bottom + 6} L {u - w * .1 + lean * .5},{v + run * .5} Z", COOL, .42)
        # A few cracks and chips, large enough to read.
        for _ in range(max(2, round((x1 - x0) * high / 62000))):
            u, v = rng.uniform(x0 + 30, x1 - 30), rng.uniform(crown + high * .22, bottom - high * .14)
            if v < _height(top, u) + 26:
                continue
            s = rng.uniform(.7, 1.3) * ink * 1.7
            p.line(f"M {u},{v} l {-s * .5},{s} l {s * .8},{s * .7} l {-s * .3},{s * .9}", ink * .42, blend(ROSE, INK, .55))
        for _ in range(max(2, round((x1 - x0) / 170))):
            u, v = rng.uniform(x0 + 30, x1 - 60), rng.uniform(crown + high * .3, bottom - high * .1)
            p.line(f"M {u},{v} h {rng.uniform(14, 34)} m 8,0 h 6", ink * .5, WARM, .55)

    # A side that is cut (it starts high over the foot) is open also: its copy
    # joins it there, and light or shade down the cut shows as a pale strip.
    left, right = (200 if open_ends or bottom - y > high * .5 else 0 for _, y in (top[0], top[-1]))
    form = None
    if left or right:
        form = path([(x0 - left, top[0][1]), *top, (x1 + right, top[-1][1])]) + f" L {x1 + right},{bottom} L {x0 - left},{bottom} Z"
    p.shape(d, beds[0][0], 0, (ink * 4.2, 0), (ink * 1.3, ink * 1.1), marks, form=form)
    p.line(edge, ink)
    if under:
        p.line(path(under), ink * .85)


def _height(top, x):
    for (a, b), (u, v) in zip(top, top[1:]):
        if a <= x <= u and u > a:
            return b + (v - b) * (x - a) / (u - a)
    return top[-1][1]


def boulders(p: Toon, spots, tone=CORAL, ink: float = 4.0) -> None:
    """Round stones, each (x, foot, half width, height)."""
    for k, (x, y, r, h) in enumerate(spots):
        d = path([(x - r, y), (x - r * .80, y - h * .56), (x - r * .34, y - h), (x + r * .28, y - h * .94), (x + r * .78, y - h * .50), (x + r, y)]) + " Z"
        p.shape(d, tone, ink, (r * .34, 0), ink * .9,
                lambda x=x, y=y, r=r, h=h: p.line(f"M {x + r * .1},{y - h * .98} l {-r * .12},{h * .24} l {r * .2},{h * .12} l {-r * .1},{h * .2} M {x - r * .7},{y - h * .3} h {r * .3}", ink * .55, blend(tone, COOL, .5)))


def slab(p: Toon, outline, seed: int, beds=SANDSTONE, ink: float = 5.0) -> None:
    """A piece of rock seen whole, such as a bench under a street."""
    outline = soft([*outline, outline[0]], seed=seed, amp=ink * .3)[:-1]
    y0, y1 = min(y for _, y in outline), max(y for _, y in outline)
    x0, x1 = min(x for x, _ in outline), max(x for x, _ in outline)

    def marks():
        for k, at in enumerate((.26, .44, .72)):
            wave = _wave(x0 - 20, x1 + 20, y0 + (y1 - y0) * at, seed + k, min(6.0, (y1 - y0) * .06))
            p.fill(poly(wave + [(x1 + 20, y1 + 4), (x0 - 20, y1 + 4)]), beds[k + 1][0])
    p.shape(path(outline, True), beds[0][0], ink, (0, (y1 - y0) * .10), (0, ink * .7), marks)


def ground(p: Toon, top, bottom: float, seed: int, beds=EARTH, ink: float = 5.0) -> None:
    """Low land: a worn edge, beds, and stones in the earth."""
    rock(p, top, bottom, seed, beds, ink, joints=0)
    rng = random.Random(seed + 7)
    x0, x1 = top[0][0], top[-1][0]
    for _ in range(max(2, round((x1 - x0) / 130))):
        u = rng.uniform(x0 + 20, x1 - 20)
        r = rng.uniform(6, 14)
        edge = max(_height(top, u + d) for d in (-r * 2, 0, r * 2))
        if bottom - edge < 70:
            continue
        v = edge + rng.uniform(34, max(36, (bottom - edge) * .7))
        p.shape(oval(u, v, r, r * .62), blend(beds[1][0], WARM, .4), ink * .4, r * .3, 1.2)


def bush(p: Toon, x: float, base: float, w: float, h: float, seed: int, tone=LEAF, ink: float = 3.6, bloom=None) -> None:
    """A round desert bush, one mass of tufts."""
    rng = random.Random(seed)
    p.line(f"M {x},{base} L {x - w * .16},{base - h * .4} M {x},{base} L {x + w * .18},{base - h * .4}", ink * 1.2, INK)
    n = max(5, round(w / 15))
    spots = []
    for i in range(n):
        t = (i + .5) / n
        rise = math.sin(math.pi * t)
        r = w / n * rng.uniform(.95, 1.25)
        spots.append((x - w / 2 + r * .8 + (w - r * 1.6) * t, base - h * .3 - rise * h * .2, r))
        if rise > .55:
            spots.append((x - w / 2 + w * t, base - h * .5 - rise * h * .2, r * .95))
    p.puffs(spots, tone, ink, ink * .5, .22)
    if bloom:
        for bx, by, r in spots[::2]:
            p.shape(oval(bx + rng.uniform(-r, r) * .4, by - r * .3, r * .24), bloom, ink * .45, 0, 0)


def blades(p: Toon, x: float, base: float, w: float, h: float, seed: int, tone=LEAF, n: int = 9, ink: float = 3.0, tip=None) -> None:
    """A fan of stiff leaves (yucca, agave, reeds, dry grass)."""
    rng = random.Random(seed)
    n = min(n, 7)
    order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
    thin = ink * .62
    leaves = []
    for i in order:
        a = ((i + .5) / n - .5) * 2
        length = h * (1 - .30 * abs(a)) * rng.uniform(.88, 1.0)
        tx, ty = x + a * w * .48, base - length
        half = max(3.4, w / n * .46)
        mx, my = x + a * w * .27, base - length * .5
        leaves.append((i, tx, ty, f"M {x + a * 5 - half * .5},{base} Q {mx - half},{my} {tx},{ty} Q {mx + half},{my} {x + a * 5 + half * .5},{base} Z"))
    # One heavy line round the plant, and a light one round each leaf.
    for _, _, _, d in leaves:
        p.line(d, ink * 1.7, INK)
    for i, tx, ty, d in leaves:
        p.shape(d, blend(tone, WARM if i % 2 else COOL, .16), thin, (3, 0), 0)
        if tip and i % 2 == 0:
            p.shape(oval(tx, ty, 4, 7), tip, ink * .7, 0, 0)


def cactus(p: Toon, x: float, base: float, h: float, r: float, seed: int, arms=((-1, .42, .30), (1, .60, .26)), ink: float = 4.6) -> None:
    """A fat round cactus. Each arm is (side, height on the trunk, length)."""
    def limb(points, r):
        spine = path(points)
        p.line(spine, r * 2 + ink * 2, INK)
        p.line(spine, r * 2, LEAF)
        p.line(path([(a + r * .52, b + r * .1) for a, b in points]), r * .8, LEAF_DARK)
        p.line(path([(a - r * .5, b) for a, b in points]), r * .34, blend(LEAF, WARM, .55))
        p.line(path([(a + r * .02, b) for a, b in points]), ink * .4, LEAF_DARK)
    for side, at, length in arms:
        y = base - h * at
        limb([(x, y), (x + side * r * 1.6, y - 1), (x + side * r * 2.5, y - r * .9), (x + side * r * 2.6, y - h * length)], r * .66)
        p.shape(oval(x + side * r * 2.6, y - h * length - r * .62, r * .34, r * .3), FLOWER, ink * .6, 0, 0)
    limb([(x, base - r), (x - 1, base - h * .5), (x + 1, base - h + r)], r)
    p.shape(oval(x + 1, base - h - r * .06, r * .46, r * .36), FLOWER, ink * .65, 0, 0)
    for k in range(5):
        y = base - h * (.14 + .16 * k)
        p.line(f"M {x - r * .55},{y} l -4,-3 M {x + r * .28},{y - 9} l 4,-3", ink * .42, WARM)


def planet(p: Toon, x: float, y: float, r: float, ink: float, body=(255, 178, 150), ring=(255, 226, 170), tilt: float = -14.0) -> None:
    """The ringed giant: three broad bands, one hard shade, two solid rings."""
    def half(front):
        sweep = 0 if front else 1
        for a, b, tone in ((1.95, 1.62, ring), (1.54, 1.32, blend(ring, FLOWER, .42))):
            outer = f"M {x - r * a},{y} A {r * a},{r * a * .25} 0 0 {sweep} {x + r * a},{y}"
            inner = f"A {r * b},{r * b * .25} 0 0 {1 - sweep} {x - r * b},{y}"
            p.fill(f"{outer} L {x + r * b},{y} {inner} Z", tone)
            p.line(outer, ink * .7)
            p.line(f"M {x + r * b},{y} {inner}", ink * .7)
    p.out.append(f'<g transform="rotate({tilt} {x} {y})">')
    half(False)

    def bands():
        for k, (at, thick, tone) in enumerate(((-.62, .22, blend(body, FLOWER, .35)), (-.18, .3, blend(body, WARM, .55)), (.34, .26, blend(body, FLOWER, .5)))):
            a, b = _wave(x - r - 9, x + r + 9, y + r * at, 40 + k, r * .035), _wave(x - r - 9, x + r + 9, y + r * (at + thick), 50 + k, r * .035)
            p.fill(poly(a + b[::-1]), tone)
        p.shape(oval(x - r * .3, y + r * .46, r * .2, r * .09), blend(body, WARM, .7), ink * .4, 0, 0)
    p.shape(oval(x, y, r), body, ink, (r * .3, r * .16), (r * .05, r * .05), bands)
    half(True)
    p.out.append("</g>")


def cloud(p: Toon, x: float, y: float, w: float, seed: int, ink: float, tone=(255, 246, 226)) -> None:
    """A long flat cloud with a round top."""
    rng = random.Random(seed)
    n = 9
    row = [(x - w / 2 + w * (i + .5) / n, y - w * .055 * math.sin(math.pi * (i + .5) / n) * rng.uniform(.5, 1.25), w / n * rng.uniform(.62, .84)) for i in range(n)]
    key = p._key()
    p.out.append(f'<clipPath id="{key}"><path d="{box(x - w, y - w, x + w, y + w * .035)}"/></clipPath><g clip-path="url(#{key})">')
    p.puffs(row, tone, ink, ink * .7)
    p.out.append("</g>")
    p.line(f"M {row[0][0] - w * .05},{y + w * .035} H {row[-1][0] + w * .05}", ink * 1.2)


def grade(rgb: np.ndarray) -> np.ndarray:
    """The colours of a drawing in dusty tones, carried to this palette: tan to
    cream, brick to coral, grey green to turquoise, and each dark to plum.
    `rgb` is 0 to 255."""
    x = np.asarray(rgb, np.float32) / 255.0
    luma = x @ np.array([.30, .59, .11], np.float32)
    rich = luma[..., None] + (x - luma[..., None]) * 1.75
    # Lighter middle tones. The shape of the drawing is in its darks.
    lift = np.clip(luma, 0, 1) ** .78
    rich = rich * (lift / np.maximum(luma, 1e-3))[..., None]
    dark = np.clip((.40 - luma) / .30, 0, 1)[..., None]
    green = np.clip((x[..., 1] - x[..., 0]) * 9, 0, 1)[..., None]
    rich = rich * (1 - green * .4) + green * .4 * np.array(TURQUOISE, np.float32) / 255 * (.55 + luma[..., None])
    rich = rich * (1 - dark) + dark * (np.array(INK, np.float32) / 255 * (.8 + luma[..., None] * 1.1))
    return np.clip(rich, 0, 1) * 255.0


def building(canvas, contour: float = 4.0) -> None:
    """Carry a finished prop `Canvas` to this look: its colours, and a bold
    line round its outline. The foot has no line; it stands on something."""
    if getattr(canvas, "western", False):
        return
    image = canvas.image.convert("RGBA")
    data = np.asarray(image, np.float32).copy()
    data[..., :3] = grade(data[..., :3])
    if contour:
        solid = image.getchannel("A").point(lambda v: 255 if v > 127 else 0)
        reach = max(3, int(contour * canvas.s) | 1)
        inner = np.asarray(solid.filter(ImageFilter.MinFilter(reach)), np.float32) / 255
        whole = np.asarray(solid, np.float32) / 255
        # The rows at the foot take the edge of the rows above them.
        rows = np.flatnonzero(whole.max(axis=1))
        if len(rows):
            foot = rows[-1]
            inner[max(0, foot - reach):foot + 1] = np.maximum(inner[max(0, foot - reach):foot + 1], inner[max(0, foot - reach - 1)])
        line = ((whole - inner) > .5)[..., None]
        data[..., :3] = np.where(line, np.array(INK, np.float32), data[..., :3])
    canvas.image.paste(Image.fromarray(np.rint(data).astype(np.uint8), "RGBA"))
