"""The Eigenghost: a spectral guest of the haunted floors of Hylbert's Hotel
(the Math dimension). Jon, 2026-10-31: "spectral enemies ... playing on things
like spectral graph theory, eigenvectors, basically spooky things with math
puns".

A haunted bed sheet of graph paper. It only stretches along its two
EIGENVECTORS and never turns: an arrow of light leaves its crown and one leaves
its sleeve, and each arrow is as long as the cloth is stretched that way. It
strikes with the one in front.

Each part is painted in code. The two eigenvalues move the points of the
drawing, not its picture, so the ink keeps its width when the sheet stretches.

Rows: ``idle``, ``walk`` and ``fly`` (it drifts and breathes along its axes),
``brain_windup`` and ``attack_side`` (it draws in, then the front eigenvalue
grows), ``hurt`` (the eigenvalues jolt apart), ``block`` (it rears to three times
its height to wall off a jump) and ``death`` (rank collapse: a line, then a
point). It faces right. No drop shadow.
"""

from __future__ import annotations

from functools import partial
import math
from pathlib import Path
import sys
from typing import List, Tuple

from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_ink import fill, shape as inked_shape, smooth, soften, stroke
from ...authoring.part_scene import PartScene
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

Point = Tuple[float, float]

TARGET_NAME = "eigenghost"
FRAME_SIZE = (440, 540)
#: Frame pixels in a unit of the drawing, and the foot of the hem in the frame.
Z = 2.0
FOOT = (208.0, 500.0)
BODY_BOX = (158, 348, 294, 501)
ROWS: List[Tuple[str, int, int]] = [
    ("idle", 8, 120),
    ("walk", 8, 100),
    ("fly", 8, 100),
    ("brain_windup", 6, 50),
    ("attack_side", 10, 70),
    ("hurt", 3, 90),
    ("block", 10, 90),
    ("death", 7, 110),
]


SHEET, SHADE, DEEP, LIGHT, INK = "#cfdcee", "#94a3d2", "#5a5c9e", "#f6fbff", "#1c1938"
LATTICE, HOLLOW = "#7fb9cf", "#130f28"
AXIS, AXIS_CORE, AXIS_INK = "#4ff0a0", "#e6fff0", "#0f5a4a"

#: Where each arrow leaves the cloth, and how long it is at eigenvalue 1.
SIDE_ROOT, CROWN_ROOT = (27.0, -22.0), (-3.0, -58.0)
UNIT_ARM = 13.0

ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Eigenghost"},
    "body": {
        "body_plan": "Amorphous",
        "body_kind": "Entity",
        "mass_class": "Light",
        "traits": ["spectral", "ghost", "math", "floating"],
        "locomotion_hint": "Float",
    },
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["math", "spectral", "enemy"],
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "action.melee.primary": {"animation": "attack_side", "events": [
            {"t": 4 / 10, "event": "hitbox_active_start", "source": "eigenghost.vector"},
            {"t": 6 / 10, "event": "hitbox_active_end", "source": "eigenghost.vector"},
        ]},
    },
}



def _near(value: float, step: float) -> float:
    return round(value / step) * step


class Scene(PartScene):
    """Room for the sheet at three times its height, over its foot."""
    local_size = (420, 560)
    center = (190, 470)


def _warp(ex: float, ey: float):
    return lambda points: [(x * ex, y * ey) for x, y in points]


def sheet(c, ex: float, ey: float, phase: float, drift: float) -> None:
    """The cloth: a hood, folds that fall from it, a torn hem, and the grid that
    was printed on it."""
    warp = _warp(ex, ey)
    shape = partial(inked_shape, edge=INK, unit=Z)
    ripple = [2.2 * math.sin(phase + k * 1.5) for k in range(6)]
    def low(x: float, y: float, k: int) -> Point:
        return (x - drift * (y + 26.0) / 26.0 + ripple[k], y + 0.6 * ripple[(k + 2) % 6])
    sides = [(24.5, -22), (24, -38), (17, -53), (2, -62), (-13, -57), (-22, -42), (-25, -24)]
    teeth = [low(-34, -1, 0), low(-22, -10, 1), low(-19, 3, 2), low(-10, -8, 3), low(-5, 4, 4), low(2, -8, 5),
             low(8, 3, 0), low(13, -9, 1), low(20, 1, 2)]
    # The inside of the sheet, seen through the tears.
    shape(c, warp([(-23, -26), (22, -26), (17, -5), (-20, -5)]), DEEP, w=1.0)
    shape(c, warp(smooth(sides, closed=False) + teeth), SHEET, [
        fill(warp([(-30, -40), (-19, -56), (-8, -61), (-14, -40), (-12, -18), (-16, 6), (-40, 4)]), SHADE),
        fill(warp([(-36, -14), (-14, -12), (10, -13), (30, -14), (24, 8), (-36, 8)]), SHADE),
        fill(warp([(-36, -5), (-10, -4), (24, -5), (22, 8), (-36, 8)]), DEEP),
        fill(warp([(4, -61), (16, -53), (22, -40), (17, -38), (11, -48), (0, -54)]), LIGHT),
        *[stroke(warp([(x * 0.55, -58), (x, -40), (x * 1.08, -20), (x * 1.0, -6)]), LATTICE, 0.7) for x in (-18, -10, -2, 6, 14, 21)],
        *[stroke(warp([(-26, y + 3), (-8, y), (10, y), (26, y + 3)]), LATTICE, 0.7) for y in (-50, -41, -32, -23, -14)],
        stroke(warp([(-9, -30), (-12, -18), (-10, -4)]), DEEP, 1.4), stroke(warp([(3, -24), (2, -14), (4, -2)]), DEEP, 1.2),
        stroke(warp([(15, -25), (17, -14), (14, -4)]), DEEP, 1.2), ("line", warp(teeth), LIGHT, 1.3)], w=1.7)


