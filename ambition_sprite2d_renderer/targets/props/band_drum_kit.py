"""The drum kits: the bossofthegame's band (``docs/planning/game/final-boss.md``),
the Hobford inn and Quine.

A kit is a prop, not part of a body: a drummer plays it in the ``band_drums``
row, sat on its throne with a stick in each fist
(``targets/characters/_band_instruments.py``). The drummer sits side-on, so the
kit does too, and the game draws it BEHIND the drummer: the throne is under
them, and the snare and the hi-hat are at the tips of the sticks, clear of the
knees. It is a right-handed kit, and the audience is at the drummer's left:
the hi-hat and the snare are on the near side, the floor tom and the ride are
on the far side, and the bass drum runs from the pedal under the foot to the
head with the maker's name. Every head and cymbal leans toward the drummer.

One ``Kit`` describes one set: its colours, its maker, and the drums it has.
Lengths are centimetres, at the scale of a character's sheet. ``u`` is the
distance ahead of the drummer, who faces left.

Animations: ``idle`` (one frame) and ``played`` (the cymbals shake, the
heads flash on the beat). No drop shadows: the game draws them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from ...authoring.draw_recorder import rasterize_svg
from ...chargen.drawkit import Ctx
from ...chargen.geometry import VIEW_BY_KEY
from ...chargen.svgout import Canvas, Paint
from ..characters import _art_cast_kit as K
from ..characters._band_instruments import WALNUT, Strap, draw_bass, draw_guitar, draw_triangle
from .art_props import _publisher
from .math_town_interiors import LETTERS

RGBA = Tuple[int, int, int, int]

SCALE = 1.5
SIZE_CM = (196.0, 164.0)
FRAME = (int(SIZE_CM[0] * SCALE), int(SIZE_CM[1] * SCALE))
FLOOR = SIZE_CM[1] - 2.0
THRONE = 170.0
ROWS: List[Tuple[str, int, int]] = [("idle", 1, 1000), ("played", 4, 85)]

# (ahead, height) of what the sticks strike, and of the seat.
SNARE = (75.0, 58.0)
HIHAT = (90.0, 78.0)
SEAT_AT = (0.0, 41.0)

CHROME = (205, 210, 220, 255)
CHROME_DARK = (120, 126, 140, 255)
HEAD_DARK = (36, 30, 44, 255)
BRASS = (226, 182, 82, 255)
BRASS_DARK = (168, 124, 40, 255)
SEAT = (58, 48, 68, 255)
FLASH = (255, 236, 170, 255)


@dataclass(frozen=True)
class Kit:
    """One set of drums."""

    shell: RGBA
    head: RGBA = (238, 232, 218, 255)
    bass_head: RGBA = (49, 43, 59, 255)
    metal: RGBA = CHROME
    metal_dark: RGBA = CHROME_DARK
    # Written across the bass drum over a large zero. A kit with a maker must
    # never be placed mirrored.
    maker: str = ""
    ink: RGBA = (74, 30, 92, 255)
    bass_radius: float = 40.0
    # (ahead, height of the head, radius, depth) of each rack tom.
    toms: Tuple[Tuple[float, float, float, float], ...] = ((88.0, 105.0, 14.0, 18.0), (118.0, 107.0, 15.0, 20.0))
    # (ahead, height, radius, tilt) of each cymbal on its own stand.
    cymbals: Tuple[Tuple[float, float, float, float], ...] = ((64.0, 124.0, 22.0, 8.0), (140.0, 142.0, 25.0, 12.0))
    floor_tom: bool = True


def _x(ahead: float) -> float:
    return THRONE - ahead


def _y(height: float) -> float:
    return FLOOR - height


def _tube(f: K.Frame, k: Kit, points, width=2.6) -> None:
    f.limb(points, width + 1.4, HEAD_DARK)
    f.limb(points, width, k.metal_dark, body=False)
    f.ink([(x - .5, y - .3) for x, y in points], .9, k.metal)


def _stand(f: K.Frame, k: Kit, x: float, top: float, spread=11.0) -> None:
    _tube(f, k, [(x, top), (x, FLOOR - 8)])
    for dx in (-spread, spread):
        _tube(f, k, [(x, FLOOR - 15), (x + dx, FLOOR - 1.5)], 2.2)
    f.limb([(x, (top + FLOOR) * .5 - 1.5), (x, (top + FLOOR) * .5 + 1.5)], 4.6, k.metal_dark)


def _cymbal(f: K.Frame, x: float, y: float, r: float, tilt: float, shake: float) -> None:
    a = math.radians(tilt + shake)
    ca, sa = math.cos(a), math.sin(a)
    def at(px, py):
        return (x+px*ca-py*sa, y+px*sa+py*ca)
    def ring(radius, aspect=.22, dy=0.0):
        return [at(radius*math.cos(math.tau*j/48), radius*aspect*math.sin(math.tau*j/48)+dy) for j in range(48)]
    f.poly(ring(r,dy=1.5), BRASS_DARK)
    f.poly(ring(r), BRASS)
    f.poly(ring(r*.88), (236,195,99,255), body=False)
    for k in (.86,.68,.49):
        pts=ring(r*k)
        f.ink(pts+pts[:1],.65,BRASS_DARK)
    f.poly(ring(r*.21,aspect=.37,dy=-1.0), (247,210,124,255), body=False)
    f.ink([at(-r*.88,0),at(-r*.58,-r*.11),at(-r*.25,-r*.15)], .9, (255,231,158,255))
    f.ellipse(x, y - 1.6, 2.0, 1.6, HEAD_DARK)


def _drum(f: K.Frame, k: Kit, x: float, y: float, r: float, depth: float, tilt: float, flash: float) -> None:
    """A drum seen from a little above. ``tilt`` turns its head toward the
    drummer, degrees."""
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)
    ry = r * .27

    def at(px, py):
        return (x + px * ca - py * sa, y + px * sa + py * ca)

    def arc(dy, lo=0, hi=180, rx=r, ey=ry):
        return [at(rx * math.cos(math.radians(d)), dy + ey * math.sin(math.radians(d))) for d in range(lo, hi + 1, 6)]

    def band(lo, hi, fill):
        top = arc(0.0, lo, hi)
        f.poly(top + arc(depth, lo, hi)[::-1], fill, body=False)

    f.poly(arc(0.0, 180, 360) + arc(depth, 0, 180), k.shell)
    band(0, 54, K.shade(k.shell, .68))
    band(120, 144, K.shade(k.shell, 1.25))
    for d in (24, 66, 114, 156):
        px, py = r * math.cos(math.radians(d)), ry * math.sin(math.radians(d))
        f.limb([at(px, py + depth * .25), at(px, py + depth * .75)], 1.8, k.metal, body=False)
    f.ink(arc(depth), 2.6, k.metal_dark)
    f.ink(arc(depth - .8), 1.2, k.metal)
    f.poly(arc(0.0, 0, 360, r + .8, ry + .9), HEAD_DARK)
    f.poly(arc(0.0, 0, 360), k.metal, body=False)
    f.poly(arc(0.0, 0, 360, r - 1.8, ry - 1.1), FLASH if flash else k.head, body=False)


def _maker(f: K.Frame, k: Kit, cx: float, cy: float, width: float) -> None:
    """The maker's name across the bass drum, over a large zero."""
    unit = width / (5.6 * len(k.maker) - 1.6)
    left, top = cx - width / 2, cy - 15.0
    for i, letter in enumerate(k.maker):
        for path in LETTERS[letter]:
            f.ink([(left + (5.6 * i + px) * unit, top + py * unit * 1.7) for px, py in path], 1.7, k.ink)
    f.ink([(cx + 7.0 * math.cos(math.tau * j / 40), cy + 14.0 + 10.5 * math.sin(math.tau * j / 40)) for j in range(42)], 3.4, k.ink)


