"""Bespoke procedural sprite for the Velvet Puppy Slug.

This is a distinct puppy-slug lineage, authored from first principles rather
than reskinning either existing puppy-slug target.  It is one coherent animal:

* a continuous low slug mantle and ventral crawling foot,
* two oversized floppy sensory ears,
* one articulated puppy face and smaller dream-faces in the mantle,
* nested eyes and contour rosettes anchored in the deforming skin,
* a wagging paddle-tail grown from the mantle,
* paw-like locomotor lobes with visible pad markings.

The renderer is intentionally Python/Pillow-only.  Every visual is vector-like
geometry drawn in code.  It uses no source images, SVGs, blur, glow, ground
ellipse, or drop shadow.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageColor, ImageDraw

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet, write_canonical
from ambition_sprite2d_renderer.core.draw import blending_draw

TARGET_NAME = "puppy_slug_velvet"
FRAME_SIZE = (128, 128)
SUPER = 4
WORK_SIZE = (FRAME_SIZE[0] * SUPER, FRAME_SIZE[1] * SUPER)

SHEET_FILES = [
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
]

ROWS = [
    ("idle", 8, 145),
    ("walk", 10, 88),
    ("slash", 7, 82),
    ("taunt", 8, 110),
    ("wall_walk", 8, 94),
    ("ceiling_walk", 8, 94),
    ("hurt", 4, 72),
    ("death", 9, 108),
]

# Named, explicit compositing order.  Parts that must remain readable are not
# allowed to depend on incidental call order inside a large painter.
LAYER_ORDER = {
    "motion_back": 5,
    "tail": 10,
    "far_ear": 20,
    "far_lobes": 30,
    "body": 40,
    "belly": 50,
    "dorsal": 60,
    "face": 70,
    "near_ear": 80,
    "near_lobes": 90,
    "details": 100,
    "motion_front": 110,
}

CHARACTER_LINEAGE = {
    "variant_id": "velvet_2026_07_15",
    "family": "puppy_slug",
    "created_by": "GPT-5.6 Thinking",
    "authorship_surface": "python_procedural_sprite",
    "relationship": "distinct_variant_not_derived_from_existing_art",
}

ACTOR_METADATA = {
    "actor": {
        "character_id": "npc_puppy_slug_velvet",
        "display_name": "Velvet Puppy Slug",
    },
    "body": {
        "body_plan": "Crawler",
        "body_kind": "LowProfile",
        "mass_class": "Light",
        "locomotion_hint": "Slither",
        "traits": [
            "enemy",
            "ai_era",
            "crawler",
            "no_hands",
            "wall_crawler",
            "puppy_slug_variant",
            "velvet_mantle",
        ],
    },
    "capabilities": {
        "traversal": {
            "walk": True,
            "jump": None,
            "climb": True,
            "fly": None,
            "swim": None,
            "crawl": True,
            "use_lifts": None,
            "door_access": [],
        },
        "interactions": {
            "talk": None,
            "trade": None,
            "carry": None,
            "open_doors": [],
        },
    },
    "brain": {"default_preset": "wanderer_puppy_slug"},
    "actions": {"default_preset": "zombie_bite"},
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.wall_crawl": {"animation": "wall_walk", "events": []},
        "locomotion.ceiling_crawl": {
            "animation": "ceiling_walk",
            "events": [],
        },
        "action.melee.primary": {
            "animation": "slash",
            "events": [
                {
                    "t": 0.38,
                    "event": "hitbox_active_start",
                    "source": "puppy_slug_velvet.bite",
                },
                {
                    "t": 0.62,
                    "event": "hitbox_active_end",
                    "source": "puppy_slug_velvet.bite",
                },
            ],
        },
        "social.taunt": {"animation": "taunt", "events": []},
        "damage.hit": {"animation": "hurt", "events": []},
        "lifecycle.death": {"animation": "death", "events": []},
    },
    "sockets": {
        "mouth": {
            "source": "puppy_slug_velvet.geometry",
            "point": {"x": 103.0, "y": 62.0},
        },
        "head": {
            "source": "puppy_slug_velvet.geometry",
            "point": {"x": 91.0, "y": 54.0},
        },
        "belly": {
            "source": "puppy_slug_velvet.geometry",
            "point": {"x": 64.0, "y": 79.0},
        },
        "tail": {
            "source": "puppy_slug_velvet.geometry",
            "point": {"x": 25.0, "y": 68.0},
        },
        "wall_contact": {
            "source": "puppy_slug_velvet.geometry",
            "point": {"x": 64.0, "y": 84.0},
        },
    },
    "tags": ["enemy", "ai_era", "crawler", "puppy_slug_variant"],
    # Newer actor-contract writers preserve this nested field.  Older writers
    # safely ignore it; the module-level CHARACTER_LINEAGE remains canonical.
    "provenance": {"lineage": CHARACTER_LINEAGE},
}

# Palette: deliberately unrelated to the jaundiced/brown existing variants.
OUTLINE = "#241a31"
BODY_DARK = "#594368"
BODY_MID = "#876caa"
BODY_LIGHT = "#bda1d3"
BODY_GLEAM = "#e3cfe8"
BELLY = "#d5b9aa"
BELLY_LIGHT = "#ffe8dd"
EAR_OUTER = "#775687"
EAR_INNER = "#b97194"
EAR_GLEAM = "#ffc1d2"
FRILL = "#82b5ac"
FRILL_LIGHT = "#c5d9bf"
MUZZLE = "#dbbda1"
MUZZLE_LIGHT = "#f1dcc2"
NOSE = "#2a1a2c"
EYE_WHITE = "#fff8ef"
EYE_IRIS = "#e39a3d"
EYE_PUPIL = "#1a1420"
TONGUE = "#e8759a"
PAD = "#cf7097"
TOOTH = "#fff7df"
MOTION = "#d8c4fa"

Point = tuple[float, float]
RGBA = tuple[int, int, int, int]


def _rgba(value: str, alpha: int = 255) -> RGBA:
    r, g, b = ImageColor.getrgb(value)
    return (r, g, b, alpha)


def _s(value: float) -> int:
    """Design pixels to canvas pixels (``ART_SCALE`` of the supersample)."""
    return int(round(value * SUPER * ART_SCALE))


def _pts(points: Iterable[Point]) -> list[tuple[int, int]]:
    return [(_s(x), _s(y)) for x, y in points]


def _box(cx: float, cy: float, rx: float, ry: float) -> tuple[int, int, int, int]:
    return (_s(cx - rx), _s(cy - ry), _s(cx + rx), _s(cy + ry))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def _smooth(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _pulse(t: float, start: float, peak: float, end: float) -> float:
    if t <= start or t >= end:
        return 0.0
    if t < peak:
        return _smooth((t - start) / max(1e-6, peak - start))
    return 1.0 - _smooth((t - peak) / max(1e-6, end - peak))


def _bezier(a: Point, b: Point, c: Point, d: Point, count: int = 18) -> list[Point]:
    points: list[Point] = []
    for i in range(count):
        t = i / max(1, count - 1)
        u = 1.0 - t
        points.append(
            (
                u**3 * a[0]
                + 3 * u * u * t * b[0]
                + 3 * u * t * t * c[0]
                + t**3 * d[0],
                u**3 * a[1]
                + 3 * u * u * t * b[1]
                + 3 * u * t * t * c[1]
                + t**3 * d[1],
            )
        )
    return points


def _ellipse_points(
    center: Point, rx: float, ry: float, angle_deg: float, count: int = 30
) -> list[Point]:
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    out: list[Point] = []
    for i in range(count):
        t = math.tau * i / count
        x = math.cos(t) * rx
        y = math.sin(t) * ry
        out.append((center[0] + x * ca - y * sa, center[1] + x * sa + y * ca))
    return out


@dataclass(frozen=True)
class Pose:
    center: Point = (64.0, 70.0)
    angle: float = 0.0
    stretch: float = 1.0
    squash: float = 1.0
    wave: float = 0.0
    wave_phase: float = 0.0
    head_lift: float = 0.0
    head_reach: float = 0.0
    tail_wag: float = 0.0
    ear_droop: float = 8.0
    ear_sweep: float = 0.0
    eye_open: float = 1.0
    pupil_shift: float = 0.0
    mouth_open: float = 0.0
    tongue: float = 0.0
    near_front_lift: float = 0.0
    near_rear_lift: float = 0.0
    far_front_lift: float = 0.0
    far_rear_lift: float = 0.0
    frill_spread: float = 1.0
    death: float = 0.0
    impact: float = 0.0


def _pose_for(animation: str, frame_idx: int, nframes: int) -> Pose:
    cyc = math.tau * frame_idx / max(1, nframes)
    s = math.sin(cyc)
    c = math.cos(cyc)
    u = frame_idx / max(1, nframes - 1)

    if animation == "idle":
        # A deliberate blink in one frame, otherwise breathing + sniffing.
        eye_open = 0.12 if frame_idx == 5 else 1.0
        return Pose(
            center=(64.0 + 0.6 * c, 71.0 + 1.1 * s),
            stretch=1.0 + 0.018 * c,
            squash=1.0 - 0.025 * c,
            wave=0.7,
            wave_phase=cyc * 0.55,
            head_lift=-0.8 + 0.7 * s,
            head_reach=0.8 * c,
            tail_wag=13.0 * math.sin(cyc * 2.0),
            ear_droop=8.0 + 1.5 * s,
            ear_sweep=2.0 * c,
            eye_open=eye_open,
            pupil_shift=0.8 * s,
            mouth_open=0.0,
            frill_spread=0.95 + 0.08 * c,
        )

    if animation == "walk":
        # Alternating foot lobes + a traveling body wave.  The frame remains
        # centered; the motion is entirely anatomical so it loops in place.
        near_front = max(0.0, math.sin(cyc))
        near_rear = max(0.0, math.sin(cyc + math.pi))
        far_front = max(0.0, math.sin(cyc + math.pi))
        far_rear = max(0.0, math.sin(cyc))
        return Pose(
            center=(64.0, 70.0 + 1.8 * abs(s)),
            angle=2.0 * s,
            stretch=1.0 + 0.045 * c,
            squash=1.0 - 0.035 * c,
            wave=2.8,
            wave_phase=cyc,
            head_lift=-1.2 * abs(s),
            head_reach=1.3 * c,
            tail_wag=19.0 * math.sin(cyc + 0.45),
            ear_droop=9.5,
            ear_sweep=-5.0 * s,
            eye_open=1.0,
            pupil_shift=1.0,
            near_front_lift=near_front * 5.2,
            near_rear_lift=near_rear * 4.7,
            far_front_lift=far_front * 3.4,
            far_rear_lift=far_rear * 3.2,
            frill_spread=1.0 + 0.08 * abs(s),
        )

    if animation == "slash":
        if u < 0.24:
            q = _smooth(u / 0.24)
            return Pose(
                center=(_lerp(64.0, 57.0, q), _lerp(71.0, 75.0, q)),
                angle=_lerp(0.0, 7.0, q),
                stretch=_lerp(1.0, 0.82, q),
                squash=_lerp(1.0, 1.15, q),
                wave=1.0,
                tail_wag=_lerp(0.0, -32.0, q),
                ear_droop=_lerp(8.0, 5.0, q),
                ear_sweep=_lerp(0.0, -12.0, q),
                eye_open=1.0,
            )
        if u < 0.62:
            q = _smooth((u - 0.24) / 0.38)
            return Pose(
                center=(_lerp(55.0, 60.0, q), _lerp(75.0, 66.0, q)),
                angle=_lerp(7.0, -8.0, q),
                stretch=_lerp(0.84, 1.15, q),
                squash=_lerp(1.13, 0.91, q),
                wave=1.8,
                wave_phase=q * math.pi,
                head_lift=_lerp(0.0, -3.5, q),
                head_reach=_lerp(0.0, 4.0, q),
                tail_wag=_lerp(-32.0, 18.0, q),
                ear_droop=4.0,
                ear_sweep=_lerp(-12.0, -24.0, q),
                eye_open=1.0,
                pupil_shift=2.0,
                mouth_open=_lerp(0.0, 1.0, q),
                tongue=_lerp(0.0, 0.55, q),
                near_front_lift=5.0,
                near_rear_lift=3.0,
                far_front_lift=4.0,
                far_rear_lift=2.0,
                frill_spread=1.18,
                impact=_pulse(u, 0.34, 0.52, 0.72),
            )
        q = _smooth((u - 0.62) / 0.38)
        return Pose(
            center=(_lerp(60.0, 64.0, q), _lerp(66.0, 71.0, q)),
            angle=_lerp(-8.0, 0.0, q),
            stretch=_lerp(1.15, 1.0, q),
            squash=_lerp(0.91, 1.0, q),
            wave=1.0 * (1.0 - q),
            head_lift=_lerp(-3.5, 0.0, q),
            head_reach=_lerp(4.0, 0.0, q),
            tail_wag=_lerp(18.0, 0.0, q),
            ear_droop=_lerp(4.0, 8.0, q),
            ear_sweep=_lerp(-24.0, 0.0, q),
            eye_open=1.0,
            mouth_open=_lerp(1.0, 0.0, q),
            tongue=_lerp(0.55, 0.0, q),
            frill_spread=_lerp(1.18, 1.0, q),
            impact=_pulse(u, 0.50, 0.62, 0.78),
        )

    if animation == "taunt":
        howl = max(0.0, math.sin(cyc - 0.45))
        return Pose(
            center=(63.0, 72.0 + 1.0 * c),
            angle=-4.0 - 5.0 * howl,
            stretch=1.0 + 0.02 * c,
            squash=1.0 - 0.02 * c,
            wave=0.8,
            wave_phase=cyc,
            head_lift=-3.0 - 5.0 * howl,
            head_reach=1.0,
            tail_wag=24.0 * math.sin(cyc * 2.0),
            ear_droop=6.0 + 2.0 * c,
            ear_sweep=5.0 * s,
            eye_open=0.85 + 0.15 * c,
            pupil_shift=-0.5,
            mouth_open=0.15 + 0.72 * howl,
            tongue=0.15 * howl,
            near_front_lift=2.0 * howl,
            frill_spread=1.0 + 0.12 * howl,
        )

    if animation == "wall_walk":
        return Pose(
            center=(65.0 + 1.6 * abs(s), 64.0),
            angle=-90.0 + 2.0 * s,
            stretch=0.93 + 0.03 * c,
            squash=0.94,
            wave=2.4,
            wave_phase=cyc,
            head_lift=-0.8 * abs(s),
            tail_wag=14.0 * math.sin(cyc + 0.4),
            ear_droop=13.0,
            ear_sweep=-3.0 * s,
            eye_open=1.0,
            pupil_shift=0.8,
            near_front_lift=max(0.0, s) * 4.0,
            near_rear_lift=max(0.0, -s) * 4.0,
            far_front_lift=max(0.0, -s) * 2.6,
            far_rear_lift=max(0.0, s) * 2.6,
            frill_spread=0.92,
        )

    if animation == "ceiling_walk":
        return Pose(
            center=(64.0, 49.0 + 1.2 * abs(s)),
            angle=180.0 + 2.0 * s,
            stretch=0.96 + 0.03 * c,
            squash=0.94,
            wave=2.4,
            wave_phase=cyc,
            tail_wag=15.0 * math.sin(cyc - 0.3),
            ear_droop=17.0,
            ear_sweep=-3.0 * s,
            eye_open=1.0,
            pupil_shift=0.7,
            near_front_lift=max(0.0, s) * 3.6,
            near_rear_lift=max(0.0, -s) * 3.6,
            far_front_lift=max(0.0, -s) * 2.4,
            far_rear_lift=max(0.0, s) * 2.4,
            frill_spread=0.88,
        )

    if animation == "hurt":
        hit = math.sin(math.pi * u)
        shake = -1.0 if frame_idx % 2 else 1.0
        return Pose(
            center=(64.0 - 5.0 * hit + shake * hit, 72.0 + 1.5 * hit),
            angle=8.0 * hit * shake,
            stretch=1.0 - 0.15 * hit,
            squash=1.0 + 0.16 * hit,
            wave=0.5,
            tail_wag=-18.0 * hit,
            ear_droop=5.0,
            ear_sweep=-18.0 * hit,
            eye_open=max(0.08, 1.0 - 1.35 * hit),
            mouth_open=0.25 * hit,
            near_front_lift=2.5 * hit,
            near_rear_lift=2.0 * hit,
            frill_spread=1.0 - 0.25 * hit,
            impact=hit,
        )

    if animation == "death":
        fall = _smooth(u)
        flatten = _smooth(max(0.0, (u - 0.36) / 0.64))
        return Pose(
            center=(64.0 - 5.0 * fall, 71.0 + 18.0 * flatten),
            angle=18.0 * fall,
            stretch=1.0 + 0.18 * flatten,
            squash=1.0 - 0.52 * flatten,
            wave=(1.0 - flatten) * 0.6,
            head_lift=2.0 * flatten,
            head_reach=-2.0 * flatten,
            tail_wag=-22.0 * fall,
            ear_droop=10.0 + 10.0 * flatten,
            ear_sweep=-12.0 * fall,
            eye_open=max(0.0, 1.0 - 2.4 * fall),
            mouth_open=0.12 * (1.0 - flatten),
            near_front_lift=1.5 * fall,
            near_rear_lift=1.0 * fall,
            frill_spread=max(0.45, 1.0 - 0.55 * flatten),
            death=flatten,
        )

    raise ValueError(f"unknown animation: {animation}")


def _local_to_world(point: Point, pose: Pose) -> Point:
    x = point[0] * pose.stretch
    y = point[1] * pose.squash
    a = math.radians(pose.angle)
    ca, sa = math.cos(a), math.sin(a)
    return (
        pose.center[0] + x * ca - y * sa,
        pose.center[1] + x * sa + y * ca,
    )


def _vector_to_world(vector: Point, pose: Pose) -> Point:
    x = vector[0] * pose.stretch
    y = vector[1] * pose.squash
    a = math.radians(pose.angle)
    ca, sa = math.cos(a), math.sin(a)
    return (x * ca - y * sa, x * sa + y * ca)


def _centerline(pose: Pose, count: int = 28) -> list[Point]:
    points: list[Point] = []
    for i in range(count):
        q = i / (count - 1)
        x = _lerp(-39.0, 27.0 + pose.head_reach * 0.42, q)
        taper = math.sin(math.pi * q)
        y = (
            math.sin(q * math.tau * 1.55 + pose.wave_phase)
            * pose.wave
            * (0.30 + 0.70 * taper)
        )
        y += pose.head_lift * _smooth(max(0.0, (q - 0.67) / 0.33))
        points.append((x, y))
    return points


def _radius(q: float, pose: Pose) -> float:
    # A true slug taper: narrow tail root, broad velvet mantle, then a
    # purposeful head lobe.  The old puppy slugs are long cylinders; this
    # pear-shaped envelope is a major part of the new variant's identity.
    tail_open = _smooth(min(1.0, q / 0.30))
    mantle = 8.0 + 7.4 * (math.sin(math.pi * q) ** 0.62)
    shoulder = 3.4 * math.exp(-((q - 0.70) ** 2) / 0.055)
    head = 5.8 * math.exp(-((q - 0.94) ** 2) / 0.018)
    r = (mantle + shoulder + head) * (0.42 + 0.58 * tail_open)
    return r * (1.0 - 0.28 * pose.death)


def _body_outline(pose: Pose, inset: float = 0.0) -> list[Point]:
    line = _centerline(pose)
    upper: list[Point] = []
    lower: list[Point] = []
    for i, (x, y) in enumerate(line):
        q = i / (len(line) - 1)
        prev = line[max(0, i - 1)]
        nxt = line[min(len(line) - 1, i + 1)]
        tx, ty = nxt[0] - prev[0], nxt[1] - prev[1]
        length = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / length, tx / length
        r = max(1.0, _radius(q, pose) - inset)
        upper.append(_local_to_world((x - nx * r, y - ny * r), pose))
        lower.append(_local_to_world((x + nx * r, y + ny * r), pose))
    return upper + list(reversed(lower))


def _draw_poly(
    layer: Image.Image,
    points: Sequence[Point],
    fill: str | RGBA,
    outline: str | RGBA | None = None,
    width: float = 1.0,
) -> None:
    d = blending_draw(layer)
    fill_rgba = _rgba(fill) if isinstance(fill, str) else fill
    outline_rgba = _rgba(outline) if isinstance(outline, str) else outline
    p = _pts(points)
    d.polygon(p, fill=fill_rgba)
    if outline_rgba is not None:
        d.line(p + [p[0]], fill=outline_rgba, width=_s(width), joint="curve")


def _draw_line(
    layer: Image.Image,
    points: Sequence[Point],
    fill: str | RGBA,
    width: float,
) -> None:
    d = blending_draw(layer)
    rgba = _rgba(fill) if isinstance(fill, str) else fill
    d.line(_pts(points), fill=rgba, width=_s(width), joint="curve")


def _draw_ellipse(
    layer: Image.Image,
    center: Point,
    rx: float,
    ry: float,
    angle: float,
    fill: str | RGBA,
    outline: str | RGBA | None = None,
    width: float = 1.0,
) -> None:
    _draw_poly(layer, _ellipse_points(center, rx, ry, angle), fill, outline, width)


def _ear_shape(pose: Pose, near: bool) -> tuple[list[Point], list[Point], Point, Point]:
    base_local = (20.0 + pose.head_reach * .42 if not near else 23.5 + pose.head_reach * .42,
                  (-12.0 if not near else -10.5) + pose.head_lift)
    base = _local_to_world(base_local, pose)
    back = _vector_to_world((-13.0 - pose.ear_sweep * 0.18, -6.5), pose)
    side = _vector_to_world((-3.0, 2.0), pose)
    # Gravity remains screen-down even when the animal is on a wall/ceiling.
    tip = (
        base[0] + back[0] + side[0],
        base[1] + back[1] + side[1] + pose.ear_droop * (1.0 if near else 0.88),
    )
    width = 7.0 if near else 6.2
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    length = math.hypot(dx, dy) or 1.0
    px, py = -dy / length, dx / length
    left0 = (base[0] + px * width * 0.45, base[1] + py * width * 0.45)
    right0 = (base[0] - px * width * 0.45, base[1] - py * width * 0.45)
    left1 = (tip[0] + px * width * 0.10, tip[1] + py * width * 0.10)
    right1 = (tip[0] - px * width * 0.10, tip[1] - py * width * 0.10)
    c1 = (base[0] + dx * 0.35 + px * width, base[1] + dy * 0.35 + py * width)
    c2 = (tip[0] - dx * 0.22 + px * width * 0.55, tip[1] - dy * 0.22 + py * width * 0.55)
    c3 = (tip[0] - dx * 0.22 - px * width * 0.55, tip[1] - dy * 0.22 - py * width * 0.55)
    c4 = (base[0] + dx * 0.35 - px * width, base[1] + dy * 0.35 - py * width)
    outer = _bezier(left0, c1, c2, left1, 12) + _bezier(
        right1, c3, c4, right0, 12
    )
    inner_base = (base[0] + dx * 0.16, base[1] + dy * 0.16)
    inner_tip = (tip[0] - dx * 0.13, tip[1] - dy * 0.13)
    inner = _bezier(
        (inner_base[0] + px * width * 0.22, inner_base[1] + py * width * 0.22),
        (base[0] + dx * 0.45 + px * width * 0.42, base[1] + dy * 0.45 + py * width * 0.42),
        (tip[0] - dx * 0.24 + px * width * 0.18, tip[1] - dy * 0.24 + py * width * 0.18),
        inner_tip,
        12,
    ) + _bezier(
        inner_tip,
        (tip[0] - dx * 0.24 - px * width * 0.18, tip[1] - dy * 0.24 - py * width * 0.18),
        (base[0] + dx * 0.45 - px * width * 0.42, base[1] + dy * 0.45 - py * width * 0.42),
        (inner_base[0] - px * width * 0.22, inner_base[1] - py * width * 0.22),
        12,
    )
    return outer, inner, base, tip


def _tail_shape(pose: Pose) -> list[Point]:
    x, y = _centerline(pose)[1]
    root = _local_to_world((x, y), pose)
    back = _vector_to_world((-11.0, -1.0), pose)
    up = _vector_to_world((0.0, -7.0), pose)
    wag = math.radians(pose.tail_wag)
    vx = back[0] * math.cos(wag) - back[1] * math.sin(wag)
    vy = back[0] * math.sin(wag) + back[1] * math.cos(wag)
    tip = (root[0] + vx + up[0] * 0.45, root[1] + vy + up[1] * 0.45)
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    length = math.hypot(dx, dy) or 1.0
    px, py = -dy / length, dx / length
    width = 6.4 * (1.0 - 0.35 * pose.death)
    return _bezier(
        (root[0] + px * width, root[1] + py * width),
        (root[0] + dx * 0.45 + px * width * 1.1, root[1] + dy * 0.45 + py * width * 1.1),
        (tip[0] - dx * 0.18 + px * width * 0.45, tip[1] - dy * 0.18 + py * width * 0.45),
        tip,
        12,
    ) + _bezier(
        tip,
        (tip[0] - dx * 0.18 - px * width * 0.45, tip[1] - dy * 0.18 - py * width * 0.45),
        (root[0] + dx * 0.45 - px * width * 1.1, root[1] + dy * 0.45 - py * width * 1.1),
        (root[0] - px * width, root[1] - py * width),
        12,
    )


def _lobe_shape(pose: Pose, x: float, lift: float, near: bool) -> list[Point]:
    line = _centerline(pose)
    nearest = min(line, key=lambda p: abs(p[0] - x))
    base = _local_to_world((x, nearest[1] + 10.0 - lift * 0.18), pose)
    down = _vector_to_world((0.0, 8.0 - lift), pose)
    fore = _vector_to_world((6.5 if x > 0 else -5.5, 1.0), pose)
    tip = (base[0] + down[0] + fore[0], base[1] + down[1] + fore[1])
    width = 5.6 if near else 4.8
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    length = math.hypot(dx, dy) or 1.0
    px, py = -dy / length, dx / length
    return _bezier(
        (base[0] + px * width, base[1] + py * width),
        (base[0] + dx * 0.35 + px * width * 1.1, base[1] + dy * 0.35 + py * width * 1.1),
        (tip[0] - dx * 0.18 + px * width * 0.5, tip[1] - dy * 0.18 + py * width * 0.5),
        tip,
        10,
    ) + _bezier(
        tip,
        (tip[0] - dx * 0.18 - px * width * 0.5, tip[1] - dy * 0.18 - py * width * 0.5),
        (base[0] + dx * 0.35 - px * width * 1.1, base[1] + dy * 0.35 - py * width * 1.1),
        (base[0] - px * width, base[1] - py * width),
        10,
    )


# ---- The rig ---------------------------------------------------------------------
#
# The slug is drawn as a rig of pieces, composited in ``LAYER_ORDER``: each
# piece is painted ONCE on a scratch canvas with its anchor at ``HOME``, cut
# to what it covers, and placed (and turned by the body's angle, or by its own
# direction) through ``shape_rig``. A part flipbook stores each once.
#
# * the tail, an ear, a foot lobe: one piece per half pixel of its length,
#   turned from its root to its tip;
# * a frill leaf, the paw pad, the head and the face details: painted in the
#   body's own frame (level), one piece per (rounded) pose value they read,
#   turned with the body;
# * the body with its belly band truly bends every frame (its travelling wave,
#   its squash and stretch): one piece a frame.
#
# The art is painted at ``ART_SCALE`` and placed ``GUTTER`` pixels in, the old
# design-scale sampling gutter, and the frame is reduced by its whole
# supersample, so each piece reduces once.

ART_SCALE = 124.0 / 128.0
GUTTER = 2.0
#: Where a piece's anchor is painted on the scratch canvas (frame pixels of
#: the design); the canvas is twice it.
HOME = (64.0, 64.0)
_PIECES: dict[tuple, object] = {}


def _piece(key: tuple, paint):
    """``(raster, anchor)``: what ``paint(canvas)`` paints with its anchor at
    ``HOME``, cut to its box; ``None`` when it paints nothing."""
    if key not in _PIECES:
        size = int(math.ceil(2 * HOME[0] * SUPER * ART_SCALE)), int(math.ceil(2 * HOME[1] * SUPER * ART_SCALE))
        canvas = Image.new("RGBA", size, (0, 0, 0, 0))
        paint(canvas)
        box = canvas.getchannel("A").getbbox()
        _PIECES[key] = None if box is None else (
            canvas.crop(box),
            (HOME[0] * SUPER * ART_SCALE - box[0], HOME[1] * SUPER * ART_SCALE - box[1]),
        )
    return _PIECES[key]


class _Stage:
    """The frame's pieces, composited in ``LAYER_ORDER`` (paint order within a
    layer)."""

    def __init__(self) -> None:
        self.entries: list[tuple[int, int, tuple, object, Point, float, str]] = []

    def put(self, layer: str, key: tuple, paint, anchor: Point, degrees: float, name: str) -> None:
        self.entries.append((LAYER_ORDER[layer], len(self.entries), key, paint, anchor, degrees, name))

    def compose(self) -> Image.Image:
        from ...authoring import shape_rig

        canvas = Image.new("RGBA", WORK_SIZE, (0, 0, 0, 0))
        for _order, _seq, key, paint, anchor, degrees, name in sorted(self.entries, key=lambda e: (e[0], e[1])):
            part = _piece(key, paint)
            if part is None:
                continue
            at = ((anchor[0] * ART_SCALE + GUTTER) * SUPER, (anchor[1] * ART_SCALE + GUTTER) * SUPER)
            shape_rig.place(canvas, part, at, degrees, name)
        return rigdoc.downsampled_canvas(canvas, FRAME_SIZE, Image.Resampling.LANCZOS)


def _to_local(anchor: Point, angle_deg: float):
    """World points into a piece's frame: ``anchor`` at ``HOME``, turned back
    by ``angle_deg``."""
    a = math.radians(-angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def f(p: Point) -> Point:
        dx, dy = p[0] - anchor[0], p[1] - anchor[1]
        return (HOME[0] + dx * ca - dy * sa, HOME[1] + dx * sa + dy * ca)

    return f


def _direction(a: Point, b: Point) -> tuple[float, float]:
    """Length and angle (degrees) from ``a`` to ``b``."""
    return math.hypot(b[0] - a[0], b[1] - a[1]), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _level(pose: Pose) -> Pose:
    """``pose`` with its body at ``HOME``, level: a body-frame piece's pose."""
    return replace(pose, center=HOME, angle=0.0)


