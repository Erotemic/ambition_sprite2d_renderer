"""Coconut: a thing to pick up and throw.

A brown husked coconut with its three eyes at one end. It is a held item and
a thrown one: the game pins it at the ``grip`` (its middle) when a body
carries it and turns it as it flies. A bird can carry one too (the African
swallow grips it by the husk). See ``_held_prop_common`` for the shared
authoring contract; the nut is drawn with its eyes to the RIGHT (+X).

Animations:

- ``idle``: one frame. A coconut does not move by itself.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageDraw

from ...authoring.sheet_build import build_sheet
from . import _held_prop_common as hp

TARGET_NAME = "coconut"
SHEET_FILES = (
    f"{TARGET_NAME}_spritesheet.png",
    f"{TARGET_NAME}_spritesheet.yaml",
    f"{TARGET_NAME}_spritesheet.ron",
    f"{TARGET_NAME}_actor.ron",
)

FRAME_SIZE = (56, 48)
ROWS: List[Tuple[str, int, int]] = [("idle", 1, 200)]

CX, CY = 28.0, 24.0
RX, RY = 21.0, 18.0

# The shell axis points right and toward the viewer. The eyes and the
# longitudinal fibres use the same surface coordinates.
AXIS = np.array((0.64, -0.04, math.sqrt(1.0 - 0.64**2 - 0.04**2)))
ACROSS = np.array((-AXIS[2], 0.0, AXIS[0]))
ACROSS /= np.linalg.norm(ACROSS)
DOWN = np.cross(ACROSS, AXIS)


def _radius(angle):
    """Give the shell a rounded, slightly asymmetric outline."""
    return 0.967 * (0.985 + 0.035 * np.cos(3 * angle + 0.7)
                    + 0.018 * np.cos(5 * angle - 0.4)
                    - 0.025 * np.cos(angle))


def _project(point):
    x, y, _ = point
    r = _radius(math.atan2(y, x))
    return hp.px(CX + RX * r * x), hp.px(CY + RY * r * y)


def _surface(latitude, longitude):
    return (math.cos(latitude) * AXIS + math.sin(latitude) * (
        math.cos(longitude) * ACROSS + math.sin(longitude) * DOWN))


def _shell():
    """Paint the shell with a broad light and irregular longitudinal ridges."""
    w, h = (n * hp.SUPER for n in FRAME_SIZE)
    yy, xx = np.mgrid[:h, :w].astype(float)
    x = (xx / hp.SUPER - CX) / RX
    y = (yy / hp.SUPER - CY) / RY
    radius = _radius(np.arctan2(y, x))
    x, y = x / radius, y / radius
    r = np.hypot(x, y)
    z = np.sqrt(np.maximum(0.0, 1.0 - r * r))
    surface = np.stack((x, y, z), axis=-1)
    along = np.clip(surface @ AXIS, -1.0, 1.0)
    theta = np.arctan2(surface @ DOWN, surface @ ACROSS)
    taper = np.sqrt(np.maximum(0.0, 1.0 - along * along))

    # The ridges become shallow near the two ends of the shell.
    phase = theta + 0.10 * np.sin(6 * along + theta) + 0.06 * np.sin(13 * along)
    ridges = (0.087 * np.cos(3 * phase + 0.4)
              + 0.040 * np.cos(8 * phase - 0.8)) * taper
    fine = (0.021 * np.sin(35 * phase + 1.6 * np.sin(14 * along))
            + 0.014 * np.cos(51 * phase + 5 * along)) * taper
    light = np.clip(-0.38 * x - 0.64 * y + 0.68 * z, 0.0, 1.0)
    value = np.clip(0.19 + 0.77 * light + ridges + fine, 0.0, 1.0)
    dark = np.array((62, 36, 23))
    warm = np.array((190, 133, 76))
    rgb = dark + value[..., None] * (warm - dark)
    # Use a narrow dark rim instead of a heavy black ellipse.
    rim = np.clip((r - 0.925) / 0.058, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - rim) + np.array(hp.OUTLINE[:3]) * rim
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(r <= 1.0, 255, 0)
    return Image.fromarray(rgba)


def _fibres(canvas):
    """Draw short fibres along the curved surface of the shell."""
    rng = random.Random(235)
    layer = Image.new("RGBA", canvas.size)
    d = ImageDraw.Draw(layer)
    for _ in range(150):
        latitude = rng.uniform(0.25, 2.93)
        longitude = rng.uniform(-math.pi, math.pi)
        length = rng.uniform(0.25, 0.82)
        bend = rng.uniform(-0.16, 0.16)
        samples = []
        for i in range(11):
            t = i / 10
            point = _surface(latitude + length * (t - 0.5),
                             longitude + bend * t * t)
            if point[2] > 0.18:
                samples.append(_project(point))
            elif samples:
                break
        if len(samples) < 3:
            continue
        # A dark fibre or a short, pale strand, not a continuous stripe.
        if rng.random() < 0.46:
            color = (57, 30, 16, rng.randint(115, 205))
        else:
            color = (232, 174, 105, rng.randint(115, 205))
        d.line(samples, fill=color, width=rng.choice((2, 2, 3, 4)))
    canvas.alpha_composite(layer)


def _frayed_edge(canvas):
    """Add short loose fibres at the silhouette."""
    rng = random.Random(94)
    layer = Image.new("RGBA", canvas.size)
    d = ImageDraw.Draw(layer)
    for i in range(45):
        a = math.tau * (i + rng.uniform(-0.4, 0.4)) / 45
        x, y = math.cos(a), math.sin(a)
        r = _radius(a)
        base_x, base_y = CX + RX * r * x, CY + RY * r * y
        length = rng.uniform(0.55, 1.65)
        # The ends of the fibres curl back along the shell.
        curl = rng.uniform(-1.2, 1.2)
        points = [(hp.px(base_x - 0.65 * x), hp.px(base_y - 0.65 * y)),
                  (hp.px(base_x + length * 0.65 * x - curl * y),
                   hp.px(base_y + length * 0.65 * y + curl * x)),
                  (hp.px(base_x + length * x - 1.6 * curl * y),
                   hp.px(base_y + length * y + 1.6 * curl * x))]
        color = (139, 87, 46, 235) if y < 0 else (69, 40, 23, 225)
        d.line(points, fill=color, width=rng.choice((1, 2, 2)))
    canvas.alpha_composite(layer)


def _eye(canvas, across, down, size):
    """Paint one recessed pore on the rounded end of the shell."""
    center = AXIS + across * ACROSS + down * DOWN
    center /= np.linalg.norm(center)
    u = ACROSS - np.dot(ACROSS, center) * center
    u /= np.linalg.norm(u)
    v = np.cross(u, center)
    d = ImageDraw.Draw(canvas)

    def ring(radius, offset=0.0):
        points = []
        for i in range(32):
            a = math.tau * i / 32
            point = center + radius * (math.cos(a) * u + math.sin(a) * v) + offset * v
            points.append(_project(point / np.linalg.norm(point)))
        return points

    # The lower lip catches light. The dark center stays large enough to
    # see when the sprite is small.
    d.polygon(ring(size * 1.27), fill=(121, 76, 42, 255))
    d.polygon(ring(size * 1.12, size * 0.08), fill=(166, 111, 61, 255))
    d.polygon(ring(size * 1.00, -size * 0.10), fill=(77, 43, 25, 255))
    d.polygon(ring(size * 0.87, -size * 0.09), fill=(33, 20, 15, 255))


def _draw_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
    del frame_idx, nframes
    if anim != "idle":
        raise ValueError(f"unknown animation: {anim}")
    canvas = _shell()
    _fibres(canvas)
    _frayed_edge(canvas)
    # The three pores form a triangle on the same end of the nut.
    for across, down, size in ((0.22, -0.25, 0.135), (-0.20, -0.03, 0.146),
                               (0.18, 0.26, 0.155)):
        _eye(canvas, across, down, size)
    return hp.finalize(canvas, FRAME_SIZE)


def _frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
    del anim, frame_idx, nframes
    return hp.anchor_meta({"grip": (CX, CY), "tip": (CX + RX, CY), "butt": (CX - RX, CY)})


ACTOR_METADATA = {
    "actor": {"character_id": "prop_coconut", "display_name": "Coconut"},
    "body": {
        "body_plan": "Prop",
        "body_kind": "Projectile",
        "mass_class": "Light",
        "locomotion_hint": "Thrown",
        "traits": ["prop", "coconut", "thrown", "projectile"],
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
    "sockets": {
        "grip": {"source": f"{TARGET_NAME}.geometry", "point": {"x": CX, "y": CY}},
        "tip": {"source": f"{TARGET_NAME}.geometry", "point": {"x": CX + RX, "y": CY}},
        "butt": {"source": f"{TARGET_NAME}.geometry", "point": {"x": CX - RX, "y": CY}},
    },
    "tags": ["prop", "coconut", "thrown"],
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_draw_frame,
        out_dir=out_dir,
        frame_size=opts.get("frame_size") or FRAME_SIZE,
        frame_meta_fn=_frame_meta,
        auto_crop=True,
        crop_margin=3,
        actor_metadata=ACTOR_METADATA,
    )
    return [
        outputs["canonical"],
        outputs["canonical_transparent"],
        outputs["spritesheet"],
        outputs["yaml"],
        outputs["ron"],
        outputs["actor"],
        outputs["preview"],
    ]


__all__ = ["ACTOR_METADATA", "FRAME_SIZE", "ROWS", "TARGET_NAME", "render"]