def _bass(f: K.Frame, k: Kit, ahead: float) -> None:
    r = k.bass_radius
    rx, depth = r * .84, 30.0
    cx, cy = _x(ahead), _y(r + 2.0)
    side = [math.radians(d) for d in range(-90, 91, 6)]

    def rim(dx, lo=-90, hi=90, grow=0.0):
        return [(cx + dx + (rx + grow) * math.cos(math.radians(d)), cy + (r + grow) * math.sin(math.radians(d))) for d in range(lo, hi + 1, 6)]

    # The shell runs back from the head toward the drummer.
    f.poly(rim(0.0) + rim(depth)[::-1], k.shell)
    f.poly([(cx, cy - r)] + rim(depth) + [(cx, cy + r)], k.shell)
    f.poly(rim(0.0, 30, 90) + rim(depth, 30, 90)[::-1], K.shade(k.shell, .68), body=False)
    f.poly(rim(0.0, -72, -48) + rim(depth, -72, -48)[::-1], K.shade(k.shell, 1.25), body=False)
    f.ink(rim(depth), 3.4, HEAD_DARK)
    f.ink(rim(depth), 1.8, k.metal)
    for d in (-60, -20, 20, 60):
        x, y = cx + rx * math.cos(math.radians(d)), cy + r * math.sin(math.radians(d))
        f.limb([(x + 5, y), (x + depth - 5, y)], 1.8, k.metal, body=False)
    for dx in (-1, 1):
        _tube(f, k, [(cx + dx * rx * .74, cy + r * .6), (cx + dx * rx * 1.02, FLOOR - 1.5)], 2.4)
    f.ellipse(cx, cy, rx + 1, r + 1, HEAD_DARK)
    f.ellipse(cx, cy, rx, r, K.shade(k.shell, .85), body=False)
    f.ellipse(cx, cy, rx - 3.2, r - 3.2, HEAD_DARK, body=False)
    f.ellipse(cx, cy, rx - 4.2, r - 4.2, k.bass_head, body=False)
    shine = K.shade(k.bass_head, 1.5 if sum(k.bass_head[:3]) < 380 else 1.06)
    f.ink([(cx + (rx - 7.5) * math.cos(math.radians(d)), cy + (r - 7.5) * math.sin(math.radians(d))) for d in range(200, 262, 5)], 1.6, shine)
    for j in range(8):
        a = math.tau * (j + .5) / 8
        f.limb([(cx + (rx - q) * math.cos(a), cy + (r - q) * math.sin(a)) for q in (-.4, 4.0)], 2.6, k.metal, body=False)
    if k.maker:
        _maker(f, k, cx, cy, 1.66 * (rx - 5))