def _q(value: float, step: float = 0.01) -> float:
    return round(value / step) * step


def _stage_motion_back(stage: _Stage, pose: Pose, animation: str) -> None:
    if animation != "walk":
        return
    # Small body-relative wake ticks communicate propulsion without a
    # ground shadow or detached speed cloud.
    phase = pose.wave_phase
    for i in range(3):
        alpha = 120 - i * 26
        x0 = 30.0 - i * 6.0 + math.sin(phase + i) * 1.2
        y0 = 82.0 + i * 2.0
        stage.put(
            "motion_back",
            ("tick", alpha),
            lambda c, alpha=alpha: _draw_line(c, [HOME, (HOME[0] - 4.5, HOME[1] + 0.8)], _rgba(MOTION, alpha), 1.2),
            (x0, y0),
            0.0,
            f"tick_{i}",
        )


def _stage_leaf(stage: _Stage, layer: str, kind: tuple, polys, base: Point, tip: Point, name: str) -> None:
    """A tail, ear or lobe: one piece per half pixel of its length, painted
    from ``base`` along +x and turned to ``tip``. ``polys(local)`` paints it
    with world points mapped by ``local``."""
    length, angle = _direction(base, tip)
    local = _to_local(base, angle)
    stage.put(layer, kind + (_q(length, 0.5),), lambda c: polys(c, local), base, angle, name)


