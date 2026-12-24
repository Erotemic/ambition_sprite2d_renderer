"""The Spectral Perturbation: a floating spectral creature of the haunted
floors of Hylbert's Hotel (the Math dimension). It is an orchid, a manta and a
jellyfish at once: a gem CORE in a cowl of SHELL, four EIGEN-SHARDS (broad
petals that droop to a point), a DORSAL CREST, a tilted HALO that turns, and
RIBBON tails. The design follows Jon's concept sheets (2026-10-31).

Each part is painted in code about its joint, and one ``Pose`` puts the parts
in place. Its modes are nearly degenerate, so it is not stable: each shard
trembles out of phase with the others, and cyan and magenta echoes split off a
shard that trembles hard. The tremble is low at rest and high in the telegraph,
the recovery, hurt and death.

Rows: ``attack_side`` 14 is the core lunge (telegraph 0-4, a committed dart
5-8, recovery 9-13: the shards are splayed and the ring is askew, so the player
can hit it); ``split`` 10 is the mode split (two lobes leave up and down);
``death`` 10 is decoherence (the ring breaks, the parts drift off, and contour
lines and motes fade). It faces right and floats. No drop shadow.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
import math
from pathlib import Path
import sys
from typing import List, Tuple

from PIL import Image

from ...authoring.common_draw import lerp_color
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_ink import faded, fill, shape as inked_shape, smooth, soften, stroke
from ...authoring.part_scene import PartScene
from ...authoring.sheet_build import build_sheet
from ...core.draw import hex_rgba
from ...core.measure import body_metrics_for_box

Point = Tuple[float, float]

TARGET_NAME = "spectral_perturbation"
FRAME_SIZE = (340, 268)
#: Frame pixels in one unit of the pose table, and the place of its point (84, 74).
Z = 1.36
CX, CY = 168.0, 112.0
BODY_BOX = (95, 41, 241, 222)
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 8, 120),
    ("walk", 8, 110),
    ("fly", 8, 110),
    ("brain_windup", 6, 50),
    ("attack_side", 14, 60),
    ("split", 10, 70),
    ("hurt", 3, 90),
    ("death", 10, 110),
]



INK = "#170c2a"
CREAM, PALE, LILAC = "#f1e4ee", "#cdb6dc", "#9a7fc4"
BLUE, TEAL, INDIGO, DEEP = "#6c86cf", "#58b4cc", "#4b3d94", "#2b1a55"
VIOLET, MAGENTA, CYAN, WHITE = "#8f45dd", "#e25cce", "#74f0ec", "#fbffff"
shape = partial(inked_shape, edge=INK, w=1.5, unit=Z)


def _near(value: float, step: float) -> float:
    return round(value / step) * step


def _line(c, points, color, width) -> None:
    c.line([(x * Z, y * Z) for x, y in points], color, width * Z)


# --- parts: units of the pose table, about the joint of the part ------------------


def _petal(size: float, flip: bool):
    """Maps a petal that points to +x; ``flip`` turns it over for the other side."""
    k = -1.0 if flip else 1.0
    return lambda points: [(x * size, y * size * k) for x, y in points]


#: A petal: its back from the joint to the tip, and its belly home again.
_BACK = [(0, 2), (5, -9), (17, -19), (32, -18), (45, -7), (56, 13)]
_BELLY = [(56, 13), (43, 7), (30, 11), (14, 11), (0, 2)]


def eigen_shard(c, size: float, flip: bool, dim: bool) -> None:
    """A pale rim round a cool blade, with the rings of its mode on it."""
    at = _petal(size, flip)
    rim, blade, light, root = (PALE, INDIGO, BLUE, DEEP) if dim else (CREAM, BLUE, TEAL, INDIGO)
    shape(c, smooth(at(_BACK), closed=False) + smooth(at(_BELLY), closed=False), rim, [
        fill(at([(0, 3), (12, 6), (28, 6), (42, 3), (53, 11), (30, 16), (8, 16)]), PALE if not dim else LILAC),
        fill(at([(3, 0), (9, -8), (19, -13), (31, -12), (41, -4), (48, 6), (36, 3), (24, 6), (12, 6)]), blade),
        fill(at([(16, -11), (30, -11), (41, -3), (46, 4), (34, 0), (24, -2)]), light),
        fill(at([(-2, 0), (8, -7), (15, -6), (17, 2), (10, 7)]), root),
        fill(at([(0, 0), (6, -4), (10, -1), (6, 4)]), VIOLET),
        stroke(at([(4, 0), (20, -4), (36, -3), (52, 10)]), rim, 0.9),
        stroke(at([(16, -3), (20, -10)]), rim, 0.6), stroke(at([(33, -3), (30, 4)]), rim, 0.6)])
    if not dim and not c.cached:
        x, y = at([(27, -4)])[0]
        for r in (6.6, 4.4, 2.2):
            c.oval((x * Z, y * Z), r * size * 1.1 * Z, r * size * Z, (0, 0, 0, 0) if r > 3 else CYAN, "#c9f4f4", 0.7 * Z)


def shard_echo(c, size: float, flip: bool, color: str) -> None:
    at = _petal(size, flip)
    _line(c, smooth(at(_BACK), closed=False) + smooth(at(_BELLY), closed=False), color + "9c", 1.0)


def dorsal_crest(c) -> None:
    left, right = [(0, 6), (-9, -8), (-8, -22), (1, -46)], [(1, -46), (5, -28), (13, -16), (0, 6)]
    shape(c, smooth(left, closed=False) + smooth(right, closed=False), CREAM, [
        ("fill", smooth(left, closed=False) + [(1, -20)], INDIGO, 0), fill([(-6, -10), (-4, -26), (0, -36), (0, -16)], BLUE),
        fill([(-1, 4), (-5, -6), (1, -12), (5, -4)], VIOLET),
        stroke([(0, 4), (2, -20), (1, -44)], PALE, 1.0)])


def cowl(c, side: int, rear: bool) -> None:
    """Half of the shell round the core: a flared horn that runs down to a point."""
    def at(points):
        return [(x * side, y) for x, y in points]
    if rear:
        shape(c, smooth(at([(0, -20), (13, -17), (19, -2), (13, 14), (0, 22), (-3, 0)])), DEEP, [fill(at([(6, -14), (16, -6), (14, 8), (8, 2)]), INDIGO)])
        return
    top, outer, inner = [(1, -11), (10, -17), (26, -29)], [(26, -29), (21, -9), (13, 8), (1, 31)], [(1, 31), (5, 14), (11, 1), (8, -7), (1, -11)]
    shape(c, smooth(at(top), closed=False) + smooth(at(outer), closed=False) + smooth(at(inner), closed=False), CREAM, [
        fill(at([(2, -10), (10, -15), (20, -23), (16, -8), (9, 6), (4, 18), (9, 0)]), LILAC),
        fill(at([(4, -10), (12, -14), (17, -18), (13, -7), (10, -2)]), INDIGO),
        stroke(at([(22, -23), (16, -5), (9, 10), (2, 27)]), PALE, 1.2)])


def feelers(c) -> None:
    for side in (-1, 1):
        for color, w in ((INK, 2.6), (LILAC, 1.2)):
            _line(c, smooth([(side * 2, 0), (side * 6, -11), (side * 12, -15), (side * 14, -10), (side * 10, -9)], closed=False), color, w)


def core(c, size: float) -> None:
    """A gem with a slit of light in it."""
    shape(c, smooth([(0, -16 * size), (9 * size, -9 * size), (12 * size, 0), (9 * size, 9 * size), (0, 16 * size), (-9 * size, 9 * size), (-12 * size, 0), (-9 * size, -9 * size)]),
          "#6a2bb4", [
        fill([(-12 * size, -4 * size), (0, -16 * size), (6 * size, -10 * size), (-4 * size, 0)], "#b565ee"),
        fill([(2 * size, 14 * size), (11 * size, 2 * size), (12 * size, 12 * size)], DEEP),
        fill([(0, -13 * size), (6 * size, 0), (0, 13 * size), (-6 * size, 0)], MAGENTA)])
    for w, h, color in ((4.2, 12.5, CYAN), (2.0, 9.0, WHITE)):
        shape(c, [(0, -h * size), (w * size, 0), (0, h * size), (-w * size, 0)], color, edge=None)


def light(c, rx: float, ry: float, color: str, alpha: float) -> None:
    c.oval((0, 0), rx * Z, ry * Z, color + f"{int(255 * alpha):02x}", None)
    soften(c, min(rx, ry) * 0.45 * Z)


def drop(c) -> None:
    _line(c, [(0, -14), (0, -4)], PALE, 0.8)
    shape(c, [(0, -6), (3.6, 0), (0, 9), (-3.6, 0)], LILAC, [("fill", [(0, -6), (3.6, 0), (0, 9)], CREAM, 0)])


def ribbon(c, k: int, phase: float, back: float) -> None:
    """A wide tail that narrows to a thread, violet at the root and bright at its end."""
    lean, length, width, tint = ((-15, 50, 5.2, CYAN), (-7, 70, 6.6, MAGENTA), (3, 58, 4.6, CYAN), (9, 72, 6.8, MAGENTA), (17, 48, 5.0, CYAN))[k]
    n = 15
    spine = []
    for j in range(n):
        t = j / (n - 1)
        spine.append((lean * t * (1 - back) + 10 * math.sin(t * 5 + phase + k * 1.7) * t - back * 74 * t ** 1.15,
                      length * t * (1 - 0.72 * back)))
    sides = ([], [])
    for j, (x, y) in enumerate(spine):
        t = j / (n - 1)
        (x0, y0), (x1, y1) = spine[max(0, j - 1)], spine[min(n - 1, j + 1)]
        d = math.hypot(x1 - x0, y1 - y0) or 1.0
        # The strip turns over as it waves, so its width comes and goes.
        w = width * math.sin(math.pi * min(1.0, 0.10 + 0.90 * t)) ** 0.8 * (0.62 + 0.38 * math.cos(t * 6 + phase + k)) + 0.4
        nx, ny = -(y1 - y0) / d * w, (x1 - x0) / d * w
        sides[0].append((x + nx, y + ny)); sides[1].append((x - nx, y - ny))
    root, end = hex_rgba(INDIGO), hex_rgba(tint)
    marks = [("fill", [sides[0][j], sides[0][j + 1], sides[1][j + 1], sides[1][j]], lerp_color(root, end, min(1.0, 1.5 * j / (n - 1))), 0) for j in range(n - 1)]
    marks.append(("line", [((a[0] * 3 + b[0]) / 4, (a[1] * 3 + b[1]) / 4) for a, b in zip(*sides)], PALE + "b0", 0.8))
    shape(c, sides[0] + sides[1][::-1], INDIGO, marks, w=1.0)


def halo(c, near: bool, spin: float, crack: float) -> None:
    """Half of the ring. Dashes run round it with its spin; a crack opens gaps."""
    rx, ry, n = 54.0, 12.5, 72
    def at(k: float, grow: float = 0.0) -> Point:
        a = math.tau * k / n
        return (math.cos(a) * (rx + grow), math.sin(a) * (ry + grow * 0.6))
    ks = range(0, n // 2) if near else range(n // 2, n)
    whole = [k for k in ks if not (crack > 0 and k % 9 < crack * 6)]
    for color, w in ((CYAN + "60", 6.0),):
        for k in whole:
            _line(c, [at(k), at(k + 1)], color, w)
    soften(c, 1.6 * Z)
    shades = (CREAM, PALE, CYAN) if near else (LILAC, INDIGO, "#4a9fae")
    for color, w, grow in ((INK, 4.4, 0.0), (shades[1], 2.9, 0.0), (shades[0], 1.1, -0.8)):
        for k in whole:
            _line(c, [at(k, grow), at(k + 1, grow)], color, w)
    for k in whole:
        beat = (k + int(round(spin * n))) % 18
        if beat in (0, 1, 2, 7):
            _line(c, [at(k), at(k + 1)], MAGENTA if beat == 7 else shades[2], 2.7)
        if beat in (4, 11):
            _line(c, [at(k, 4.0), at(k + 1.4, 4.0)], (MAGENTA if beat == 4 else CYAN) + ("ff" if near else "90"), 1.0)


def comet(c) -> None:
    """The dart's wake: one bright point, and the way it came."""
    for reach, half, color in ((96, 17, VIOLET + "8c"), (76, 10, MAGENTA + "a0"), (58, 5, CYAN + "e0")):
        c.poly([(x * Z, y * Z) for x, y in smooth([(34, 0), (10, -half), (-reach, 0), (10, half)])], color, None)
    soften(c, 2.2 * Z)
    for y, a, b in ((-13, -30, -84), (12, -22, -74), (-4, -60, -104)):
        _line(c, [(a, y), (b, y)], CYAN + "d0", 1.0)