def _draw(k: Kit, i: int, played: bool):
    f = K.ScaledFrame(FRAME, SCALE, (0.0, 0.0))
    # The sticks strike in turn, two frames apart.
    snare_hit, hat_hit = played and i == 2, played and i == 0
    shake = (0.0, 4.0, 0.0, -4.0)[i] if played else 0.0
    for ahead, height, r, tilt in k.cymbals:
        _stand(f, k, _x(ahead), _y(height))
        _cymbal(f, _x(ahead), _y(height), r, tilt, shake)
    if k.floor_tom:
        for dx in (-15, 15):
            _tube(f, k, [(_x(50) + dx, _y(34)), (_x(50) + dx * 1.1, _y(3))], 2.2)
        _drum(f, k, _x(50), _y(64), 18.0, 30.0, 4.0, 0.0)
    ahead_bass = 129.0
    post = (_x(ahead_bass - 26), _y(k.bass_radius * 2 + 9))
    _tube(f, k, [(post[0], _y(k.bass_radius * 2)), post], 3.4)
    for ahead, height, r, depth in k.toms:
        _tube(f, k, [post, (_x(ahead), _y(height - depth * .6))], 3.0)
    # The toms are on the shell, behind the head that faces the audience.
    for ahead, height, r, depth in k.toms:
        _drum(f, k, _x(ahead), _y(height), r, depth, 12.0, 0.0)
    _bass(f, k, ahead_bass)
    # The pedal, under the drummer's foot, and its beater on the bass drum.
    f.limb([(_x(44), _y(2)), (_x(66), _y(3.5))], 3.6, k.metal_dark)
    _tube(f, k, [(_x(66), _y(3)), (_x(68), _y(26))], 2.0)
    f.ellipse(_x(69), _y(28), 3.4, 3.4, k.head)
    hx, hy = _x(HIHAT[0]), _y(HIHAT[1])
    _stand(f, k, hx, hy - 8, spread=9)
    _cymbal(f, hx, hy + 3, 14, 0, 0)
    _cymbal(f, hx, hy + (2 if hat_hit else 0), 14, 0, 0)
    sx, sy = _x(SNARE[0]), _y(SNARE[1])
    _stand(f, k, sx, sy + 12, spread=12)
    _tube(f, k, [(sx - 13, sy + 11), (sx, sy + 21), (sx + 13, sy + 11)], 2.2)
    _drum(f, k, sx, sy, 16.0, 11.0, 4.0, float(snare_hit))
    tx, ty = _x(SEAT_AT[0]), _y(SEAT_AT[1])
    _stand(f, k, tx, ty + 4, spread=13)
    f.poly([(tx - 17, ty + 2), (tx + 17, ty + 2), (tx + 15, ty + 9), (tx - 15, ty + 9)], K.shade(SEAT, .7))
    f.ellipse(tx, ty + 2, 17.5, 4.4, SEAT)
    f.ink([(tx - 12, ty), (tx - 4, ty - 1.2), (tx + 6, ty - 1.2)], 1.1, K.shade(SEAT, 1.6))
    return f.finish(width=2.0)


def _at(point: Tuple[float, float]) -> Tuple[float, float]:
    return _x(point[0]) / SIZE_CM[0], _y(point[1]) / SIZE_CM[1]