def face(c, ex: float, ey: float, squint: float, gape: float) -> None:
    """Two hollows under a scowl, a cold light in each, and a torn mouth."""
    warp = _warp(ex, ey)
    shape = partial(inked_shape, edge=INK, w=0.6, unit=Z)
    open_ = 1.0 - squint
    for x, side in ((2.0, -1), (15.5, 1)):
        # The brow comes down to the nose.
        shape(c, warp(smooth([(x + side * 5.4, -49.5 * 1.0 + 2 * squint), (x - side * 4.4, -45.0 + squint), (x - side * 4.2, -43 + 2.5 * open_),
                              (x, -41.5 + 3.8 * open_), (x + side * 5.0, -42.5 + 2 * open_)])), HOLLOW)
        for r, color in ((2.5, AXIS_INK), (1.7, AXIS), (0.8, AXIS_CORE)):
            x0, y0 = warp([(x + 0.6, -43.5 + 1.2 * open_)])[0]
            c.oval((x0 * Z, y0 * Z), r * min(1.3, ex) * Z, r * max(0.3, min(1.3, ey)) * (0.45 + 0.55 * open_) * Z, color, None)
    top, drop = -34.0, 3.0 + 9.0 * gape
    shape(c, warp([(2, top + 1), (5, top - 1.4), (8, top + 0.8), (11, top - 1.6), (14, top + 0.6), (17, top - 0.8), (15.5, top + drop * 0.7),
                   (12.5, top + drop * 0.85), (10, top + drop * 1.15), (7, top + drop * 0.8), (4, top + drop * 0.75)]), HOLLOW)


def sleeve(c, ex: float, ey: float) -> None:
    """The fold of the sheet that a hand pushes out."""
    warp = _warp(ex, ey)
    inked_shape(c, warp([*smooth([(9, -21), (15, -25), (24, -27), (30, -25), (31, -20)], closed=False), (28, -13), (25, -17), (22, -9), (18, -14), (14, -8), (11, -14)]), SHEET, [
        fill(warp([(8, -18), (18, -20), (32, -20), (28, -8), (10, -6)]), SHADE),
        stroke(warp([(14, -22.5), (22, -25), (28, -23.5)]), LIGHT, 1.3)], edge=INK, w=1.5, unit=Z)


def arrow(c, length: float, glow: float) -> None:
    """An eigenvector: it points along +x, and its head keeps its size."""
    outline = [(-3, -1.5), (length, -1.5), (length - 1.5, -5.2), (length + 9, 0), (length - 1.5, 5.2), (length, 1.5), (-3, 1.5)]
    c.poly([(x * Z, y * Z) for x, y in outline], AXIS + f"{int(200 * glow):02x}", AXIS + f"{int(150 * glow):02x}", 6.0 * Z)
    soften(c, 2.4 * Z)
    inked_shape(c, outline, AXIS, [("line", [(-3, 0), (length + 5, 0)], AXIS_CORE, 1.5)], edge=AXIS_INK, w=0.9, unit=Z)


def aura(c, ex: float, ey: float) -> None:
    c.oval((0, -33 * ey * Z), 31 * ex * Z, 34 * ey * Z, "#5fd8c840", None)
    soften(c, 6.0 * Z)


def motes(c, ex: float, ey: float, phase: float) -> None:
    for k in range(7):
        rise = (phase / math.tau + k * 0.37) % 1.0
        x, y = (-26 + (k * 23) % 54) * ex, (-8 - (k * 17) % 46) * ey - 16 * rise
        c.disk((x * Z, y * Z), (0.6 + 0.5 * math.sin(math.pi * rise)) * Z, AXIS_CORE if k % 2 else AXIS, None)