def contours(c, amount: float) -> None:
    """What is left of it: level lines and motes."""
    fade = f"{int(235 * math.sin(math.pi * min(1.0, 0.15 + 0.85 * amount)) ** 0.7):02x}"
    for k, color in enumerate((CYAN, VIOLET, MAGENTA, CYAN)):
        grow = 18 + 9 * k + 18 * amount
        _line(c, [(math.cos(t * math.tau / 40 + k) * grow * 1.15, math.sin(2 * t * math.tau / 40 + k * 1.9 + amount) * grow * 0.55) for t in range(33 - 3 * k)], color + fade, 0.9)
    for k in range(26):
        a, r = k * 2.399, (8 + 2.0 * k) * (0.6 + 0.6 * amount)
        c.disk((math.cos(a) * r * Z, (math.sin(a) * r * 0.75 - 10 * amount) * Z), (0.7 + 0.35 * (k % 3)) * Z, (WHITE if k % 2 else CYAN) + fade, None)


# --- assembly ---------------------------------------------------------------------

@dataclass(frozen=True)
class Pose:
    """One frame's joint table. Shard angles are degrees (0 = its facing,
    right; y down), lengths in frame pixels."""

    centre: Point = (84.0, 74.0)
    upper: Tuple[float, float] = (-22.0, -158.0)  # upper right, upper left
    lower: Tuple[float, float] = (34.0, 146.0)  # lower right, lower left
    shard_len: Tuple[float, float, float, float] = (48.0, 48.0, 34.0, 34.0)
    halo_tilt: float = -14.0
    halo_spin: float = 0.0
    halo_crack: float = 0.0
    crest: float = -90.0
    core_glow: float = 0.7
    core_lobes: float = 0.0
    ribbon_phase: float = 0.0
    ribbon_back: float = 0.0  # ribbons swept back
    streak: float = 0.0
    split: float = 0.0
    decohere: float = 0.0
    #: How hard it trembles (0..1): its perturbation made visible.
    vibration: float = 0.35
    #: The frame's place in its row's cycle (drives tremble and shimmer).
    phase: float = 0.0


