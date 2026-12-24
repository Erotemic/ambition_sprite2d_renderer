"""The cut crystals of the Gram Reaper's basis, from the same stone as the one
in his chest: six sides, an inked edge, and flat facets round a bright table.

A `Gem` with no ways is loose: two shards grow from it and chips circle it, so
it reads as a thing that breaks. A gem with ways sits in a closed setting, with
an arrow for each way that a blow can send it. No gem has gold on it: gold is
the Reaper's open core.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageFilter

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw
from ...core.measure import body_metrics_for_box

FRAME_SIZE = (128, 128)
CENTRE = 64
SUPER = 3
ROWS = [("idle", 8, 100), ("walk", 8, 100), ("hurt", 4, 75), ("death", 8, 75)]
#: The body of every gem. The engine takes a gem's size from it, so the arrows
#: of a gem do not make its crystal smaller.
BODY = (18, 18, 110, 110)
INK = (14, 9, 32, 255)
STEEL_DARK, STEEL, STEEL_LIGHT = (52, 44, 92, 255), (122, 112, 176, 255), (222, 216, 248, 255)
WHITE = (250, 252, 255, 255)


@dataclass(frozen=True)
class Gem:
    name: str
    title: str
    #: The ways it slides: 0 across, 1 upright.
    ways: tuple[int, ...]
    #: Four tones of its stone, from its shade to its lit side.
    stone: tuple[tuple[int, int, int], ...]

    @property
    def glow(self):
        return self.stone[2]


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _cut(w, h, cx=0., cy=0., turn=0.):
    """The six corners of a crystal, clockwise from its top."""
    c, s = math.cos(turn), math.sin(turn)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in
            ((0, -h), (w * .83, -h * .42), (w, h * .2), (0, h), (-w, h * .2), (-w * .83, -h * .42))]


class _Art:
    def __init__(self):
        self.image = Image.new("RGBA", (FRAME_SIZE[0] * SUPER, FRAME_SIZE[1] * SUPER))
        self.draw = blending_draw(self.image)

    def _at(self, points):
        return [((CENTRE + x) * SUPER, (CENTRE + y) * SUPER) for x, y in points]

    def area(self, points, color):
        self.draw.polygon(self._at(points), fill=color)

    def line(self, points, color, width):
        self.draw.line(self._at(points), fill=color, width=max(1, round(width * SUPER)), joint="curve")

    def loop(self, points, color, width):
        # Past the first corner again, so that the last corner has a joint.
        self.line(points + points[:2], color, width)

    def light(self, radius, color, alpha):
        """A soft disc of light. It is blurred small, so it costs little."""
        small = Image.new("RGBA", (64, 64), (*color[:3], 0))
        r = radius / 2
        blending_draw(small).ellipse((32 - r, 32 - r, 32 + r, 32 + r), fill=(*color[:3], round(alpha)))
        self.image.alpha_composite(small.filter(ImageFilter.GaussianBlur(4.5)).resize(self.image.size, Image.Resampling.BICUBIC))

    def done(self):
        return self.image.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _stone(art, corners, stone, *, glint=None, flash=0., alpha=255, ink=3.):
    """One crystal: a facet on each side, and the table in the middle."""
    cx = sum(x for x, _ in corners) / 6
    cy = sum(y for _, y in corners) / 6
    table = [_mix(p, (cx, cy), .46) for p in corners]
    # Light from the upper left: right top, right, right low, left low, left, left top.
    tones = [stone[2], stone[1], stone[0], stone[1], stone[2], stone[3]]
    white = WHITE[:3]
    art.loop(corners, (*INK[:3], alpha), ink * 2)
    for i, tone in enumerate(tones):
        lit = flash if glint is None else max(flash, .7 * max(0., 1 - abs((glint - i + 3) % 6 - 3)))
        j = (i + 1) % 6
        art.area([corners[i], corners[j], table[j], table[i]], (*(round(v) for v in _mix(tone, white, lit)), alpha))
    # The table is cut across: its upper left half is lit.
    art.area(table, (*(round(v) for v in _mix(stone[2], white, flash)), alpha))
    art.area([table[0], table[3], table[4], table[5]], (*(round(v) for v in _mix(stone[3], white, max(.25, flash))), alpha))
    art.loop(table, (*(round(v) for v in _mix(stone[3], white, .5)), alpha), .9)
    art.loop(corners, (*(round(v) for v in _mix(stone[3], white, .35 + .6 * flash)), alpha), 1.3)


def _heart(art, size, color):
    """The light in the middle of a live crystal."""
    art.area(_cut(size * .78, size * 1.25), (*color, 255))
    art.area(_cut(size * .5, size * .85), WHITE)


def _arrow(way, side, points):
    return [(side * u, v) if way == 0 else (v, side * u) for u, v in points]


def _setting(art, gem, hit, breath):
    """The closed band that an unbreakable gem sits in, and its arrows."""
    def band(r):
        return [(r * math.cos(k * math.tau / 48), r * math.sin(k * math.tau / 48)) for k in range(48)]
    art.loop(band(42), INK, 9.5)
    art.loop(band(42), STEEL_DARK, 6)
    art.loop(band(41), STEEL, 2.6)
    art.line([(41.5 * math.cos(a / 24 * math.pi), 41.5 * math.sin(a / 24 * math.pi)) for a in range(25, 42)],
             WHITE if hit > .9 else STEEL_LIGHT, 1.7)
    # A claw at each corner grips the band.
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        claw = [(r * c - v * s, r * s + v * c) for r, v in ((48.5, 0), (41, 5.2), (31, 0), (41, -5.2))]
        art.loop(claw, INK, 4)
        art.area(claw, STEEL)
        art.area([claw[0], claw[2], claw[3]], STEEL_LIGHT)
    dark, light = (*gem.stone[1], 255), (*(round(v) for v in _mix(gem.stone[3], WHITE[:3], hit)), 255)
    for way in gem.ways:
        for side in (-1, 1):
            push = breath + 1.5 * hit
            head = _arrow(way, side, [(37, -17), (59 + push, 0), (37, 17), (43, 0)])
            art.loop(head, INK, 5)
            art.area(head, dark)
            art.area([head[0], head[1], head[3]], light)
            art.loop(head, (*gem.stone[3], 255), 1.2)


def _shattered(art, gem, t):
    """The crystal comes apart along its facets. Its light goes last."""
    alpha = round(255 * (1 - t) ** 1.2)
    if alpha <= 0:
        return
    art.light(30 * (1 - t), gem.glow, 150 * (1 - t))
    corners = _cut(25, 37)
    for i in range(6):
        j = (i + 1) % 6
        wedge = [corners[i], corners[j], (0, 0)]
        mx, my = (sum(p[k] for p in wedge) / 3 for k in (0, 1))
        size, turn, go = 1 - .55 * t, (.9 if i % 2 else -.7) * t, 1.3 * t
        c, s = math.cos(turn) * size, math.sin(turn) * size
        piece = [(mx * (1 + go) + (x - mx) * c - (y - my) * s, my * (1 + go) + (x - mx) * s + (y - my) * c) for x, y in wedge]
        art.loop(piece, (*INK[:3], alpha), 3)
        art.area(piece, (*gem.stone[(3, 1, 0, 1, 2, 3)[i]], alpha))
        art.loop(piece, (*WHITE[:3], alpha), .9)
    if gem.ways:
        for k in range(6):
            r = 42 + 10 * t
            a = k * math.tau / 6 + .25 * t
            arc = [(r * math.cos(a + d * .11), r * math.sin(a + d * .11)) for d in range(-3, 4)]
            art.line(arc, (*INK[:3], alpha), 8 * (1 - .5 * t))
            art.line(arc, (*STEEL[:3], alpha), 4 * (1 - .5 * t))
    left = 8 * (1 - t)
    art.area(_cut(left * .8, left * 1.3), (*WHITE[:3], alpha))


def render_frame(gem: Gem, animation: str, index: int, count: int) -> Image.Image:
    art = _Art()
    if animation == "death":
        _shattered(art, gem, index / max(1, count - 1))
        return art.done()
    turn = index * math.tau / max(1, count)
    pulse = .5 + .5 * math.sin(turn)
    hurt = animation == "hurt"
    hit = 1 - index / max(1, count - 1) if hurt else 0.
    art.light(44 + 3 * pulse, gem.glow, 70 + 30 * pulse + 90 * hit)
    if gem.ways:
        _setting(art, gem, hit, 0. if hurt else 1.2 * pulse)
        if hurt:
            # Streaks of speed on its ways.
            for way in gem.ways:
                for side in (-1, 1):
                    for v, far in ((-24, 50), (24, 50)):
                        art.line(_arrow(way, side, [(34, v), (34 + (far - 34) * (.4 + .6 * hit), v)]), (*WHITE[:3], round(230 * hit)), 2)
    else:
        # Two shards grow from behind it, and three chips circle it.
        spread = 4 * hit
        _stone(art, _cut(10.5, 24, -21 - spread, 12, -.62), gem.stone, flash=hit)
        _stone(art, _cut(9, 20, 21 + spread, 14, .7), gem.stone, flash=hit)
        for k in range(3):
            a = turn / 3 + k * math.tau / 3 - math.pi / 2
            r = 45 + 4 * hit
            _stone(art, _cut(3.6, 6, r * math.cos(a), r * math.sin(a) * .92, a), gem.stone, ink=1.6)
    corners = _cut(24, 38)
    # A glint goes round the facets one time in each turn of the row.
    _stone(art, corners, gem.stone, glint=None if hurt else index * 6 / count, flash=.75 * hit)
    _heart(art, 8.5 + 1.2 * pulse + 3 * hit, gem.stone[3])
    if not gem.ways:
        # The flaws of a stone that breaks: hair lines, then open cracks.
        width, color = (2.2, WHITE) if hurt else (.9, (*WHITE[:3], 190))
        art.line([(-13, -25), (-8, -17), (-12, -11), (-7, -4)], color, width)
        art.line([(17, 3), (10, 9), (12, 16), (5, 25)], color, width)
        if hurt:
            art.line([(12, -20), (6, -14), (9, -8)], color, width)
    return art.done()


def target(gem: Gem) -> dict:
    metadata = {
        "actor": {"character_id": gem.name, "display_name": gem.title},
        "body": {"body_plan": "Amorphous", "body_kind": "Floating", "mass_class": "Heavy" if gem.ways else "Light",
                 "traits": ["spectral", "math", "anchored" if gem.ways else "floating"], "locomotion_hint": "Float"},
        "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
        "tags": ["math", "spectral", "boss_part"],
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
    }

    def render(out_dir: str | Path, **opts) -> list[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(target=gem.name, rows=ROWS, render_fn=lambda *frame: render_frame(gem, *frame),
            out_dir=out_dir, frame_size=opts.get("frame_size", FRAME_SIZE), auto_crop=False,
            actor_metadata=metadata, animation_key_map={row: row for row, _, _ in ROWS},
            body_metrics_fn=lambda w, h: body_metrics_for_box(BODY, w, h))
        return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")]

    return {"render": render, "actor_metadata": metadata}