def _pose(animation: str, index: int, count: int) -> dict:
    """The two eigenvalues (``ex`` forward, ``ey`` up) and the face of a frame."""
    t, u = index / max(1, count), index / max(1, count - 1)
    breath = math.sin(t * math.tau)
    pose = dict(x=0.0, y=2.0 * breath, ex=1.0 + 0.04 * breath, ey=1.0 - 0.04 * breath, phase=t * math.tau, drift=2.0,
                glow=0.75 + 0.25 * breath, squint=0.0, gape=0.15, alpha=1.0)
    if animation in ("walk", "fly"):
        pose.update(x=1.5 * breath, phase=t * math.tau * 2.0, ex=1.08 + 0.04 * breath, ey=0.95, drift=9.0)
    elif animation == "brain_windup":
        pose.update(ex=0.82 + 0.025 * breath, ey=1.14, squint=0.35, glow=0.9)
    elif animation == "attack_side":
        if index < 4:
            k = index / 3.0
            pose.update(ex=1.0 - 0.25 * k, ey=1.0 + 0.2 * k, glow=0.75 + 0.25 * k, squint=0.5 * k, drift=2.0 - 8.0 * k)
        elif index < 6:
            pose.update(ex=(1.88, 2.15)[index - 4], ey=0.72, glow=1.0, squint=0.3, gape=1.0, drift=9.0)
        else:
            k = 1.0 - (index - 6) / 3.0
            pose.update(ex=1.0 + 0.56 * k, ey=1.0 - 0.22 * k, glow=0.7 - 0.2 * k, squint=0.3 * k, gape=0.15 + 0.4 * k)
    elif animation == "hurt":
        jolt = 1.0 - u
        pose.update(ex=1.0 + 0.3 * jolt, ey=1.0 - 0.3 * jolt, x=-3.0 * jolt, squint=0.85, gape=0.8, glow=0.4, drift=-6.0 * jolt)
    elif animation == "block":
        k = math.sin(u / 0.35 * math.pi * 0.5) if u <= 0.35 else 1.0 if u <= 0.7 else 1.0 - (u - 0.7) / 0.3
        quiver = 0.04 * math.sin(index * 2.9) if 0.35 < u <= 0.7 else 0.0
        pose.update(ey=1.0 + 2.0 * k + quiver, ex=1.0 + 0.2 * k, glow=0.7 + 0.3 * k, squint=0.15, gape=0.15 + 0.6 * k, y=0.0)
    elif animation == "death":
        flat, short = min(1.0, u / 0.5), max(0.0, (u - 0.5) / 0.5)
        pose.update(ey=max(0.03, 1.0 - flat), ex=max(0.05, 1.0 - short), squint=0.9, gape=0.9, glow=1.0 - short, y=0.0,
                    alpha=1.0 - max(0.0, (u - 0.85) / 0.15))
    return pose


def render_frame(animation: str, index: int, count: int) -> Image.Image:
    p = _pose(animation, index, count)
    c = Scene(sys.modules[__name__], subpixel=True)
    ex, ey = _near(p["ex"], 0.02), _near(p["ey"], 0.02)
    phase = round(p["phase"] / math.tau * 8) % 8 * math.tau / 8
    foot = (FOOT[0] + p["x"] * Z, FOOT[1] + p["y"] * Z)

    def put(name: str, at: Point, degrees: float, paint, *args) -> None:
        with c.part(name, at=(foot[0] + at[0] * Z, foot[1] + at[1] * Z), degrees=degrees, key=(name, *args)):
            paint(c, *args)

    if p["alpha"] > 0.0:
        glow = _near(p["glow"], 0.25)
        put("aura", (0, 0), 0.0, aura, ex, ey)
        put("vector_up", (CROWN_ROOT[0] * ex, CROWN_ROOT[1] * ey), -90.0, arrow, _near(UNIT_ARM * ey, 0.5), glow)
        put("sheet", (0, 0), 0.0, sheet, ex, ey, phase, _near(p["drift"], 1.0))
        if ey > 0.3:
            put("face", (0, 0), 0.0, face, ex, ey, _near(p["squint"], 0.1), _near(p["gape"], 0.1))
        put("vector_front", (SIDE_ROOT[0] * ex, SIDE_ROOT[1] * ey), 0.0, arrow, _near(UNIT_ARM * ex, 0.5), glow)
        if ey > 0.3:
            put("sleeve", (0, 0), 0.0, sleeve, ex, ey)
        put("motes", (0, 0), 0.0, motes, ex, max(0.4, ey), phase)
    return c.finish()


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transform: dict = {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h), pose_bodies="authored",
        animation_key_map={name: name for name, _frames, _duration in ROWS}, parts=True, frame_transform_out=transform,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, transform, out_dir)
    return [Path(outputs[k]) for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
            if outputs.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