def _pose_for(animation: str, i: int, n: int) -> Pose:
    t = i / max(1, n)
    u = i / max(1, n - 1)
    w = math.sin(t * math.tau)
    base = Pose(phase=t, centre=(84.0, 74.0 + 2.0 * w), halo_spin=t, ribbon_phase=t * math.tau,
                upper=(-22.0 + 5 * w, -158.0 - 5 * w), lower=(34.0 - 4 * w, 146.0 + 4 * w), core_glow=0.65 + 0.2 * w)
    if animation == "idle":
        return base
    if animation in ("walk", "fly"):
        return replace(base, halo_tilt=-24.0 + 6 * w, centre=(84.0 + 3 * w, 74.0), ribbon_back=0.35,
                       upper=(-30.0, -150.0), lower=(46.0, 132.0), crest=-80.0)
    if animation == "brain_windup":
        return replace(base, halo_tilt=-32.0 + 2.0 * w, ribbon_back=0.1, core_glow=0.89 + 0.10 * w,
                       upper=(-16.0, -164.0), vibration=0.6)
    if animation == "attack_side":
        if i <= 4:  # telegraph: the ring tilts, the shards draw in, the core flares
            k = i / 4.0
            return replace(base, halo_tilt=-14.0 - 24.0 * k, upper=(-38.0 + 18 * k, -142.0 - 18 * k), lower=(40.0 - 18 * k, 140.0 + 18 * k),
                           shard_len=(40 - 6 * k, 40 - 6 * k, 30 - 4 * k, 30 - 4 * k), core_glow=0.7 + 0.3 * k, vibration=0.4 + 0.6 * k)
        if i <= 8:  # active: a committed dart, shards swept back, streaking
            k = (i - 5) / 3.0
            return replace(base, centre=(94.0 + 14 * k, 76.0), upper=(-160.0, -170.0), lower=(160.0, 170.0),
                           shard_len=(44, 40, 36, 32), crest=-150.0, halo_tilt=-6.0, ribbon_back=1.0, streak=1.0, core_glow=1.0, vibration=0.2)
        k = (i - 9) / 4.0  # recovery: overextended, splayed, the ring askew
        return replace(base, centre=(104.0 - 20 * k, 76.0), upper=(-10.0 - 28 * k, -170.0 + 28 * k), lower=(70.0 - 30 * k, 110.0 + 30 * k),
                       halo_tilt=26.0 - 40 * k, crest=-60.0 - 30 * k, core_glow=0.4 + 0.3 * k, ribbon_back=0.6 * (1 - k), vibration=1.0 - 0.5 * k)
    if animation == "split":
        if i <= 3:  # the telegraph: a double-lobed flare
            k = i / 3.0
            return replace(base, core_lobes=k, core_glow=0.8 + 0.2 * k, upper=(-60.0, -120.0), lower=(60.0, 120.0), halo_tilt=-14 - 10 * k, vibration=0.5 + 0.5 * k)
        k = (i - 4) / 5.0  # two lobes diverge along committed paths
        return replace(base, core_lobes=1.0, split=k, core_glow=1.0, upper=(-70.0, -110.0), lower=(70.0, 110.0), halo_tilt=-24 + 20 * k)
    if animation == "hurt":
        k = 1.0 - u
        return replace(base, centre=(80.0 - 4 * k, 74.0), halo_tilt=30.0 * k - 14, upper=(-20.0 - 30 * k, -160.0 + 30 * k),
                       lower=(60.0, 120.0), core_glow=1.0 * k + 0.4, halo_crack=0.3 * k, vibration=1.0)
    if animation == "death":
        crack = min(1.0, u / 0.3)
        dec = max(0.0, (u - 0.25) / 0.75)
        return replace(base, halo_crack=crack, decohere=dec, vibration=1.0, core_glow=1.0 - dec * 0.8,
                       upper=(-38.0 - 30 * dec, -142.0 + 30 * dec), lower=(40.0 + 30 * dec, 140.0 - 30 * dec))
    raise ValueError(f"{TARGET_NAME}: no row {animation!r}")