def _kit(name: str, display: str, k: Kit) -> dict:
    return _publisher(name, display, ROWS, FRAME, lambda anim, i, n: _draw(k, i, anim == "played"),
                      {"foot": (FRAME[0] / 2.0, float(FRAME[1])),
                       "contact:approach": (_at(SEAT_AT)[0], 1.0), "contact:seat": _at(SEAT_AT), "contact:play": _at(SNARE)},
                      "Scenery", ["prop", "scenery", "stage", "band", "instrument"])


KITS: Dict[str, Tuple[str, Kit]] = {
    "band_drum_kit": ("Drum Kit", Kit(shell=(196, 40, 60, 255))),
    "tavern_drum_kit": ("Tavern Drum Kit", Kit(
        shell=(150, 92, 48, 255), head=(232, 214, 178, 255), bass_head=(226, 205, 164, 255), metal=(222, 184, 104, 255),
        metal_dark=(138, 98, 44, 255), bass_radius=36.0, toms=((104.0, 95.0, 16.0, 19.0),),
        cymbals=((138.0, 132.0, 25.0, 12.0),), floor_tom=False)),
    # High Hattie's, at the Wet Whistle.
    "saloon_drum_kit": ("Saloon Drum Kit", Kit(
        shell=(38, 104, 106, 255), head=(238, 226, 200, 255), bass_head=(240, 214, 164, 255), maker="HATTIE", ink=(140, 40, 44, 255),
        metal=(222, 184, 104, 255), metal_dark=(138, 98, 44, 255), bass_radius=40.0, toms=((104.0, 99.0, 16.0, 19.0),),
        cymbals=((138.0, 136.0, 25.0, 12.0),), floor_tom=False)),
    "quine_drum_kit": ("Maclaurin Drum Kit", Kit(
        shell=(38, 128, 140, 255), bass_head=(244, 238, 224, 255), maker="MACLAURIN", bass_radius=43.0)),
    "twin_primes_drum_kit": ("Composite Drum Kit", Kit(
        shell=(232, 190, 58, 255), bass_head=(47, 168, 159, 255), head=(246, 239, 220, 255), bass_radius=38.0)),
}
TARGETS: Dict[str, dict] = {name: _kit(name, display, k) for name, (display, k) in KITS.items()}

GUITAR_FRAME = (212, 76)
BASS_FRAME = (260, 84)
TRIANGLE_FRAME = (86, 92)


def _paint_to_image(paint, size):
    width, height = size
    paths = "".join(f'<path d="{e.d}" fill="{e.fill}" stroke="{e.stroke}" stroke-width="{e.width}" '
                    f'stroke-linejoin="round" stroke-linecap="{e.cap}" opacity="{e.opacity}" />' for e in paint.els)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{paths}</svg>'
    return rasterize_svg(svg, size)


def _loose_guitar():
    canvas = Canvas(2, (48, 38))
    ctx = Ctx(fig=None, view=VIEW_BY_KEY["front"], cv=canvas)
    paint = Paint(canvas)
    strap = Strap((0, 0, 0), (1, 0, 0), (0, 1, 0), (0.55, -0.35, 1))
    draw_guitar(ctx, paint, strap, 1.0)
    return _paint_to_image(paint, GUITAR_FRAME)


def _loose_bass():
    canvas = Canvas(2, (56, 42))
    ctx = Ctx(fig=None, view=VIEW_BY_KEY["front"], cv=canvas)
    paint = Paint(canvas)
    strap = Strap((0, 0, 0), (1, 0, 0), (0, 1, 0), (0.55, -0.35, 1))
    draw_bass(ctx, paint, strap, 1.0, WALNUT)
    return _paint_to_image(paint, BASS_FRAME)


def _loose_triangle():
    paint = Paint(Canvas(3.4, (43, 5)))
    draw_triangle(paint, 0, 0, 1.0)
    paint.line([(11, 4), (11, 21)], "#5d6270", 1.8, fixed=True)
    paint.line([(11, 4), (11, 21)], "#d4d7de", 0.9, fixed=True)
    return _paint_to_image(paint, TRIANGLE_FRAME)


TARGETS.update({
    "band_guitar": _publisher("band_guitar", "Electric Guitar", [("idle", 1, 1000)], GUITAR_FRAME,
                              lambda *_: _loose_guitar(), {}, "Pickup", ["instrument"]),
    "band_bass": _publisher("band_bass", "Bass Guitar", [("idle", 1, 1000)], BASS_FRAME,
                            lambda *_: _loose_bass(), {}, "Pickup", ["instrument"]),
    "band_triangle": _publisher("band_triangle", "Triangle", [("idle", 1, 1000)], TRIANGLE_FRAME,
                                lambda *_: _loose_triangle(), {}, "Pickup", ["instrument"]),
})
