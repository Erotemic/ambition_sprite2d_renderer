"""Homes of the History dimension that a player can go into: the mammoth bone
hut, the longhouse and the mud-brick house.

Each home has two pictures of one frame. ``<home>`` is the outside, which
`history_europe_props` and `history_asia_props` draw. ``<home>_inside`` is
here: the same outline with the near wall cut away, its fire lit, and its
smoke through the roof. The game shows the outside until a player goes in
(`cover` in `prop_sheets/history.ron`).

A frame pixel is one room unit, and the sheets have two pixels for each.
The floor is six units above the foot of the frame.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

from PIL import ImageChops

from ...authoring.rig import frame_phase
from ..characters import _art_cast_kit as K
from ..characters import _history_europe_kit as E
from . import history_asia_props as asia
from . import history_europe_props as europe
from .art_props import _publisher

Point = Tuple[float, float]
LOOP: List[Tuple[str, int, int]] = [("idle", 8, 110)]
OUTLINE = E.OUTLINE

FLAME = (255, 150, 52, 255)
FLAME_CORE = (255, 226, 134, 255)
EMBER = (214, 74, 34, 255)
SOOT = (44, 32, 28, 255)
POT = (178, 98, 62, 255)
POT_DARK = (126, 64, 42, 255)
FUR = (122, 84, 56, 255)
FUR_LIGHT = (164, 122, 84, 255)
WOOL = (226, 214, 190, 255)
MADDER = (176, 66, 50, 255)
WOAD = (72, 98, 132, 255)
LEAF = (112, 126, 70, 255)
WHEAT = (226, 186, 96, 255)


def _mix(a, b, u: float):
    return tuple(int(round(p + (q - p) * u)) for p, q in zip(a[:3], b[:3])) + (255,)


def _hearth(f: K.Frame, x: float, y: float, t: float, size: float = 1.0) -> None:
    """A ring of stones with a fire in it, and its light on the room."""
    beat = 1.0 + 0.08 * math.sin(math.tau * t) + 0.05 * math.sin(2.0 * math.tau * t + 1.0)
    for r, a in ((62.0, 0.10), (40.0, 0.12), (24.0, 0.16)):
        f.ellipse(x, y - 14.0 * size, r * size * beat, r * 0.8 * size * beat, K.alpha(FLAME, a), body=False)
    for side in (-1.0, 1.0):
        f.limb([(x - side * 13.0 * size, y - 2.0), (x + side * 7.0 * size, y - 9.0 * size)], 4.0 * size, E.OAK_DARK)
    for k, (dx, tall, wide) in enumerate(((-8.0, 17.0, 5.0), (8.0, 19.0, 5.0), (0.0, 29.0, 7.0))):
        lean = 3.0 * math.sin(math.tau * (t + k * 0.37))
        h = tall * size * (1.0 + 0.16 * math.sin(math.tau * (2.0 * t + k * 0.29)))
        w = wide * size
        cx = x + dx * size
        for colour, s in ((EMBER, 1.25), (FLAME, 1.0), (FLAME_CORE, 0.52)):
            f.poly([(cx - w * s, y - 4.0), (cx - w * 0.9 * s, y - 4.0 - h * 0.34 * s), (cx + lean * s, y - 4.0 - h * s),
                    (cx + w * 0.9 * s, y - 4.0 - h * 0.34 * s), (cx + w * s, y - 4.0)], colour, body=False)
    for k in range(3):
        u = (t + k / 3.0) % 1.0
        f.dot(x + (k - 1) * 8.0 + 4.0 * math.sin(math.tau * u + k), y - 22.0 * size - 34.0 * u, 1.1 * (1.0 - u) + 0.3, FLAME_CORE)
    for k in range(7):
        f.ellipse(x + (k - 3) * 6.4 * size, y - 2.6, 4.4 * size, 3.6 * size, (142, 134, 128, 255) if k % 2 else (112, 104, 100, 255), body=False)


def _smoke(f: K.Frame, x: float, foot: float, top: float, t: float) -> None:
    """A thread of smoke from the fire up through the roof."""
    for k in range(9):
        u = (t + k) / 9.0
        r = 2.0 + 8.0 * u
        f.ellipse(x + 5.0 * math.sin(u * 9.0 - math.tau * t) * u, foot + (top - foot) * u, r, r * 0.9, K.alpha(europe.SMOKE, 0.34 * (1.0 - u) + 0.05), body=False)


def _jar(f: K.Frame, x: float, y: float, w: float, h: float, colour=POT, band=OUTLINE) -> None:
    f.poly([(x - w * 0.34, y), (x - w * 0.5, y - h * 0.45), (x - w * 0.42, y - h * 0.75), (x - w * 0.24, y - h * 0.9), (x - w * 0.3, y - h),
            (x + w * 0.3, y - h), (x + w * 0.24, y - h * 0.9), (x + w * 0.42, y - h * 0.75), (x + w * 0.5, y - h * 0.45), (x + w * 0.34, y)], colour, body=False)
    f.poly([(x + w * 0.1, y), (x + w * 0.24, y - h * 0.5), (x + w * 0.2, y - h * 0.8), (x + w * 0.42, y - h * 0.75), (x + w * 0.5, y - h * 0.45),
            (x + w * 0.34, y)], _mix(colour, SOOT, 0.3), body=False)
    f.ink([(x - w * 0.47, y - h * 0.58), (x - w * 0.2, y - h * 0.5), (x + w * 0.06, y - h * 0.58), (x + w * 0.3, y - h * 0.5), (x + w * 0.47, y - h * 0.58)], 1.2, band)
    f.ink([(x - w * 0.3, y - h), (x + w * 0.3, y - h)], 1.4, _mix(colour, WOOL, 0.35))


def _bundle(f: K.Frame, x: float, y: float, colour, tall: float = 18.0) -> None:
    """Herbs or grain, tied and hung head down."""
    f.ink([(x, y - 7.0), (x, y)], 1.0, WOOL)
    for k in range(5):
        a = (k - 2) * 2.4
        f.ink([(x, y), (x + a * 0.5, y + tall * 0.6), (x + a, y + tall)], 1.8, colour if k % 2 else _mix(colour, SOOT, 0.25))
    f.ink([(x - 2.2, y + 2.0), (x + 2.2, y + 2.0)], 1.6, MADDER)


def _bed(f: K.Frame, x0: float, x1: float, y: float) -> None:
    """A low bed under furs."""
    f.poly([(x0, y), (x0, y - 13.0), (x1, y - 13.0), (x1, y)], E.OAK_DARK, body=False)
    f.poly([(x0, y - 10.0), (x0, y - 14.0), (x1, y - 14.0), (x1, y - 10.0)], E.OAK, body=False)
    top = [(x0 - 2.0, y - 13.0), (x0 + 4.0, y - 22.0), ((x0 + x1) / 2.0, y - 24.0), (x1 - 8.0, y - 21.0), (x1 + 2.0, y - 12.0)]
    hem = [(x1 - (x1 - x0) * k / 10.0, y - (4.0 if k % 2 else 8.0)) for k in range(11)]
    f.poly(top + hem, FUR, body=False)
    for k in range(int((x1 - x0) / 6.0)):
        x = x0 + 4.0 + k * 6.0
        f.ink([(x, y - 17.0 - (k % 3)), (x + 2.0, y - 13.0)], 1.0, FUR_LIGHT)
    f.ellipse(x1 - 10.0, y - 24.0, 10.0, 5.0, WOOL, body=False)


def _within(f: K.Frame) -> None:
    """Keep the light of the fire in the walls."""
    f.image.putalpha(ImageChops.darker(f.image.getchannel("A"), f.silhouette))


def _light(f: K.Frame, x: float, y: float) -> None:
    """The warmth of the fire on a back wall, and the dark in its corners."""
    for r, a in ((150.0, 0.06), (112.0, 0.07), (78.0, 0.08)):
        f.ellipse(x, y, r, r * 0.72, K.alpha(FLAME, a), body=False)


# ---------------------------------------------------------------------------
# The mammoth bone hut.
# ---------------------------------------------------------------------------


def _dome(rx: float, ry: float, n: int = 40) -> List[Point]:
    return [(160.0 + rx * math.cos(math.pi + math.pi * k / n), 250.0 + ry * math.sin(math.pi + math.pi * k / n)) for k in range(n + 1)]


def _mammoth_inside(anim: str, i: int, n: int):
    del anim
    t = frame_phase(i, n, loop=True)
    f = K.Frame(europe.HUT_FRAME)
    foot = 250.0
    # The cut edge: the hides, then the jawbones that hold them down.
    f.poly(_dome(124.0, 184.0), europe.HIDE)
    f.poly([(34.0, 198.0), (286.0, 198.0), (286.0, foot), (34.0, foot)], europe.BONE_SHADE)
    for side in (-1.0, 1.0):
        for k in range(4):
            y = 205.0 + k * 12.0
            f.poly([(160.0 + side * 125.0, y), (160.0 + side * 116.0, y - 3.0), (160.0 + side * 112.0, y + 4.0), (160.0 + side * 124.0, y + 8.0)], europe.BONE, body=False)
    back = _dome(112.0, 172.0)
    f.poly(back, (118, 82, 58, 255), body=False)
    _light(f, 160.0, 190.0)
    # The seams of the hides, and the ribs that carry them.
    for k in range(1, 8):
        a = math.pi + math.pi * k / 8.0
        pts = [(160.0 + 112.0 * u * math.cos(a), 250.0 - 172.0 * (1.0 - (1.0 - u) * 0.02) * (1.0 - u * u * 0.999) ** 0.5) for u in (0.1, 0.4, 0.7, 0.9, 0.99)]
        f.ink(pts, 1.1, K.alpha(SOOT, 0.55))
    for side in (-1.0, 1.0):
        for bx, top, w in ((104.0, 122.0, 9.0), (66.0, 96.0, 8.0)):
            E.taper(f, [(160.0 + side * bx, foot), (160.0 + side * (bx - 1.0), 178.0), (160.0 + side * (bx - 18.0), (178.0 + top) / 2.0 - 8.0),
                        (160.0 + side * (bx * 0.4), top - 14.0)], w, 3.5, europe.BONE)
    f.ellipse(160.0, 72.0, 17.0, 5.0, europe.BONE)
    f.ellipse(160.0, 72.0, 11.0, 3.0, (196, 206, 212, 255), body=False)
    # A mammoth and two hunters, painted on the hide in ochre.
    ochre = K.alpha(E.OCHRE_RED, 0.95)
    f.poly([(112.0, 164.0), (113.0, 150.0), (119.0, 143.0), (126.0, 137.0), (133.0, 141.0), (143.0, 144.0), (147.0, 164.0), (142.0, 164.0), (140.0, 156.0),
            (124.0, 156.0), (123.0, 164.0), (118.0, 164.0), (117.0, 157.0)], ochre, body=False)
    f.ink([(114.0, 148.0), (108.0, 156.0), (109.0, 164.0), (105.0, 166.0)], 2.2, ochre)
    f.ink([(116.0, 155.0), (108.0, 160.0), (101.0, 156.0)], 1.4, europe.BONE)
    for x in (190.0, 203.0):
        f.dot(x, 143.0, 2.0, ochre)
        f.ink([(x, 145.0), (x, 154.0), (x - 3.0, 162.0)], 1.5, ochre)
        f.ink([(x, 154.0), (x + 3.0, 162.0)], 1.5, ochre)
        f.ink([(x - 7.0, 151.0), (x + 7.0, 145.0)], 1.0, ochre)
    # A line from rib to rib, with meat and fish on it to dry.
    f.ink([(88.0, 128.0), (124.0, 125.0), (160.0, 128.0), (196.0, 125.0), (232.0, 128.0)], 1.2, WOOL)
    for k, x in enumerate((104.0, 122.0, 196.0, 214.0)):
        sway = 0.8 * math.sin(math.tau * t + k)
        f.poly([(x - 3.0, 127.0), (x + 3.0, 127.0), (x + 4.0 + sway, 141.0), (x + sway, 146.0), (x - 4.0 + sway, 140.0)], (146, 62, 48, 255), body=False)
        f.ink([(x - 1.0, 129.0), (x + sway, 143.0)], 1.0, (206, 128, 100, 255))
    # The floor: beaten earth, a bed of furs, the tools, a drum of a skull.
    f.poly([(48.0, 244.0), (272.0, 244.0), (272.0, foot), (48.0, foot)], europe.EARTH_DARK, body=False)
    _bed(f, 196.0, 250.0, 246.0)
    f.poly([(62.0, 246.0), (62.0, 234.0), (92.0, 232.0), (94.0, 246.0)], (128, 120, 114, 255), body=False)
    for k, (x, a) in enumerate(((66.0, -3.0), (74.0, 2.0), (83.0, 5.0))):
        f.poly([(x, 233.0), (x + 3.0, 222.0 + k), (x + 6.0 + a * 0.2, 233.0)], (84, 88, 100, 255), body=False)
        f.ink([(x + 3.0, 224.0 + k), (x + 3.0, 232.0)], 0.8, (158, 164, 176, 255))
    for x, lean in ((57.0, 4.0), (62.0, 9.0)):
        f.limb([(x, 246.0), (x + lean, 176.0)], 2.2, E.OAK, body=False)
        f.poly([(x + lean - 3.0, 178.0), (x + lean + 0.5, 165.0), (x + lean + 3.5, 178.0)], (84, 88, 100, 255), body=False)
    _hearth(f, 160.0, 248.0, t, 1.0)
    _within(f)
    _smoke(f, 160.0, 210.0, 72.0, t)
    europe._smoke(f, 160.0, 66.0, t, rise=50.0)
    return _finish(f)


# ---------------------------------------------------------------------------
# The longhouse.
# ---------------------------------------------------------------------------


def _longhouse_inside(anim: str, i: int, n: int):
    del anim
    t = frame_phase(i, n, loop=True)
    f = K.Frame(europe.LONGHOUSE_FRAME)
    foot = 250.0
    f.poly([(14.0, 168.0), (40.0, 49.0), (344.0, 49.0), (370.0, 168.0)], E.THATCH)
    f.poly([(30.0, 160.0), (354.0, 160.0), (354.0, foot), (30.0, foot)], europe.DAUB_SHADE)
    # The cut ends of the straw.
    for k in range(30):
        for side in (0, 1):
            u = k / 29.0
            x, y = (14.0 + 26.0 * u, 168.0 - 119.0 * u)
            a, b = (x + 1.0, y), (x + 12.0, y - 2.0)
            if side:
                a, b = (384.0 - a[0], a[1]), (384.0 - b[0], b[1])
            f.ink([a, b], 0.9, E.THATCH_SHADE)
    # The back of the house: the roof's underside, and the wall under it.
    roof = [(34.0, 162.0), (54.0, 62.0), (330.0, 62.0), (350.0, 162.0)]
    f.poly(roof, (96, 68, 44, 255), body=False)
    for k in range(14):
        x = 54.0 + k * 276.0 / 13.0
        u = (x - 192.0) / 138.0
        f.ink([(x, 62.0), (x + 18.0 * u, 162.0)], 2.6, E.OAK_DARK)
        f.ink([(x + 1.0, 62.0), (x + 1.0 + 18.0 * u, 162.0)], 0.8, E.OAK)
    for y in (88.0, 114.0, 140.0):
        inset = 20.0 * (162.0 - y) / 100.0
        f.ink([(35.0 + inset, y), (349.0 - inset, y)], 1.4, _mix(E.OAK_DARK, E.OAK, 0.4))
    f.poly([(38.0, 162.0), (346.0, 162.0), (346.0, foot), (38.0, foot)], _mix(europe.DAUB, SOOT, 0.42), body=False)
    rng = random.Random("longhouse inside")
    for k in range(26):
        x, y = rng.uniform(44.0, 330.0), rng.uniform(170.0, 236.0)
        f.ink([(x, y), (x + rng.uniform(5.0, 14.0), y + rng.uniform(-1.0, 1.0))], 0.9, K.alpha(europe.DAUB, 0.35))
    _light(f, 206.0, 200.0)
    # The wall plate, the tie beam, and the posts that carry them.
    f.poly([(36.0, 158.0), (348.0, 158.0), (348.0, 166.0), (36.0, 166.0)], E.OAK, body=False)
    f.ink([(37.0, 159.5), (347.0, 159.5)], 1.2, E.OAK_LIGHT)
    for x in (120.0, 262.0):
        f.poly([(x - 5.0, 62.0), (x + 5.0, 62.0), (x + 6.0, foot), (x - 6.0, foot)], E.OAK, body=False)
        f.ink([(x - 3.0, 66.0), (x - 3.5, 246.0)], 1.3, E.OAK_LIGHT)
        f.ink([(x + 3.0, 66.0), (x + 4.0, 246.0)], 1.6, E.OAK_DARK)
        for side in (-1.0, 1.0):
            f.limb([(x + side * 4.0, 188.0), (x + side * 24.0, 164.0)], 4.0, E.OAK_DARK, body=False)
        f.ink([(x - 6.0, 182.0), (x + 6.0, 184.0), (x - 6.0, 187.0), (x + 6.0, 189.0)], 1.2, europe.HIDE)
    for x, colour in ((142.0, WHEAT), (160.0, LEAF), (230.0, WHEAT), (246.0, LEAF)):
        _bundle(f, x, 172.0, colour)
    # The loom, with a cloth half woven and its clay weights.
    f.poly([(50.0, 180.0), (108.0, 180.0), (108.0, 185.0), (50.0, 185.0)], E.OAK_LIGHT, body=False)
    for x in (52.0, 106.0):
        f.limb([(x, 178.0), (x, 248.0)], 3.4, E.OAK, body=False)
    for k in range(12):
        x = 58.0 + k * 3.9
        f.ink([(x, 185.0), (x, 234.0)], 0.8, WOOL)
        if k % 2:
            f.ellipse(x, 236.0, 2.6, 3.4, POT, body=False)
    f.poly([(57.0, 185.0), (103.0, 185.0), (103.0, 211.0), (57.0, 212.0)], WOOL, body=False)
    for y, colour in ((189.0, MADDER), (196.0, WOAD), (203.0, MADDER)):
        f.poly([(57.0, y), (103.0, y), (103.0, y + 3.6), (57.0, y + 3.6)], colour, body=False)
    for k in range(6):
        f.poly([(59.0 + k * 7.6, 196.0), (62.8 + k * 7.6, 199.6), (59.0 + k * 7.6, 199.6)], WHEAT, body=False)
    # The floor, the bed and the stores.
    f.poly([(38.0, 244.0), (346.0, 244.0), (346.0, foot), (38.0, foot)], europe.EARTH_DARK, body=False)
    _bed(f, 278.0, 340.0, 246.0)
    f.poly([(276.0, 197.0), (342.0, 197.0), (342.0, 201.0), (276.0, 201.0)], E.OAK_LIGHT, body=False)
    for x, w, h, c in ((286.0, 11.0, 14.0, POT), (301.0, 13.0, 11.0, POT_DARK), (318.0, 12.0, 17.0, POT), (333.0, 10.0, 11.0, (196, 160, 110, 255))):
        _jar(f, x, 197.0, w, h, c)
    _jar(f, 137.0, 247.0, 23.0, 31.0)
    _jar(f, 158.0, 247.0, 17.0, 21.0, POT_DARK, WOOL)
    f.poly([(228.0, 247.0), (227.0, 239.0), (250.0, 236.0), (252.0, 247.0)], (150, 144, 138, 255), body=False)
    f.ellipse(238.0, 235.5, 6.0, 3.2, (184, 178, 170, 255), body=False)
    # The fire, and the pot that hangs over it from the tie beam.
    f.ink([(202.0, 166.0), (202.0, 198.0)], 1.4, SOOT)
    _hearth(f, 202.0, 248.0, t, 0.9)
    _within(f)
    europe.cut(f, europe.LONGHOUSE_VENT - 13.0, 40.0, europe.LONGHOUSE_VENT + 13.0, 63.0)
    _smoke(f, 202.0, 194.0, 42.0, t)
    # It goes out from under the little roof on each side.
    for side in (-1.0, 1.0):
        for k in range(4):
            u = (t + k / 4.0) % 1.0
            f.ellipse(202.0 + side * (14.0 + 20.0 * u), 41.0 - 34.0 * u * u, 3.0 + 6.0 * u, 2.6 + 5.0 * u, K.alpha(europe.SMOKE, 0.7 * (1.0 - u)), body=False)
    europe.longhouse_vent(f)
    f.poly([(190.0, 199.0), (214.0, 199.0), (217.0, 208.0), (211.0, 217.0), (193.0, 217.0), (187.0, 208.0)], SOOT, body=False)
    f.ink([(189.0, 200.0), (215.0, 200.0)], 2.2, (104, 78, 62, 255))
    f.ink([(192.0, 215.5), (212.0, 215.5)], 1.6, EMBER)
    return _finish(f)


# ---------------------------------------------------------------------------
# The mud-brick house.
# ---------------------------------------------------------------------------


def _mud_inside(anim: str, i: int, n: int):
    del anim
    t = frame_phase(i, n, loop=True)
    f = K.Frame(asia.HUT_FRAME)
    foot = 188.0
    plaster = _mix(asia.MUD, SOOT, 0.32)
    for x0, y0, x1 in ((34.0, 80.0, 176.0), (176.0, 108.0, 232.0)):
        f.poly([(x0, y0), (x1, y0), (x1, foot), (x0, foot)], asia.MUD_LIGHT)
        asia._bricks(f, x0, y0 + 4.0, x1, foot, 9.0, 22.0, colour=asia.MUD_DARK, alpha=0.6)
    f.poly([(41.0, 86.0), (170.0, 86.0), (170.0, foot), (41.0, foot)], plaster, body=False)
    f.poly([(170.0, 114.0), (226.0, 114.0), (226.0, foot), (170.0, foot)], _mix(plaster, SOOT, 0.2), body=False)
    _light(f, 118.0, 150.0)
    # The wall between the rooms: its lintel, over the way through.
    f.poly([(168.0, 86.0), (177.0, 86.0), (177.0, 116.0), (168.0, 116.0)], asia.MUD, body=False)
    f.limb([(166.0, 117.0), (179.0, 117.0)], 3.2, asia.WOOD_DARK, body=False)
    # The roofs: reeds and mud on poles.
    for x0, y0, x1 in ((28.0, 70.0, 182.0), (172.0, 100.0, 238.0)):
        f.poly([(x0, y0), (x1, y0), (x1, y0 + 10.0), (x0, y0 + 10.0)], asia.REED)
        for x in range(int(x0) + 3, int(x1) - 2, 5):
            f.ink([(x, y0 + 1.0), (x + 1.0, y0 + 9.0)], 0.7, asia.REED_DARK)
        f.poly([(x0 + 2.0, y0 - 4.0), (x1 - 2.0, y0 - 4.0), (x1 - 2.0, y0 + 1.0), (x0 + 2.0, y0 + 1.0)], asia.MUD_LIGHT)
        f.limb([(x0 + 8.0, y0 + 13.0), (x1 - 8.0, y0 + 13.0)], 5.0, asia.WOOD, body=False)
        f.ink([(x0 + 8.0, y0 + 11.5), (x1 - 8.0, y0 + 11.5)], 1.0, asia.WOOD_LIGHT)
    # A niche with clay figures in it, and a painted band.
    for k in range(16):
        x = 44.0 + k * 7.8
        f.poly([(x, 104.0), (x + 3.9, 98.0), (x + 7.8, 104.0)], K.alpha(MADDER, 0.75), body=False)
    f.poly([(50.0, 134.0), (50.0, 118.0), (55.0, 112.0), (84.0, 112.0), (89.0, 118.0), (89.0, 134.0)], SOOT, body=False)
    f.ink([(48.0, 134.5), (91.0, 134.5)], 2.2, asia.MUD_LIGHT)
    for x, h in ((58.0, 14.0), (69.0, 17.0), (81.0, 12.0)):
        f.poly([(x - 4.0, 134.0), (x - 2.0, 134.0 - h * 0.6), (x + 2.0, 134.0 - h * 0.6), (x + 4.0, 134.0)], POT, body=False)
        f.dot(x, 134.0 - h * 0.75, 2.4, POT)
        f.ink([(x - 3.0, 134.0 - h * 0.45), (x + 3.0, 134.0 - h * 0.45)], 1.0, WHEAT)
    # Cotton on a line, a mat, a low stool.
    f.ink([(98.0, 108.0), (128.0, 111.0), (164.0, 107.0)], 1.0, WOOL)
    for x, w, c in ((104.0, 14.0, WOOL), (142.0, 16.0, MADDER)):
        sway = 0.8 * math.sin(math.tau * t + x)
        f.poly([(x, 109.5), (x + w, 109.5), (x + w + sway, 130.0), (x + sway, 131.0)], c, body=False)
        f.ink([(x + sway, 126.5), (x + w + sway, 126.0)], 1.2, WOAD)
    f.poly([(41.0, 183.0), (226.0, 183.0), (226.0, foot), (41.0, foot)], asia.MUD_DARK, body=False)
    f.poly([(46.0, 186.0), (50.0, 181.0), (90.0, 181.0), (86.0, 186.0)], asia.REED, body=False)
    for k in range(9):
        f.ink([(50.0 + k * 4.4, 181.5), (47.0 + k * 4.4, 185.5)], 0.8, asia.REED_DARK)
    # The store room: jars of barley, and a basket of cotton.
    _jar(f, 192.0, 185.0, 24.0, 40.0)
    _jar(f, 214.0, 185.0, 18.0, 29.0, POT_DARK, WOOL)
    f.poly([(180.0, 138.0), (224.0, 138.0), (224.0, 141.0), (180.0, 141.0)], asia.WOOD_LIGHT, body=False)
    for k in range(5):
        f.ellipse(189.0 + k * 5.0, 133.0 - (k % 2) * 2.0, 4.0, 3.4, WOOL, body=False)
    f.poly([(184.0, 138.0), (182.0, 132.0), (214.0, 132.0), (212.0, 138.0)], asia.REED_DARK, body=False)
    _hearth(f, 134.0, 186.0, t, 0.72)
    _within(f)
    europe.cut(f, asia.HUT_FLUE - 8.0, 48.0, asia.HUT_FLUE + 8.0, 87.0)
    asia.hut_flue(f, 87.0)
    _smoke(f, 134.0, 156.0, 52.0, t)
    europe._smoke(f, 134.0, 46.0, t, rise=36.0)
    return _finish(f)


def _finish(f: K.Frame):
    return europe.finish_at_two(f)


INSIDES: Dict[str, tuple] = {
    "history_mammoth_bone_hut": ("Mammoth Bone Hut", europe.HUT_FRAME, _mammoth_inside),
    "history_longhouse": ("Longhouse", europe.LONGHOUSE_FRAME, _longhouse_inside),
    "history_mud_hut": ("Mud-Brick House", asia.HUT_FRAME, _mud_inside),
}

TARGETS: Dict[str, dict] = {
    f"{home}_inside": _publisher(f"{home}_inside", f"{title}, Inside", LOOP, (w * 2, h * 2), draw, {"foot": (float(w), h * 2.0)}, "Scenery",
                                 ["prop", "scenery", "history"])
    for home, (title, (w, h), draw) in INSIDES.items()
}
