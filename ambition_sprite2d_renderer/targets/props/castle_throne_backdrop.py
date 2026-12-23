"""The hall behind Wolfenstein's fight and the chase after it
(`castle_godwin_throne` and its copy in the Hall of Bosses).

Three walls of one hall, each its own target and each a tile: a room lays them
as `SceneryCard`s at three depths, repeated along the room and up it, so a room
ten thousand units wide has art at one size in every view.

- `castle_throne_wall`: the far wall, opaque. Tall barred windows, and the
  stormy night over the crags outside.
- `castle_throne_arcade`: piers and pointed arches in front of it, open
  between. In the bays: the regime's banner, a specimen tank, a coil, a cage.
- `castle_throne_chains`: chains and slack cables nearer still.

What is far is light and has little contrast, and what is near is darker (the
air of the hall): so the play, which has the darkest lines and the brightest
edges, stands in front of all three. Nothing here has a lit level top: that is
the sign of a thing to stand on.

The periods of the three differ (`WALL_W`, `ARCADE_W`, `CHAINS_W`), and so do
their depths, so the same picture does not come round again in a run. All have
the height of one storey, `STOREY`.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image

from ...evil_faction_mark import mark_points
from ._district_props import Piece, scene_assets as _scene_assets, scene_frame as _scene_frame, targets
from ._town_kit import box, mix

STOREY = 600
WALL_W, ARCADE_W, CHAINS_W = 1200, 1600, 1340
#: Pixels to a unit: at its depth a card shows about two thirds of them on a
#: 1080 line screen.
PX = 1.5

SKY_HIGH, SKY_LOW = (58, 72, 98), (156, 174, 192)
CLOUD_DARK = (50, 62, 86)
CRAG = (48, 58, 80)
WALL = (76, 86, 106)
WALL_LIT, WALL_SHADE = (100, 112, 134), (56, 64, 84)
STONE = (55, 62, 81)
STONE_LIT, STONE_SHADE = (82, 93, 116), (38, 43, 59)
IRON, IRON_LIT = (46, 52, 69), (74, 84, 105)
CLOTH, CLOTH_SHADE = (98, 40, 50), (62, 32, 44)
DISC, MARK = (124, 120, 130), (46, 38, 50)
GLASS, GLASS_SHADE = (76, 108, 106), (50, 76, 84)
COPPER = (86, 70, 74)
CHAIN, CHAIN_LIT = (44, 50, 67), (72, 82, 103)


def _wrapped(c, w: float, draw, blur: float = 0.0) -> np.ndarray:
    """The mask of `draw(pen, dx)`, drawn again a tile to each side, so what
    crosses one end of the tile comes in at the other."""
    return c.mask(lambda p: [draw(p, dx) for dx in (-w, 0.0, w)], blur=blur)


def _noise(c, tag, cells_x: int, cells_y: int, octaves: int = 3) -> np.ndarray:
    """Smooth noise 0..1 that repeats with the tile on both axes."""
    rng = np.random.default_rng(c.rand("noise", tag).randrange(2**63))
    total, norm, amp = np.zeros((c.H, c.W), np.float32), 0.0, 1.0
    for octave in range(octaves):
        nx, ny = cells_x * 2**octave, cells_y * 2**octave
        grid = np.pad((rng.random((ny, nx)) * 255).astype(np.uint8), 2, mode="wrap")
        lump = Image.fromarray(grid, "L").resize(
            (c.W, c.H), Image.BICUBIC, box=(2, 2, 2 + nx, 2 + ny))
        total += np.asarray(lump, np.float32) / 255.0 * amp
        norm += amp
        amp *= 0.5
    total /= norm
    return (total - total.min()) / max(float(total.max() - total.min()), 1e-6)


def _courses(c, mask, row: float, block: float, tag, joint, amount: float) -> None:
    """Laid blocks on `mask`: a joint round each, and a tone of its own."""
    rows, r = np.floor(c.y / row), c.rand(tag)
    u = c.x / block + 0.5 * (rows % 2)
    n = int(round((c.x.max() + 1) / block))
    tone = np.array([[r.uniform(-1, 1) for _ in range(n)] for _ in range(int(STOREY / row) + 1)], np.float32)
    c.tone(mask * tone[rows.astype(int), np.floor(u).astype(int) % n], 0.07)
    line = np.maximum((c.y % row) < 1.8, ((u % 1.0) * block) < 1.8).astype(np.float32)
    c.put(mask * line, joint, amount)


def _pointed(cx: float, half: float, spring: float, apex: float, foot: float, steps: int = 14) -> list:
    """A pointed arch: from each springing an arc whose centre is on the
    springing line, up to the apex."""
    rise = spring - apex
    # The radius of the arc through the springing and the apex.
    radius = (half * half + rise * rise) / (2.0 * half)
    last = math.asin(min(1.0, rise / radius))
    if rise > half:
        side = [(half - radius + radius * math.cos(a), spring - radius * math.sin(a))
                for a in (last * k / steps for k in range(steps + 1))]
    else:  # lower than a round arch: a flat ellipse
        side = [(half * math.cos(a), spring - rise * math.sin(a)) for a in (math.pi / 2 * k / steps for k in range(steps + 1))]
    return ([(cx - half, foot)] + [(cx - x, y) for x, y in side]
            + [(cx + x, y) for x, y in reversed(side)] + [(cx + half, foot)])


def _edge(c, mask, dx: float, dy: float, colour, a: float) -> None:
    """The edge of `mask` that faces (-dx, -dy)."""
    moved = np.roll(mask, (int(round(dy * c.k)), int(round(dx * c.k))), axis=(0, 1))
    c.put(np.clip(mask - moved, 0, 1), colour, a)


# ---------------------------------------------------------------------------
# The far wall
# ---------------------------------------------------------------------------

WINDOWS = (200, 600, 1000)


def wall(c, _kit) -> None:
    full = np.ones((c.H, c.W), np.float32)
    # The night first, then the wall round the windows.
    c.paint(full, c.ramp([(60, SKY_HIGH), (300, mix(SKY_HIGH, SKY_LOW, 0.45)), (430, SKY_LOW), (520, SKY_LOW)]))
    cloud = _noise(c, "cloud", 5, 5, 4)
    c.put(np.clip((cloud - 0.50) * 5.0, 0, 1), CLOUD_DARK, 0.80)
    c.put(np.clip((0.40 - cloud) * 5.0, 0, 1), SKY_LOW, 0.55)
    r = c.rand("crag")
    crag, x = [(-20, STOREY)], -20.0
    while x < WALL_W + 20:
        crag.append((x, r.uniform(415, 478)))
        x += r.uniform(14, 34)
    c.put(c.mask(lambda p: p.poly(crag + [(WALL_W + 20, STOREY)])), CRAG, 0.9)
    rain = [(r.uniform(0, WALL_W), r.uniform(20, 520), r.uniform(18, 44)) for _ in range(300)]
    c.put(c.mask(lambda p: [p.line([(x, y), (x - h * 0.22, y + h)], 0.7) for x, y, h in rain]), SKY_LOW, 0.35)

    holes = c.mask(lambda p: [p.poly(_pointed(cx, 66, 184, 60, 516)) for cx in WINDOWS])
    frames = c.mask(lambda p: [p.poly(_pointed(cx, 84, 188, 26, 530)) for cx in WINDOWS])
    stone = 1.0 - holes
    c.put(stone, WALL)
    c.tone(stone * (_noise(c, "damp", 6, 4) - 0.5), 0.10)
    # The light of the windows does not reach the vault: the top is dark.
    c.tone(stone * np.clip(np.abs(c.y - STOREY / 2) / (STOREY / 2) - 0.25, 0, 1), -0.30)
    _courses(c, stone * (1.0 - frames), 50, 100, "wall", WALL_SHADE, 0.40)
    surround = frames * stone
    c.put(surround, WALL_LIT, 0.55)
    _edge(c, frames, 2.0, 2.0, WALL_SHADE, 0.6)
    _edge(c, holes, 0.0, -3.0, WALL_LIT, 0.8)
    # Two lights and a round over them, and the bars.
    def tracery(p):
        for cx in WINDOWS:
            p.rect(cx - 5, 200, cx + 5, 520)
            p.ring(cx, 156, 27, 7)
            for side in (-1, 1):
                pts = _pointed(cx + side * 34, 30, 246, 192, 254)
                p.line(pts[1:-1], 7)
    c.put(c.mask(tracery) * holes, WALL_SHADE)
    c.put(c.mask(lambda p: [[p.rect(cx - 66, y, cx + 66, y + 4) for y in range(284, 510, 58)]
                            + [p.rect(cx + dx - 1.6, 246, cx + dx + 1.6, 520) for dx in (-46, -24, 24, 46)]
                            for cx in WINDOWS]) * holes, CLOUD_DARK, 0.95)


# ---------------------------------------------------------------------------
# The arcade
# ---------------------------------------------------------------------------

BAY = 400
PIER = 30
#: The floor of each storey's gallery: the foot of what stands in a bay.
GALLERY = 548


def _banner(c, cx: float) -> None:
    top, w, h = 150, 104, 300
    cloth = c.mask(lambda p: p.poly([(cx - w / 2, top), (cx + w / 2, top), (cx + w / 2, top + h),
                                     (cx, top + h - 38), (cx - w / 2, top + h)]))
    c.paint(cloth, c.ramp([(top, CLOTH), (top + h, CLOTH_SHADE)]))
    c.tone(cloth * (0.5 + 0.5 * np.sin((c.x - cx) / w * math.pi * 5.0)), -0.20)
    cy, r = top + 118, 38
    c.put(c.mask(lambda p: p.ellipse(cx, cy, r)), DISC)
    c.put(c.mask(lambda p: p.poly(mark_points((cx, cy), r * 0.82))), MARK)
    # It hangs in loops from a rod that goes into the stone of the arch on
    # each side (the arcade is painted over the rod's ends).
    rod = c.mask(box(cx - BAY / 2, top - 22, cx + BAY / 2, top - 15))
    c.put(rod, IRON)
    _edge(c, rod, 0.0, 1.4, IRON_LIT, 0.8)
    loops = c.mask(lambda p: [p.rect(cx + dx - 6, top - 26, cx + dx + 6, top + 2) for dx in (-44, -22, 0, 22, 44)])
    c.put(loops, CLOTH_SHADE)
    _edge(c, loops, 1.2, 0.0, CLOTH, 0.8)


def _tank(c, cx: float, half: float, h: float) -> None:
    foot, top = GALLERY, GALLERY - h
    glass = c.mask(box(cx - half, top + 26, cx + half, foot - 34))
    c.paint(glass, c.ramp([(top, GLASS), (foot, GLASS_SHADE)]))
    # What floats in it: a head with ears, a bent back, legs drawn up.
    s, y = half / 34.0, (top + foot) / 2 - 4
    c.put(c.mask(lambda p: [
        p.ellipse(cx - 2 * s, y - 30 * s, 11 * s, 10 * s),
        p.poly([(cx - 12 * s, y - 34 * s), (cx - 10 * s, y - 52 * s), (cx - 2 * s, y - 38 * s)]),
        p.poly([(cx + 1 * s, y - 38 * s), (cx + 8 * s, y - 51 * s), (cx + 8 * s, y - 33 * s)]),
        p.poly([(cx + 4 * s, y - 32 * s), (cx + 20 * s, y - 25 * s), (cx + 5 * s, y - 22 * s)]),
        p.ellipse(cx - 4 * s, y - 4 * s, 14 * s, 22 * s),
        p.line([(cx - 4 * s, y + 14 * s), (cx + 14 * s, y + 20 * s), (cx + 2 * s, y + 38 * s)], 9 * s),
        p.line([(cx + 4 * s, y - 12 * s), (cx + 18 * s, y + 2 * s)], 6 * s),
    ], blur=0.8) * glass, mix(GLASS_SHADE, IRON, 0.75), 0.85)
    c.put(c.mask(box(cx - half + 7, top + 32, cx - half + 13, foot - 42)), mix(GLASS, SKY_LOW, 0.6), 0.6)
    metal = c.mask(lambda p: [
        p.rect(cx - half - 7, foot - 36, cx + half + 7, foot), p.rect(cx - half - 7, top + 14, cx + half + 7, top + 30),
        p.poly([(cx - half, top + 14), (cx - half * 0.5, top), (cx + half * 0.5, top), (cx + half, top + 14)]),
        p.line([(cx, top + 4), (cx, top - 26), (cx + half + 24, top - 26), (cx + half + 24, foot)], 7),
        *[p.rect(cx + side * (half + 2) - 3, top + 20, cx + side * (half + 2) + 3, foot - 20) for side in (-1, 1)]])
    c.put(metal, IRON)
    _edge(c, metal, 1.6, 0.0, IRON_LIT, 0.7)


def _coil(c, cx: float, h: float) -> None:
    foot, top = GALLERY, GALLERY - h
    body = c.mask(lambda p: [p.rect(cx - 42, foot - 34, cx + 42, foot), p.rect(cx - 11, foot - 82, cx + 11, foot - 30),
                             *[p.ellipse(cx, foot - 42 - 14 * k, 26 - 2 * k, 5) for k in range(3)],
                             p.rect(cx - 26, foot - 90, cx + 26, foot - 82), p.rect(cx - 26, top + 62, cx + 26, top + 70),
                             p.rect(cx - 7, top + 44, cx + 7, top + 66), p.ellipse(cx, top + 26, 38, 26)])
    c.put(body, IRON)
    tube = c.mask(box(cx - 20, top + 70, cx + 20, foot - 90))
    c.put(tube, COPPER)
    c.put(tube * ((c.y % 9) < 3.2), IRON, 0.7)
    _edge(c, np.maximum(body, tube), 1.8, 1.2, IRON_LIT, 0.8)


def _cage(c, cx: float) -> None:
    top, foot, half = 210, 392, 46
    iron = c.mask(lambda p: [
        # From the crown of the arch (at 24): its end is behind the stone.
        p.line([(cx, 4), (cx, top - 34)], 4),
        *[p.line([(cx + dx, foot), (cx + dx, top), (cx + dx * 0.55, top - 22), (cx, top - 36)], 3.4)
          for dx in (-half, -half * 0.5, 0, half * 0.5, half)],
        p.rect(cx - half - 4, foot - 4, cx + half + 4, foot + 6), p.rect(cx - half - 3, top - 3, cx + half + 3, top + 3),
        p.rect(cx - half, 298, cx + half, 302), p.ring(cx, top - 42, 8, 3)])
    c.put(iron, IRON)
    _edge(c, iron, 1.4, 0.0, IRON_LIT, 0.6)


def arcade(c, _kit) -> None:
    w = ARCADE_W
    # What is in the bays stands or hangs behind the arches.
    _banner(c, BAY * 0.5)
    _tank(c, BAY * 1.5 - 62, 44, 236)
    _tank(c, BAY * 1.5 + 74, 32, 180)
    _cage(c, BAY * 2.5)
    _coil(c, BAY * 3.5, 290)

    openings = c.mask(lambda p: [p.poly(_pointed(BAY * (k + 0.5), BAY / 2 - PIER, 226, 24, GALLERY)) for k in range(4)])
    stone = 1.0 - openings
    c.paint(stone, c.ramp([(0, mix(STONE, STONE_SHADE, 0.55)), (200, STONE), (GALLERY, STONE), (STOREY, mix(STONE, STONE_SHADE, 0.55))]))
    c.tone(stone * (_noise(c, "arcade", 8, 4) - 0.5), 0.12)
    _courses(c, stone, 30, 80, "arcade", STONE_SHADE, 0.45)
    # The mouldings of the arch, and the light of the windows on its inside.
    for reach, colour, a in ((12, STONE_LIT, 0.45), (6, STONE_SHADE, 0.75)):
        ring = c.mask(lambda p: [p.line(_pointed(BAY * (k + 0.5), BAY / 2 - PIER + reach, 226, 24 - 1.25 * reach, 228)[1:-1], 3.0) for k in range(4)])
        c.put(ring * stone, colour, a)
    # The piers: three shafts to each, a capital and a base.
    for k in range(4):
        cx = BAY * k
        for dx, half in ((-19, 9), (19, 9), (0, 14)):
            shaft = _wrapped(c, w, lambda p, o: p.rect(cx + o + dx - half, 226, cx + o + dx + half, 524))
            c.put(shaft, STONE)
            across = np.abs(((c.x - cx - dx + w / 2) % w) - w / 2) / half
            left = (((c.x - cx - dx + w / 2) % w) - w / 2) < 0
            c.put(shaft * np.clip(across - 0.35, 0, 1) * left, STONE_LIT, 0.9)
            c.put(shaft * np.clip(across - 0.2, 0, 1) * ~left, STONE_SHADE, 0.95)
        block = _wrapped(c, w, lambda p, o: [
            p.poly([(cx + o - 40, 204), (cx + o + 40, 204), (cx + o + 30, 230), (cx + o - 30, 230)]),
            p.rect(cx + o - 33, 516, cx + o + 33, 530), p.rect(cx + o - 38, 528, cx + o + 38, GALLERY)])
        c.put(block, mix(STONE, STONE_LIT, 0.25))
        _edge(c, block, 0.0, -2.4, STONE_SHADE, 0.8)
    # The gallery's face: a run of small blind arches, with no light on its top.
    c.put(c.mask(box(0, GALLERY, w, GALLERY + 4)), STONE_SHADE, 0.8)
    c.put(c.mask(lambda p: [p.poly(_pointed(20 + 40 * k, 12, 572, 560, 590, 6)) for k in range(w // 40)]), STONE_SHADE, 0.7)


# ---------------------------------------------------------------------------
# The chains
# ---------------------------------------------------------------------------

LINK = 20


def _chain(c, w: float, x: float, y0: float, y1: float, size: float = 1.0) -> None:
    n = int(round((y1 - y0) / LINK))
    def links(p, dx):
        for k in range(n + 1):
            y = y0 + k * LINK
            if k % 2:
                p.line([(x + dx, y - 11), (x + dx, y + 11)], 3.4 * size)
            else:
                p.ellipse(x + dx, y, 5.6 * size, 11)
                p.ellipse(x + dx, y, 2.2 * size, 7, value=0)
    m = _wrapped(c, w, links)
    c.put(m, CHAIN)
    _edge(c, m, 1.0, 0.0, CHAIN_LIT, 0.8)


def chains(c, _kit) -> None:
    w = CHAINS_W
    def cable(a, b, sag, width):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 4 * sag * t * (1 - t)) for t in (k / 24 for k in range(25))]
        m = _wrapped(c, w, lambda p, dx: p.line([(x + dx, y) for x, y in pts], width))
        c.put(m, CHAIN)
        _edge(c, m, 0.0, 1.0, CHAIN_LIT, 0.55)
    # Whole chains go through the tile from top to bottom, so they go on in
    # the storey above and the one below.
    _chain(c, w, 130, 0, STOREY)
    _chain(c, w, 172, 0, STOREY, 0.8)
    _chain(c, w, 905, 0, STOREY)
    cable((172, 36), (905, 70), 108, 4.0)
    cable((905, 70), (130 + w, 44), 76, 3.4)


PIECES = {
    "castle_throne_wall": Piece((0, 0, WALL_W, STOREY), wall, px=PX, traits=("castle", "wall", "background")),
    "castle_throne_arcade": Piece((0, 0, ARCADE_W, STOREY), arcade, px=PX, traits=("castle", "background")),
    "castle_throne_chains": Piece((0, 0, CHAINS_W, STOREY), chains, px=PX, traits=("castle", "background")),
}
TARGETS = targets(PIECES, {})
SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, {}, target, row, index, density)


__all__ = ["PIECES", "SCENE_ASSETS", "STOREY", "TARGETS", "source_frame"]