def _stage_tail_and_ears(stage: _Stage, pose: Pose) -> None:
    tail = _tail_shape(pose)
    root = ((tail[0][0] + tail[-1][0]) / 2.0, (tail[0][1] + tail[-1][1]) / 2.0)
    _stage_leaf(
        stage, "tail", ("tail", _q(pose.death, 0.05)),
        lambda c, f: (_draw_poly(c, [f(p) for p in tail], BODY_DARK, OUTLINE, 1.35),
                      _draw_line(c, [f(p) for p in tail[2:10]], BODY_LIGHT, 1.25)),
        root, tail[11], "tail",
    )
    far_outer, far_inner, far_base, far_tip = _ear_shape(pose, near=False)

    def far_ear(c, f) -> None:
        _draw_poly(c, [f(p) for p in far_outer], EAR_OUTER, OUTLINE, 1.4)
        _draw_poly(c, [f(p) for p in far_inner], _rgba(EAR_INNER, 205), None)

    _stage_leaf(stage, "far_ear", ("far_ear",), far_ear, far_base, far_tip, "far_ear")
    near_outer, near_inner, near_base, near_tip = _ear_shape(pose, near=True)
    gleam = pose.death < 0.8

    def near_ear(c, f) -> None:
        _draw_poly(c, [f(p) for p in near_outer], EAR_OUTER, OUTLINE, 1.5)
        _draw_poly(c, [f(p) for p in near_inner], EAR_INNER, None)
        if gleam:
            _draw_line(c, [f(p) for p in near_inner[: max(3, len(near_inner) // 3)]], _rgba(EAR_GLEAM, 180), 1.0)

    _stage_leaf(stage, "near_ear", ("near_ear", gleam), near_ear, near_base, near_tip, "near_ear")


def _stage_lobes(stage: _Stage, pose: Pose) -> None:
    far_specs = [(-17.0, pose.far_rear_lift), (14.0, pose.far_front_lift)]
    near_specs = [(-11.0, pose.near_rear_lift), (21.0, pose.near_front_lift)]
    for i, (x, lift) in enumerate(far_specs):
        shape = _lobe_shape(pose, x, lift, near=False)
        base = ((shape[0][0] + shape[-1][0]) / 2.0, (shape[0][1] + shape[-1][1]) / 2.0)
        _stage_leaf(
            stage, "far_lobes", ("far_lobe", _q(pose.stretch, .025), _q(pose.squash, .025)),
            lambda c, f, shape=shape: _draw_poly(c, [f(p) for p in shape], BODY_DARK, OUTLINE, 1.2),
            base, shape[9], f"far_lobe_{i}",
        )
    for i, (x, lift) in enumerate(near_specs):
        shape = _lobe_shape(pose, x, lift, near=True)
        base = ((shape[0][0] + shape[-1][0]) / 2.0, (shape[0][1] + shape[-1][1]) / 2.0)
        def paint(c, f, shape=shape, base=base):
            _draw_poly(c, [f(p) for p in shape], BODY_MID, OUTLINE, 1.2)
            _draw_line(c, [f(p) for p in shape[2:8]], BODY_LIGHT, .9)
            # Local +x runs down the lobe. Paw markings live *inside* it.
            tip=f(shape[9]); length=tip[0]-HOME[0]
            px=HOME[0]+length*.59; py=HOME[1]
            _draw_ellipse(c,(px,py),1.55,2.,0,PAD,"#65405f",.55)
            for dy in (-1.7,0.,1.7):
                _draw_ellipse(c,(px+2.1,py+dy),.58,.65,0,EAR_GLEAM)
        _stage_leaf(stage, "near_lobes", ("near_lobe", _q(pose.stretch,.025), _q(pose.squash,.025)),
                    paint,base,shape[9],f"near_lobe_{i}")


def _skin_point(pose: Pose, u: float, v: float, line=None) -> Point:
    """Material coordinates: u follows the mantle, v spans its local radius."""
    line = _centerline(pose, 65) if line is None else line
    u = max(0., min(1., u))
    i = min(63, max(0, int(u*64)))
    f = u*64-i
    a,b = line[i:i+2]
    x,y = (_lerp(a[j],b[j],f) for j in (0,1))
    dx,dy = b[0]-a[0],b[1]-a[1]
    l = math.hypot(dx,dy) or 1.
    r = _radius(u,pose)
    return _local_to_world((x-dy/l*r*v,y+dx/l*r*v),pose)


# Fixed locations and color families; never reseed per animation frame.
# Large eyes give the texture a face-like reading at gameplay resolution.
DREAM_EYES = (
    (.13,-.02,.055,.23,0), (.25,-.43,.070,.29,1),
    (.28,.34,.048,.21,2), (.41,-.12,.043,.25,2), (.50,-.09,.047,.28,0),
    (.55,-.59,.043,.17,0), (.61,.46,.057,.21,1),
    (.70,-.25,.065,.30,0), (.82,.28,.050,.19,2),
    (.89,-.45,.040,.20,1), (.19,.55,.032,.14,2),
)
DREAM_COLORS = (
    ("#866eab","#d0a1a6","#ebd1ae","#926936"),
    ("#6f9293","#b4c0a6","#e9d9b3","#6d9d91"),
    ("#8b638d","#c8a1c3","#e5cdb2","#b17b54"),
)


def _paint_body(c, pose: Pose) -> None:
    """Paint a soft mantle in its deforming material coordinates.

    The rosettes, small faces and eye glints follow the same surface as the
    traveling body wave; nothing is stamped in screen coordinates.
    """
    _draw_poly(c, _body_outline(pose), BODY_MID, OUTLINE, 1.55)
    line = _centerline(pose,65)
    def sp(u,v): return _skin_point(pose,u,v,line)
    def band(v0,v1,col):
        us = [i/48 for i in range(1,48)]
        _draw_poly(c,[sp(u,v0(u)) for u in us]+[sp(u,v1(u)) for u in reversed(us)],col)
    band(lambda u:-.92,lambda u:.15+.08*math.sin(u*13),BODY_DARK)
    band(lambda u:-.74+.06*math.sin(18*u),lambda u:.55+.05*math.cos(22*u),BODY_LIGHT)
    band(lambda u:-.86,lambda u:-.66+.05*math.sin(u*24),"#9d82be")
    band(lambda u:.63+.04*math.sin(25*u),lambda u:.93,BELLY)
    _draw_line(c,[sp(i/36,.72+.05*math.sin(i*.7)) for i in range(2,35)],"#f4ddc4",.85)
    # Small elongated islands of color, with nested contour rings rather than
    # a grid of identical dots. A handful echo the dream eyes at finer scale.
    for i in range(36):
        u=.07+((i*37)%89)/100.
        v=-.68+((i*19)%71)/55.
        if any(((u-eu)/(ru*1.25))**2+((v-ev)/(rv*1.18))**2 < 1 for eu,ev,ru,rv,_ in DREAM_EYES):
            continue
        col = ("#9880b6","#d6b7d0","#9eb5ab","#d5b596")[i%4]
        du=.011+.006*(i%3); dv=.06+.014*(i%4)
        _draw_poly(c,[sp(u+du*math.cos(t*math.tau/16),v+dv*math.sin(t*math.tau/16)) for t in range(16)],col)
    # Swirling, organic contours follow the local body wave, even on ceilings.
    for j,(u,v,ru,rv,style) in enumerate(DREAM_EYES):
        dark,mid,pale,iris=DREAM_COLORS[style]
        def ring(scale, col, offset=0., ripple=0.):
            pts=[]
            for k in range(36):
                a=math.tau*k/36
                wob=1+ripple*math.sin(3*a+j*1.7)+ripple*.4*math.cos(5*a)
                pts.append(sp(u+ru*scale*math.cos(a)*wob+offset,v+rv*scale*math.sin(a)*wob))
            _draw_poly(c,pts,col)
        ring(1.29,dark,ripple=.16)
        ring(1.08,mid,ripple=.09)
        ring(.84,pale,ripple=.04)
        ring(.64,dark,ripple=.025)
        # No white sclera floating on the skin: the orbit itself is a ring.
        # Some eyes remain quietly closed while their neighbors look around.
        shut = pose.eye_open <= .12 and j%3==0 or pose.death>.64+(j%3)*.09
        if shut:
            ring(.48,mid)
            _draw_line(c,[sp(u-ru*.47,v),sp(u,v+rv*.09),sp(u+ru*.47,v)],OUTLINE,.75)
        else:
            look=.09*math.sin(pose.wave_phase*.7+j*1.61)+.028*pose.pupil_shift
            ring(.48,iris,look*ru)
            ring(.27,EYE_PUPIL,look*ru)
            gl=sp(u+look*ru-ru*.16,v-rv*.17)
            _draw_ellipse(c,gl,.65,.55,0,"#f8ebcb")
        # A few broken filigree strokes concentric to the orbital ridge.
        for phase in (0.4,3.6):
            pts=[sp(u+ru*1.39*math.cos(phase+k*.13),v+rv*1.37*math.sin(phase+k*.13)) for k in range(9)]
            _draw_line(c,pts,"#dfc3c2",.5)

    # A pair of partial puppy faces emerge *inside* the eye-patterned skin.
    # The existing rosettes become their eyes; their pale muzzles and tiny
    # noses are surface patches, neither a second sprite nor a decal in world
    # space. Unlike the dorsal buds they cannot detach from the soft mantle.
    for u,v,du,dv,direction in ((.46,.23,.093,.21,1),(.72,.12,.069,.19,-1)):
        def patch(cx,cy,rx,ry,col):
            _draw_poly(c,[sp(cx+rx*math.cos(k*math.tau/24),cy+ry*math.sin(k*math.tau/24)) for k in range(24)],col)
        # Muzzle emerges from the contour rings; a tiny lip crease follows it.
        patch(u,v,du,dv,"#c6a5bc")
        patch(u+direction*.011,v-.014,du*.75,dv*.72,"#ddc2ae")
        patch(u+direction*du*.24,v-.035,du*.29,dv*.30,"#705069")
        _draw_line(c,[sp(u-direction*du*.25,v+.07),sp(u,v+.10),sp(u+direction*du*.52,v+.055)],"#79566e",.62)
    # Fractal suggestion at sub-eye scale: small, broken ridges and flecks
    # weave the large motifs together without using unstable screen noise.
    for i in range(30):
        u=.075+(i*47%85)*.010
        v=-.73+(i*31%45)*.026
        if any(((u-eu)/(ru*1.33))**2+((v-ev)/(rv*1.33))**2 < 1 for eu,ev,ru,rv,_ in DREAM_EYES):
            continue
        _draw_line(c,[sp(u-.012,v+.035),sp(u,v-.013),sp(u+.014,v+.022)],
                   ("#967caa","#e2c6d0","#acc3b0")[i%3],.47)


def _stage_body(stage: _Stage, pose: Pose) -> None:
    level = _level(pose)
    # A changing soft-body raster is a local flipbook part. The surrounding
    # anatomy is still independently placed and interpolated.
    key = ("body", pose.wave_phase, pose.eye_open, pose.pupil_shift,
           pose.stretch, pose.squash, pose.wave, pose.head_lift,
           pose.head_reach, pose.death)
    stage.put("body", key, lambda c: _paint_body(c, level), pose.center, pose.angle, "body")


def _dream_bud(c, size: float, blink: bool, variant: int) -> None:
    x,y=HOME
    # A left-facing face, a frontal puppy, and a right-facing puppy: the
    # repeated dogs have the same color vocabulary but distinct morphologies.
    turn=(-.90,0.,.85)[variant]
    def pt(dx,dy): return x+size*dx,y+size*dy
    def ellipse(dx,dy,rx,ry,color,edge=None,stroke=.7,angle=0.):
        _draw_ellipse(c,pt(dx,dy),size*rx,size*ry,angle,color,edge,stroke)
    def poly(points,col,edge=None,stroke=.7):
        _draw_poly(c,[pt(*p) for p in points],col,edge,stroke)
    fill=("#bb9aaf","#c7aa99","#b0afad")[variant]
    # Deep, broad roots overlap the mantle, like a face coalescing from fur.
    poly([(-6,2),(-7,-4),(-6,-7.4),(-2.5,-6),(3,-6),(6,-8),(7,-4),(6.5,1.8)],BODY_DARK,OUTLINE,.85)
    ellipse(-.8,-2.3,5.6,5.7,fill,OUTLINE,.65)
    ellipse(-4.3,-4.0,2.05,3.0,"#876780",OUTLINE,.6,angle=-28)
    ellipse(-4.6,-4.2,1.1,1.9,EAR_INNER,None,angle=-28)
    ellipse(3.6,-4.7,1.8,2.8,BODY_DARK,OUTLINE,.5,angle=26)
    for dx, factor in ((-2.0,1.-.40*max(turn,0)),(2.2,1.-.40*max(-turn,0))):
        dx+=turn*1.25
        if blink:
            _draw_line(c,[pt(dx-1,-3.7),pt(dx,-3.45),pt(dx+1,-3.7)],OUTLINE,.6)
        else:
            ellipse(dx,-3.9,1.55*factor,1.55,MUZZLE_LIGHT,OUTLINE,.45)
            ellipse(dx+.27*turn,-3.8,.90*factor,1.04,"#775e47")
            ellipse(dx+.27*turn,-3.8,.58*factor,.71,NOSE)
            ellipse(dx-.24,-4.25,.31,.30,BODY_GLEAM)
    ellipse(2.9*turn,-.65,3.4,2.35,MUZZLE_LIGHT,OUTLINE,.55)
    ellipse(3.75*turn,-1.45,1.45,1.,NOSE)
    _draw_line(c,[pt(2.9*turn-1.3,.15),pt(2.9*turn,.75),pt(2.9*turn+1.5,.35)],OUTLINE,.55)
    # The bottom of the face dissolves into a collar of mantle color.
    poly([(-5,1.0),(-2.8,2.0),(-1.5,1.4),(.5,3),(2.7,1.6),(5.2,1.0),(6.5,3.4),(0,4.4),(-6,3.2)],BODY_MID)
    _draw_line(c,[pt(-4,2.7),pt(-1.8,3.2),pt(0,2.8),pt(2.3,3.1),pt(4.5,2.6)],BODY_LIGHT,.7)


def _stage_dorsal(stage: _Stage, pose: Pose) -> None:
    # Alternate protruding faces and a half-submerged ocular frill. The
    # surface point (rather than a static x/y) is shared with the mantle.
    for i,(u,base_size) in enumerate(((.29,.84),(.49,1.04),(.68,.72))):
        size=max(.25,base_size*pose.frill_spread*(1.-.58*pose.death))
        anchor=_skin_point(pose,u,-.80)
        wink=pose.eye_open<=.12 and i!=1 or pose.death>.45+i*.12
        tilt=pose.angle+math.sin(pose.wave_phase+i*1.5)*5
        key=("dream_bud",i,round(size,3),wink)
        stage.put("dorsal",key,lambda c,size=size,wink=wink,i=i:_dream_bud(c,size,wink,i),anchor,tilt,f"frill_{i}")


def _head_center(pose: Pose) -> Point:
    return _local_to_world((29.0 + pose.head_reach * 0.42, -1.5 + pose.head_lift), pose)


def _head_point(x: float, y: float, flatten: float=1.) -> Point:
    return HOME[0]+x, HOME[1]+y*flatten


def _paint_head(c, flatten: float) -> None:
    """One continuous puppy skull with an irregular cheek-to-mantle join."""
    def poly(points,col,edge=None,w=1.):
        _draw_poly(c,[_head_point(x,y,flatten) for x,y in points],col,edge,w)
    def curve(a,b,d,e): return _bezier(a,b,d,e,16)
    def ellipse(x,y,rx,ry,col,edge=None,w=.8,angle=0.):
        _draw_ellipse(c,_head_point(x,y,flatten),rx,ry*flatten,angle,col,edge,w)
    skull=(curve((-15,9),(-21,-1),(-15,-15),(-4,-15.6))+
           curve((-4,-15.6),(6,-17),(12,-11),(13,-5.5))+
           curve((13,-5.5),(16,-3.8),(20,-2.6),(23,-.8))+
           curve((23,-.8),(25,2),(22,7),(15.4,8.0))+
           curve((15.4,8),(8.2,9),(7.4,14),(-2,14))+
           curve((-2,14),(-7,14),(-11,11),(-15,9)))
    poly(skull,BODY_LIGHT,OUTLINE,1.35)
    poly(curve((-14,-8),(-9,-15),(2,-16),(7,-11))+
         curve((7,-11),(1,-10),(-3,-6),(-6,4))+
         curve((-6,4),(-10,11),(-15,6),(-16,1)),"#a18ab9")
    # Warm muzzle blends into the cheek. The lip contour is the skull's
    # lower silhouette; the only separate lower mouth piece is the jaw.
    muzzle=curve((1,1),(6,-3),(9,-5),(14,-4.3))+curve((14,-4.3),(18,-3),(22,-2),(23,-.5))+curve((23,-.5),(24,4),(20,7),(14.8,7.4))+curve((14.8,7.4),(8.3,8.2),(3,9),(1,4))
    poly(muzzle,MUZZLE)
    poly(curve((4,0),(8,-2.4),(12,-4),(17,-2.3))+curve((17,-2.3),(13,-.8),(12,1.6),(8.5,2.1))+curve((8.5,2.1),(6,2.5),(5,1.7),(4,0)),MUZZLE_LIGHT)
    ellipse(21.5,.35,3.6,2.8,NOSE,OUTLINE,.7,angle=9)
    ellipse(20.5,-.65,1.2,.55,"#917c92")
    # Layered ear-side cheek swirls echo the orbit rosettes in the mantle.
    for x,y,rx,ry in ((-11,1.5,3.5,2.8),(-8,7,2.6,1.7)):
        ellipse(x,y,rx,ry,"#8b759e")
        ellipse(x,y,rx*.75,ry*.67,"#cfadd0")
        ellipse(x,y,rx*.35,ry*.37,"#96719a")
    # A smaller eye is only half-resolved in the cheek's spiral, as in
    # the early feature-visualization images; the main eyes remain dominant.
    ellipse(-10.6,1.8,2.5,1.75,"#d2bbc1")
    ellipse(-10.3,1.7,1.33,1.23,"#ad805b")
    ellipse(-10.2,1.7,.65,.78,EYE_PUPIL)
    ellipse(-10.6,1.25,.33,.29,BODY_GLEAM)
    for x,y in ((12,4.1),(15,3.5),(17.3,4.6)):
        ellipse(x,y,.55,.45,"#a77b7e")
    _draw_line(c,[_head_point(x,y,flatten) for x,y in ((3,6.8),(6,8.0),(9,8.0),(13,7.2),(18,6.5),(22,4.6))],"#493649",.85)


def _paint_jaw(c, flatten: float) -> None:
    # Local origin is the actual hinge under the cheek. Tongue is inside the
    # jaw, and never a stretched texture connecting the upper and lower lips.
    def pts(seq): return [_head_point(x,y,flatten) for x,y in seq]
    jaw=(_bezier((-2,-1),(2,-2.7),(13,-1.8),(20,-2.8),12)+
         _bezier((20,-2.8),(22,-2),(20,3),(15.5,3.6),12)+
         _bezier((15.5,3.6),(5,5.8),(0,3.2),(-2,-1),12))
    _draw_poly(c,pts(jaw),MUZZLE,OUTLINE,1.1)
    tongue=_bezier((3,-.6),(7,-2),(14,-2.7),(16,-1.6),12)+_bezier((16,-1.6),(14,0),(7,1.1),(3,-.6),12)
    _draw_poly(c,pts(tongue),TONGUE,"#975a80",.5)
    _draw_line(c,pts(((7,-.6),(12,-.9),(15,-1.4))),"#f8aabc",.55)


def _paint_eyes(c, openness: float, shift: float, flatten: float) -> None:
    for x,y,rx,ry,weight in ((-1.8,-6.1,3.6,4.2,.65),(7.0,-5.2,4.6,4.8,1.)):
        def oval(dx,dy,ax,ay,col,edge=None,w=.8,angle=0.):
            _draw_ellipse(c,_head_point(x+dx,y+dy,flatten),ax,ay*flatten,angle,col,edge,w)
        # Fur brow and orbital pigment, not two pasted-on white discs.
        oval(-.25,-.25,rx+1.05,ry+1.1,"#8b719e",angle=-12)
        _draw_line(c,[_head_point(x-rx*.85,y-ry-.8,flatten),_head_point(x,y-ry-1.5,flatten),_head_point(x+rx*.7,y-ry-.9,flatten)],BODY_DARK,1.)
        if openness<=.12:
            oval(0,0,rx,ry*.68,BODY_LIGHT)
            _draw_line(c,[_head_point(x-rx,y,flatten),_head_point(x,y+1,flatten),_head_point(x+rx,y-.2,flatten)],OUTLINE,1.15)
        else:
            ry*=max(.23,openness)
            oval(0,0,rx,ry,EYE_WHITE,OUTLINE,.8)
            sx=max(-rx*.21,min(rx*.21,shift*.60*weight))
            oval(sx,.05,rx*.70,ry*.84,EYE_IRIS,"#82533d",.55)
            oval(sx+.1,.1,rx*.37,ry*.56,EYE_PUPIL)
            oval(sx-.7,-ry*.33,.8,.7,"#fff3d6")


def _stage_face(stage: _Stage, pose: Pose) -> None:
    # A single rotating jaw, two independently changing eyes, and one skull.
    # The visible jaw gap is empty space, not a changing ellipse of black.
    anchor=_head_center(pose)
    flatten=round(1.-.43*pose.death,3)
    hinge=(-.5,5.3*flatten)
    a=math.radians(pose.angle)
    jaw_at=(anchor[0]+hinge[0]*math.cos(a)-hinge[1]*math.sin(a),
            anchor[1]+hinge[0]*math.sin(a)+hinge[1]*math.cos(a))
    stage.put("face",("jaw",flatten),lambda c:_paint_jaw(c,flatten),jaw_at,pose.angle+27*pose.mouth_open,"jaw")
    stage.put("face",("head",flatten),lambda c:_paint_head(c,flatten),anchor,pose.angle,"head")
    looks=(_q(pose.eye_open,.1),_q(pose.pupil_shift,.25))
    stage.put("details",("eyes",flatten)+looks,lambda c:_paint_eyes(c,looks[0],looks[1],flatten),anchor,pose.angle,"face_details")


def _stage_motion_front(stage: _Stage, pose: Pose, animation: str) -> None:
    if animation != "slash" or pose.impact <= 0.05:
        return
    impact = _q(pose.impact, 0.02)
    head = _local_to_world((43.0 + pose.head_reach * 0.45, -1.0), pose)

    def lines(c) -> None:
        hx, hy = HOME
        for i, offset in enumerate((-8.0, 0.0, 8.0)):
            start = (hx + 4.0, hy + offset * 0.45)
            end = (hx + 8.0 + impact * 3.0, hy + offset)
            _draw_line(c, [start, end], _rgba(MOTION, int(110 + 90 * impact - i * 12)), 1.4 + 0.45 * impact)

    stage.put("motion_front", ("slash_lines", impact), lines, head, 0.0, "slash_lines")


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    pose = _pose_for(animation, frame_idx, nframes)
    stage = _Stage()
    _stage_motion_back(stage, pose, animation)
    _stage_tail_and_ears(stage, pose)
    _stage_lobes(stage, pose)
    _stage_body(stage, pose)
    _stage_dorsal(stage, pose)
    _stage_face(stage, pose)
    _stage_motion_front(stage, pose, animation)
    return stage.compose()


def render_canonical(out_dir: str | Path, **opts) -> Path:
    del opts
    return write_canonical(
        TARGET_NAME,
        ROWS,
        render_frame,
        Path(out_dir),
        frame_size=FRAME_SIZE,
        crop_margin=4,
    )


TRACK_PARENTS = {
    "head": "body", "jaw": "head", "face_details": "head",
    "tail": "body", "far_ear": "head", "near_ear": "head",
    **{f"frill_{i}": "body" for i in range(3)},
    **{f"{side}_lobe_{i}": "body" for side in ("far", "near") for i in range(2)},
}
TWEEN_ROWS = ["idle", "walk", "wall_walk", "ceiling_walk"]


def render(out_dir: str | Path, **opts) -> list[Path]:
    del opts
    frame_transform: dict = {}
    outputs = build_sheet(parts=True, track_parents=TRACK_PARENTS, tween_rows=TWEEN_ROWS, 
        frame_transform_out=frame_transform,
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=render_frame,
        out_dir=Path(out_dir),
        frame_size=FRAME_SIZE,
        label_width=142,
        auto_crop=True,
        crop_margin=4,
        actor_metadata=ACTOR_METADATA,
        animation_key_map={
            "idle": "rest",
            "walk": "walk",
            "slash": "side_sweep",
            "hurt": "hit",
            "death": "death",
        },
        attack_hitboxes={
            "side_sweep": {
                "bbox": {"x": 73, "y": 44, "w": 47, "h": 39},
                "source": "puppy_slug_velvet.bite",
            }
        },
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, frame_transform, Path(out_dir),
                                 tween_rows=TWEEN_ROWS, track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")
            if outputs.get(k) is not None] + list(parts.values())


__all__ = [
    "ACTOR_METADATA",
    "CHARACTER_LINEAGE",
    "FRAME_SIZE",
    "LAYER_ORDER",
    "ROWS",
    "SHEET_FILES",
    "TARGET_NAME",
    "render",
    "render_canonical",
    "render_frame",
]