def _tremble(pose: Pose, index: int) -> float:
    """A shard's own fast swing, out of phase with the others."""
    return pose.vibration * math.sin(pose.phase * math.tau * 5.0 + index * 2.4)


def draw_perturbation(pose: Pose) -> Image.Image:
    c = PartScene(sys.modules[__name__], subpixel=True)
    x0, y0 = pose.centre
    apart = pose.decohere
    visible = _near(max(0.0, 1.0 - 1.35 * apart), 0.2)

    def put(name: str, at: Point, degrees: float, paint, *args) -> None:
        frame = (CX + (at[0] - 84.0) * Z, CY + (at[1] - 74.0) * Z)
        with c.part(name, at=frame, degrees=degrees, key=(name, *args)):
            paint(c, *args)

    def shard(name: str, index: int, degrees: float, length: float, dim: bool) -> None:
        shake = _tremble(pose, index)
        r = math.radians(degrees)
        root = (x0 + math.cos(r) * (6.0 + 26.0 * apart), y0 + math.sin(r) * (6.0 + 26.0 * apart))
        # A petal droops: on the left it is the other face of the same drawing.
        flip = math.cos(r) < 0.0
        size = _near(length / 48.0, 0.05)
        turn = degrees + 3.0 * shake + (70.0 * apart if flip else -70.0 * apart)
        if abs(shake) > 0.45:
            for k, color in ((1.0, CYAN), (-1.0, MAGENTA)):
                off = k * 2.2 * shake
                put(f"{name}_echo_{'cyan' if k > 0 else 'magenta'}", (root[0] - math.sin(r) * off, root[1] + math.cos(r) * off), turn, shard_echo, size, flip, color)
        put(name, root, turn, eigen_shard, size, flip, dim)

    if visible > 0.0:
        dart = pose.streak > 0.0
        # In the dart the point of the cowl leads.
        face = -90.0 if dart else 0.0
        glow = _near(pose.core_glow, 0.25)
        if dart:
            put("comet", (x0, y0), 0.0, comet)
        put("aura", (x0, y0), 0.0, light, 40.0, 30.0, VIOLET, 0.30)
        step = round(pose.ribbon_phase / math.tau * 8) % 8 * math.tau / 8
        for k in (0, 4, 1, 3, 2):
            put(f"ribbon_{k}", (x0 + (k - 2) * 3.0 * (1 + 3 * apart), y0 + 13.0 + 22.0 * apart), 0.0, ribbon, k, step, _near(pose.ribbon_back, 0.25))
        ring = (x0 - 2.0 - (14.0 if dart else 0.0), y0 - (3.0 if dart else 25.0) - 20.0 * apart)
        spin, crack = _near(pose.halo_spin % 1.0, 0.125) % 1.0, _near(pose.halo_crack, 0.25)
        put("halo_far", ring, pose.halo_tilt, halo, False, spin, crack)
        put("cowl_rear_left", (x0, y0), face, cowl, -1, True)
        put("cowl_rear_right", (x0, y0), face, cowl, 1, True)
        put("feelers", (x0 - 14.0, y0) if dart else (x0, y0 - 14.0), face, feelers)
        put("crest", (x0 - (10.0 if dart else 0.0), y0 - 13.0 - 30.0 * apart), pose.crest + 90.0 + 2.0 * _tremble(pose, 4), dorsal_crest)
        shard("shard_lower_right", 2, pose.lower[0], pose.shard_len[2] * 1.12, True)
        shard("shard_lower_left", 3, pose.lower[1], pose.shard_len[3] * 1.12, True)
        shard("shard_upper_right", 0, pose.upper[0], pose.shard_len[0], False)
        shard("shard_upper_left", 1, pose.upper[1], pose.shard_len[1], False)
        put("drop", (x0 - 26.0 * pose.ribbon_back * 0.5, y0 + 42.0 - 14.0 * pose.ribbon_back + 24.0 * apart), 28.0 * pose.ribbon_back, drop)
        put("core_light", (x0, y0), 0.0, light, 15.0 + 9.0 * glow, 18.0 + 9.0 * glow, MAGENTA, 0.30 + 0.45 * glow)
        lobes = ((-7.0, 0.8), (7.0, 0.8)) if pose.core_lobes > 0.5 and pose.split <= 0.0 else ((0.0, 1.0),)
        for k, (dy, size) in enumerate(lobes):
            put("core" if k == 0 else "core_lobe", (x0, y0 + dy * pose.core_lobes), face, core, size)
        put("cowl_left", (x0 - 14.0 * apart, y0), face - 14.0 * apart, cowl, -1, False)
        put("cowl_right", (x0 + 14.0 * apart, y0), face + 14.0 * apart, cowl, 1, False)
        put("halo_near", ring, pose.halo_tilt, halo, True, spin, crack)
        if visible < 1.0:
            c.ops = [replace(d, image=faded(d.image, visible), raster_key=(d.raster_key, visible)) for d in c.ops]
    if pose.split > 0.0:
        for name, way in (("up", -1.0), ("down", 1.0)):
            at = (x0 + 34.0 * pose.split, y0 + way * 25.0 * pose.split)
            put(f"mode_{name}_light", at, 0.0, light, 18.0, 20.0, CYAN, 0.55)
            put(f"mode_{name}", at, way * 40.0, core, 0.8)
    if apart > 0.0:
        put("contours", (x0, y0), 0.0, contours, _near(apart, 0.05))
    return c.finish()


def render_frame(animation: str, frame_index: int, nframes: int) -> Image.Image:
    return draw_perturbation(_pose_for(animation, frame_index, nframes))


ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Spectral Perturbation"},
    "body": {
        "body_plan": "Amorphous",
        "body_kind": "Entity",
        "mass_class": "Light",
        "traits": ["spectral", "floating", "math", "eigen"],
        "locomotion_hint": "Float",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["math", "spectral", "enemy", "hylberts_hotel"],
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "action.melee.primary": {"animation": "attack_side", "events": [
            {"t": 5 / 14, "event": "hitbox_active_start", "source": "spectral_perturbation.core"},
            {"t": 9 / 14, "event": "hitbox_active_end", "source": "spectral_perturbation.core"},
        ]},
    },
}


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transform: dict = {}
    tweens = ("idle", "walk", "fly")
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h), pose_bodies="authored",
        animation_key_map={name: name for name, _frames, _duration in ROWS}, parts=True, frame_transform_out=transform, tween_rows=tweens,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, transform, out_dir, tween_rows=tweens)
    return [Path(outputs[k]) for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
            if outputs.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
