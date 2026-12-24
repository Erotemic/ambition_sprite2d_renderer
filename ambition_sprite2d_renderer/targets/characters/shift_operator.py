"""The Shift Operator: a ghostly housekeeper of the haunted floors of
Hylbert's Hotel (the Math dimension). When a new guest arrives at the full
hotel, every guest moves from room n to room n + 1: she is the one who moves
them. Her attack is the SHIFT, a shove that pushes you one room along.

Each part is painted in code about its joint, and one ``Pose`` puts the parts
in place, back to front: the PLAQUE TRAIL (she has no feet: a chain of brass
room plaques, 1, 2, 3, ..., swings out under her hem), the far arm, the SKIRT
and its APRON with "+1" on it, the BODICE, the HEAD (a stern face under a mob
cap), the KEY (a skeleton key as long as her arm, with an infinity in its bow
and stairs for its bit), the near arm, and the SHIFT WAVE (>>>).

Rows: ``idle`` 8 and ``walk`` 8 (she drifts and the chain sways),
``attack_side`` 12 (the key goes up (0-5), the shove and its wave (6-8), a slow
recovery (9-11)), ``hurt`` 3, ``death`` 8 (the plaques scatter up and she fades).
She faces right and floats. No drop shadow.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
import math
from pathlib import Path
import sys
from typing import List, Tuple

from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_ink import faded, fill, shape as inked_shape, smooth, soften, stroke
from ...authoring.part_scene import PartScene
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

Point = Tuple[float, float]

TARGET_NAME = "shift_operator"
FRAME_SIZE = (340, 352)
#: Frame pixels in one unit of the pose table, and where its origin is.
Z, ORIGIN = 1.36, (6.0, 4.0)
BODY_BOX = (90, 38, 221, 310)
WAVE_START, WAVE_END = 6, 9
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 8, 120),
    ("walk", 8, 110),
    ("attack_side", 12, 70),
    ("hurt", 3, 90),
    ("death", 8, 110),
]


INK = "#1a1635"
DRESS, DRESS_DARK, DRESS_LIGHT = "#4a5896", "#2b2d62", "#7f97d2"
LINEN, LINEN_SHADE = "#f0f5fb", "#aebfe0"
GHOST, GHOST_SHADE = "#cbe8ea", "#82aec6"
HAIR = "#53407f"
BRASS, BRASS_DARK, BRASS_LIGHT = "#d9a650", "#85592f", "#ffe3a0"
TEAL, TEAL_CORE, HOLLOW = "#6eecd6", "#e4fff8", "#110d26"
shape = partial(inked_shape, edge=INK, w=1.5, unit=Z)


def _frame(p: Point) -> Point:
    """A point of the pose table in the frame."""
    return (p[0] * Z + ORIGIN[0], p[1] * Z + ORIGIN[1])


def _near(value: float, step: float) -> float:
    return round(value / step) * step


def _line(c, points, color, width) -> None:
    c.line([(x * Z, y * Z) for x, y in points], color, width * Z)


def _disk(c, at, r, color, edge=None, w=0.8) -> None:
    c.disk((at[0] * Z, at[1] * Z), r * Z, color, edge, w * Z)


@dataclass(frozen=True)
class Pose:
    """One frame's joint table (frame pixels; arm angles in degrees from
    straight down, positive toward her facing)."""

    centre: Point = (96.0, 74.0)
    lean: float = 6.0
    sway: float = 0.0
    near_arm: Tuple[float, float] = (40.0, 50.0)
    far_arm: Tuple[float, float] = (-20.0, 30.0)
    key_turn: float = 0.0
    wave: float = -1.0
    glow: float = 0.7
    squint: float = 0.0
    scatter: float = 0.0
    fade: float = 1.0


def _along(p: Point, deg: float, length: float) -> Point:
    a = math.radians(deg)
    return (p[0] + math.sin(a) * length, p[1] + math.cos(a) * length)


def _shoulder(pose: Pose, near: bool) -> Point:
    c = pose.centre
    lean = math.radians(pose.lean)
    return (c[0] + 18 * math.sin(lean) + (8 if near else -8), c[1] - 18)


def _arm_points(pose: Pose, near: bool) -> Tuple[Point, Point, Point]:
    shoulder = _shoulder(pose, near)
    upper, lower = pose.near_arm if near else pose.far_arm
    elbow = _along(shoulder, upper, 14.0)
    return shoulder, elbow, _along(elbow, upper + lower, 14.0)


def _key_axis(pose: Pose, hand: Point) -> Tuple[Point, Point, Point]:
    turn = math.radians(10 + pose.key_turn)
    direction = (math.cos(turn), math.sin(turn))
    bow = (hand[0] - direction[0] * 6, hand[1] - direction[1] * 6)
    tip = (hand[0] + direction[0] * 30, hand[1] + direction[1] * 30)
    return bow, tip, direction


def _wave_paths(tip: Point, phase: float):
    for index in range(4):
        travel = 4 + index * 10 + phase * 10
        x, y = tip[0] + travel, tip[1] + 8 + travel * 0.74
        height = 10 - index * 0.8
        yield [(x - 4, y - height), (x + 3, y), (x - 4, y + height)]


# --- parts: units of the pose table, about the joint of the part ------------------

#: Strokes of the digits on her plaques, in a box 4 wide and 6 high.
_DIGITS = {
    1: [(1, 1), (2.4, 0), (2.4, 6)], 2: [(0, 1), (2, 0), (4, 1.5), (0, 6), (4, 6)], 3: [(0, 0), (4, 0), (1.8, 2.6), (4, 4.2), (2, 6), (0, 5.4)],
    4: [(3, 6), (3, 0), (0, 4), (4, 4)], 5: [(4, 0), (0.4, 0), (0, 2.6), (3, 2.4), (4, 4.2), (2, 6), (0, 5.4)], 6: [(3.4, 0), (0.4, 3), (0.4, 5), (2, 6), (3.8, 4.6), (2, 3.2), (0.4, 4.2)],
}


def plaque(c, number: int) -> None:
    """Room ``number``. Each one down the chain is a little smaller."""
    k = 1.25 - 0.09 * number
    def at(points):
        return [(x * k, y * k) for x, y in points]
    shape(c, at([(-9, -6), (9, -6), (11, -3), (11, 4), (9, 7), (-9, 7), (-11, 4), (-11, -3)]), BRASS, [
        fill(at([(-14, 3), (14, 2), (14, 9), (-14, 9)]), BRASS_DARK), ("line", at([(-9, -4.6), (9, -4.6)]), BRASS_LIGHT, 1.3)], w=1.3)
    _line(c, at([(x - 2, y - 2.6) for x, y in _DIGITS[number]]), INK, 1.4)
    for x in (-7.6, 7.6):
        _disk(c, (x * k, 0.6 * k), 1.0, BRASS_DARK)


def skirt(c, sway: float, phase: float) -> None:
    """The bell of her dress, torn to mist at its hem, and the apron over it."""
    def hung(points):
        return [(x + sway * 7.0 * (max(0.0, y) / 54.0) ** 1.5, y) for x, y in points]
    wave = [1.8 * math.sin(phase + 1.3 * k) for k in range(5)]
    teeth = [(33, 46), (27 + wave[0], 60), (21, 50), (13 + wave[1], 63), (6, 52), (-3 + wave[2], 65), (-10, 52), (-19 + wave[3], 62), (-24, 49), (-35 + wave[4], 56), (-31, 42)]
    shape(c, hung([(-28, 40), (28, 40), (20, 54), (-22, 54)]), "#1b1b45", w=1.0)
    outline = smooth([(-9, -3), (-15, 6), (-25, 22), (-31, 42)], closed=False)[::-1]
    shape(c, hung(smooth([(9, -3), (17, 8), (26, 24), (33, 46)], closed=False) + teeth[1:-1] + outline), DRESS, [
        fill(hung([(-12, -6), (-6, 6), (-12, 30), (-14, 66), (-44, 66), (-36, 20)]), DRESS_DARK),
        fill(hung([(14, 4), (24, 20), (31, 44), (25, 46), (18, 22)]), DRESS_LIGHT),
        stroke(hung([(-17, 14), (-22, 34), (-22, 52)]), INK, 0.9), stroke(hung([(20, 16), (24, 34), (22, 50)]), DRESS_DARK, 1.2),
        ("line", hung(teeth), TEAL, 1.8)])
    shape(c, hung(smooth([(-6, -3), (10, -3), (16, 12), (20, 34), (14, 44), (4, 47), (-6, 45), (-11, 34), (-9, 12)])), LINEN, [
        fill(hung([(-14, -4), (-3, 0), (-5, 24), (0, 50), (-16, 50)]), LINEN_SHADE), stroke(hung([(11, 4), (13, 22), (11, 40)]), LINEN_SHADE, 1.2),
        stroke(hung([(-10, 35), (-2, 41), (8, 42), (18, 34)]), LINEN_SHADE, 1.3)], w=1.2)
    for color, w in (("#1f8f92", 2.6), (TEAL, 1.5)):
        _line(c, hung([(-1, 20), (6, 20)]), color, w)
        _line(c, hung([(2.5, 16.5), (2.5, 23.5)]), color, w)
        _line(c, hung([(9, 16.5), (11.5, 14.5), (11.5, 25)]), color, w)


def bodice(c) -> None:
    shape(c, smooth([(-7, -25), (7, -25), (14, -18), (12, -6), (9, 2), (-9, 2), (-12, -6), (-14, -18)]), DRESS, [
        fill([(-18, -26), (-6, -24), (-7, -6), (-6, 4), (-18, 4)], DRESS_DARK), fill([(7, -23), (13, -17), (11, -8), (7, -12)], DRESS_LIGHT)])
    # The bib of the apron, the high collar, and the belt with its little keys.
    shape(c, smooth([(-3, -19), (9, -19), (9, 0), (-5, 0)]), LINEN, [fill([(-8, -20), (0, -19), (-1, 2), (-8, 2)], LINEN_SHADE)], w=1.0)
    shape(c, smooth([(-6, -27), (7, -28), (8, -22), (1, -19), (-7, -22)]), LINEN, [fill([(-9, -28), (-2, -27), (-2, -19), (-9, -20)], LINEN_SHADE)], w=1.0)
    shape(c, [(-10, -3), (11, -3), (11, 1.6), (-10, 1.6)], HAIR, w=1.1)
    shape(c, [(1, -3.6), (6, -3.6), (6, 2.2), (1, 2.2)], BRASS, w=0.8)


def chatelaine(c) -> None:
    for color, w in ((INK, 2.6), (BRASS, 1.2)):
        c.disk((0, 3 * Z), 3.2 * Z, (0, 0, 0, 0), color, w * Z)
        for x in (-4, 0, 4):
            _line(c, [(x * 0.4, 6), (x, 16)], color, w)
            _line(c, [(x, 15), (x + 2.6, 15)], color, w)


def head(c, squint: float) -> None:
    """She has moved an infinite number of guests today and it shows."""
    shape(c, smooth([(-15, -6), (-8, -9), (-6, 4), (-10, 9), (-17, 5)]), HAIR, [stroke([(-15, 2), (-11, -4), (-8, -5)], "#7c66ac", 1.3)])
    shape(c, smooth([(-9, -8), (2, -11), (12, -8), (13.5, 0), (12, 7), (6, 13), (0, 12.5), (-7, 6)]), GHOST, [
        fill([(-12, -10), (-3, -8), (-3, 4), (3, 14), (-12, 12)], GHOST_SHADE), fill([(5, 8), (11, 6), (8, 13), (3, 13)], GHOST_SHADE)])
    open_ = 1.0 - squint
    for x, side in ((2.0, -1), (9.8, 1)):
        c.oval((x * Z, 1.0 * Z), (3.0 if side < 0 else 2.4) * Z, (0.9 + 2.6 * open_) * Z, HOLLOW, None)
        _disk(c, (x + 0.6, 1.2), 0.9 + 0.5 * open_, TEAL)
        _disk(c, (x + 0.6, 1.2), 0.6, TEAL_CORE)
        _line(c, [(x + side * 3.6, -4.8), (x - side * 2.6, -1.9 - 0.8 * open_)], INK, 1.5)
    _line(c, [(7.6, 2), (9, 5), (7.2, 5.4)], GHOST_SHADE, 1.0)
    _line(c, [(3.6, 9.2), (6.6, 8.2), (9.6, 9.0)], INK, 1.2)
    # The mob cap: a puff of linen, a ribbon, a frill round her brow.
    shape(c, smooth([(-13, -8), (-15, -17), (-7, -25), (4, -26), (13, -20), (14, -9), (0, -7)]), LINEN, [
        fill([(-18, -8), (-13, -22), (-5, -24), (-7, -12), (-4, -6)], LINEN_SHADE), stroke([(3, -24), (5, -18), (3, -11)], LINEN_SHADE, 1.2),
        stroke([(9, -21), (10, -16), (8, -11)], LINEN_SHADE, 1.0), stroke([(-14, -10), (0, -9.5), (15, -11)], TEAL, 2.4)])
    frill = [(-17 + k * 2.2, -5.2 + (1.6 if k % 2 else -0.8) - 1.8 * math.sin(math.pi * k / 15)) for k in range(16)]
    shape(c, smooth([(-16, -9), (0, -11.5), (16, -10)], closed=False) + smooth(frill[::-1], closed=False), LINEN, [
        stroke([(-17, -5), (-9, -7.4), (-4, -7.6)], LINEN_SHADE, 3.0),
        *[("line", [(x, y), (x * 0.97, y - 3.0)], LINEN_SHADE, 0.7) for x, y in frill[::2]]], w=1.1)


def upper_arm(c, near: bool) -> None:
    """A puffed sleeve."""
    base, dark, light = (DRESS, DRESS_DARK, DRESS_LIGHT) if near else (DRESS_DARK, INK, DRESS)
    shape(c, smooth([(-6, -3), (0, -6), (7, -3), (8, 5), (5, 12), (4, 16), (-4, 16), (-6, 11), (-8, 4)]), base, [
        fill([(-10, -4), (-3, -4), (-4, 8), (-2, 18), (-10, 18)], dark), stroke([(3, -3), (5, 4), (3, 9)], light, 2.0)], w=1.3)


def lower_arm(c, near: bool) -> None:
    """A thin spectral forearm, a frilled cuff, and long fingers that close."""
    skin, dark = (GHOST, GHOST_SHADE) if near else (GHOST_SHADE, "#5b7fa4")
    shape(c, smooth([(-3, -2), (3, -2), (2.6, 8), (3, 13), (4.6, 18), (3, 22), (-1, 23), (-4, 20), (-3.6, 14), (-2.8, 8)]), skin, [
        fill([(-6, -2), (-0.6, -2), (-1, 12), (-1, 24), (-7, 24)], dark)], w=1.2)
    for x in (-2.0, 0.6, 3.0):
        _line(c, [(x, 17), (x + 0.8, 22)], INK, 0.7)
    for x in (-3.4, 0, 3.4):
        _disk(c, (x, 0.5), 2.4, LINEN if near else LINEN_SHADE, INK, 0.8)


def key(c, charge: float) -> None:
    """The master key, along +x from her fist. It lights up as she winds it."""
    if charge > 0:
        _line(c, [(-8, 0), (32, 0)], TEAL + f"{int(210 * charge):02x}", 11)
        soften(c, 3.2 * Z)
    for color, w in ((INK, 5.4), (BRASS, 3.0)):
        c.disk((-12 * Z, 0), 7.6 * Z, (0, 0, 0, 0), color, w * Z)
        for x in (-14.6, -9.4):
            c.disk((x * Z, 0), 2.3 * Z, (0, 0, 0, 0), color, (w - 1.6) * 0.7 * Z)
    shape(c, [(-5, -2.2), (30, -2.2), (30, 2.0), (28, 2.0), (28, 6), (25, 6), (25, 9), (21.5, 9), (21.5, 12), (17, 12), (17, 2.0), (-5, 2.0)], BRASS, [
        ("line", [(-5, -1.1), (30, -1.1)], BRASS_LIGHT, 1.2), fill([(16, 6), (29, 5), (29, 13), (16, 13)], BRASS_DARK)], w=1.2)
    for x in (-3.5, 0.5):
        shape(c, [(x - 1.2, -3.6), (x + 1.2, -3.6), (x + 1.2, 3.4), (x - 1.2, 3.4)], BRASS_LIGHT, w=0.9)


def chevron(c, points, strength: float) -> None:
    alpha = f"{int(255 * strength):02x}"
    _line(c, points, TEAL + alpha, 4.0)
    soften(c, 1.8 * Z)
    _line(c, points, "#1f8f92" + alpha, 2.8)
    _line(c, points, TEAL + alpha, 2.0)
    _line(c, points, TEAL_CORE + alpha, 0.9)


def aura(c) -> None:
    c.oval((0, 0), 34 * Z, 56 * Z, TEAL + "34", None)
    soften(c, 9.0 * Z)


def plus(c) -> None:
    for color, w in (("#1f8f92", 2.0), (TEAL_CORE, 1.0)):
        _line(c, [(-2.4, 0), (2.4, 0)], color, w)
        _line(c, [(0, -2.4), (0, 2.4)], color, w)


# --- assembly ---------------------------------------------------------------------


def draw_operator(pose: Pose, phase: float) -> Image.Image:
    c = PartScene(sys.modules[__name__], subpixel=True)
    cx, cy = pose.centre
    lean = math.radians(pose.lean)

    def put(name: str, at: Point, degrees: float, paint, *args) -> None:
        with c.part(name, at=_frame(at), degrees=degrees, key=(name, *args)):
            paint(c, *args)

    def arm(near: bool) -> Point:
        side = "near" if near else "far"
        shoulder, elbow, hand = _arm_points(pose, near)
        upper, lower = pose.near_arm if near else pose.far_arm
        put(f"{side}_forearm", elbow, -(upper + lower), lower_arm, near)
        put(f"{side}_sleeve", shoulder, -upper, upper_arm, near)
        return hand

    if pose.fade > 0.02:
        put("aura", (cx, cy + 6), 0.0, aura)
        # The chain: each plaque hangs from the one above and swings after it.
        x, y = cx - 6.0 + pose.sway * 6.0, cy + 60.0
        for number in range(1, 7):
            swing = 0.30 * math.sin(phase - number * 0.75) - 0.16 + 0.22 * pose.sway
            px, py = x, y
            if pose.scatter > 0:
                px += pose.scatter * 26 * math.sin(number * 2.1)
                py -= pose.scatter * (14 + 13 * number)
            put(f"plaque_{number}", (px, py), math.degrees(swing) + 80 * pose.scatter * math.sin(number * 1.7), plaque, number)
            gap = 19.0 - 0.9 * number
            x, y = x + math.sin(swing) * gap, y + math.cos(swing) * gap
        waist = (cx + 4 * math.sin(lean), cy - 4)
        hand = _arm_points(pose, True)[2]
        arm(False)
        put("skirt", waist, pose.lean * 0.25, skirt, _near(pose.sway, 0.2), round(phase / math.tau * 8) % 8 * math.tau / 8)
        put("chatelaine", (waist[0] - 9, waist[1]), -8 * pose.sway + 6 * math.sin(phase * 2), chatelaine)
        put("bodice", waist, pose.lean, bodice)
        put("head", (cx + 24 * math.sin(lean) + 1, cy - 38), pose.lean * 0.35, head, _near(pose.squint, 0.1))
        _bow, tip, way = _key_axis(pose, hand)
        put("key", hand, math.degrees(math.atan2(way[1], way[0])), key, _near(max(0.0, (pose.glow - 0.75) / 0.25), 0.25))
        arm(True)
        if pose.wave >= 0.0:
            for k, points in enumerate(_wave_paths(tip, pose.wave)):
                at = points[1]
                put(f"shift_{k}", at, 0.0, chevron, tuple((round(x - at[0], 2), round(y - at[1], 2)) for x, y in points),
                    _near((1.0 - pose.wave * 0.22) * (1.0 - k * 0.13), 0.05))
    if pose.scatter > 0:
        fade = _near(pose.fade, 0.125)
        c.ops = [replace(d, image=faded(d.image, fade), raster_key=(d.raster_key, fade)) for d in c.ops] if fade < 1.0 else c.ops
        for k in range(12):
            rise = pose.scatter * (24 + (k * 13) % 34)
            put(f"plus_{k}", (cx - 34 + (k * 29) % 70, cy + 74 - (k * 37) % 90 - rise), 0.0, plus)
    return c.finish()


def _pose_for(animation: str, i: int, n: int) -> Tuple[Pose, float]:
    t = i / max(1, n)
    u = i / max(1, n - 1)
    w = math.sin(t * math.tau)
    base = Pose(centre=(96.0, 74.0 + 2.5 * w), sway=0.4 * w, near_arm=(40.0 + 4 * w, 50.0), glow=0.65 + 0.2 * w)
    if animation == "idle":
        return base, t * math.tau
    if animation == "walk":
        return replace(base, lean=16.0, sway=-0.8, centre=(96.0 + 2 * w, 74.0), near_arm=(55.0, 40.0)), t * math.tau * 1.5
    if animation == "attack_side":
        if i < WAVE_START:
            k = i / (WAVE_START - 1)
            dip = max(0.0, 3.0 * k - 2.0)
            return replace(base, centre=(96.0, 74.0 + 9.0 * dip), lean=6.0 - 12 * k,
                           near_arm=(40.0 + 70 * k, 50.0 - 30 * k), key_turn=-60.0 * k,
                           glow=0.7 + 0.3 * k, squint=0.3 * k), t * math.tau
        if i < WAVE_END:
            k = (i - WAVE_START) / (WAVE_END - WAVE_START - 1)
            return replace(base, lean=12.0 + 8 * k, centre=(100.0 + 4 * k, 89.0 + 5 * k),
                           near_arm=(60.0 - 8 * k, -20.0 - 8 * k), key_turn=43.0 + 9 * k,
                           wave=k, glow=1.0, squint=0.4, sway=-1.0), t * math.tau
        k = (i - WAVE_END) / (n - WAVE_END - 1)
        return replace(base, lean=20.0 - 14 * k, centre=(104.0 - 8 * k, 94.0 - 20.0 * k),
                       near_arm=(52.0 - 12 * k, -28.0 + 78 * k), key_turn=52.0 * (1 - k),
                       glow=0.4 + 0.3 * k), t * math.tau
    if animation == "hurt":
        k = 1.0 - u
        return replace(base, lean=-14.0 * k + 6, centre=(92.0 - 3 * k, 74.0), squint=0.9, glow=1.0, far_arm=(-60.0 * k - 20, 40.0)), t * math.tau
    if animation == "death":
        return replace(base, scatter=u, fade=1.0 - u, squint=1.0, glow=1.0 - u), t * math.tau
    raise ValueError(f"{TARGET_NAME}: no row {animation!r}")


def render_frame(animation: str, frame_index: int, nframes: int) -> Image.Image:
    return draw_operator(*_pose_for(animation, frame_index, nframes))


ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Shift Operator"},
    "body": {
        "body_plan": "Humanoid",
        "body_kind": "Entity",
        "mass_class": "Light",
        "traits": ["spectral", "ghost", "housekeeper", "math", "floating"],
        "locomotion_hint": "Float",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["math", "spectral", "enemy", "hylberts_hotel"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}


def _wave_hitbox():
    """Sample the lane between the first and last chevrons."""
    frame_count = next(count for row, count, _ in ROWS if row == "attack_side")
    frames = []
    for frame in range(frame_count):
        pose, _ = _pose_for("attack_side", frame, frame_count)
        polygon = []
        if pose.wave >= 0.0:
            _, _, hand = _arm_points(pose, near=True)
            _, tip, _ = _key_axis(pose, hand)
            paths = tuple(_wave_paths(tip, pose.wave))
            first, last = paths[0], paths[-1]
            polygon = [
                (first[0][0] - 3, first[0][1] - 4), (last[1][0] + 3, last[0][1] - 4),
                (last[1][0] + 3, last[2][1] + 4), (first[2][0] - 3, first[2][1] + 4),
            ]
        frames.append({"poly": [_frame(p) for p in polygon]})
    xs, ys = zip(*(point for frame in frames for point in frame["poly"]))
    return {"frames": frames, "poly": [(min(xs), min(ys)), (max(xs), min(ys)),
                                       (max(xs), max(ys)), (min(xs), max(ys))]}


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transform: dict = {}
    tweens = ("idle", "walk")
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h), pose_bodies="authored",
        animation_key_map={name: name for name, _frames, _duration in ROWS}, attack_hitboxes={"attack_side": _wave_hitbox()},
        parts=True, frame_transform_out=transform, tween_rows=tweens,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, transform, out_dir, tween_rows=tweens)
    return [Path(outputs[k]) for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
            if outputs.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
