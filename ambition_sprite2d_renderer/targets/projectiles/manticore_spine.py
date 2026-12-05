"""A tapered, three-dimensional manticore quill, rolling about its flight axis.

The travelling shot points along +X. Roll is around X (not end-over-end), so
velocity alignment in the engine remains correct. The authored surface has
backward-facing barbs in three staggered rows; a roll changes which barbs form
the silhouette. The surface and its pigmentation rotate together, while the
light stays fixed. A small whole-projectile flipbook is the runtime contract.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet

TARGET_NAME = 'manticore_spine'
FRAME_SIZE = (64, 24)
ROWS = [('travel', 12, 40)]
ACTOR_METADATA = {
    'actor': {'character_id': 'prop_manticore_spine', 'display_name': 'Manticore Spine'},
    'visual_description': {'intent': 'A tapered ivory quill with staggered backward barbs, rolling around its flight axis.'},
    'tags': ['projectile', 'fantasy', 'manticore'],
}

SS = 4
ROOT_X, TIP_X = 4.0, 60.0
CENTER_Y = 12.0
# Radius of the smooth keratin shaft (logical frame pixels). The root is
# broken off, rather than ending in a second spear point.
PROFILE_X = (4, 5.5, 9, 13, 20, 29, 38, 47, 54, 60)
PROFILE_R = (2.3, 3.5, 4.3, 4.6, 4.3, 3.5, 2.7, 1.8, 1.0, 0.0)
# (rear tip, rise, taper length, azimuth, height). Different rows have
# different positions, so this is a single 360-degree cycle, not a mirror.
BARBS = (
    (10.5, 1.5, 10.0, -0.90, 5.2),
    (24.0, 1.3, 8.0, -0.90, 3.8),
    (15.5, 1.2, 9.0, 1.25, 4.8),
    (31.0, 1.1, 7.4, 1.25, 3.1),
    (19.0, 1.4, 10.2, 3.55, 4.8),
    (35.0, 1.0, 7.0, 3.55, 2.7),
)


def radius(x, theta):
    """Radial loft with actual backward-swept, tapered barb surfaces."""
    r = np.broadcast_to(np.interp(x, PROFILE_X, PROFILE_R),
                        np.broadcast_shapes(x.shape, theta.shape)).copy()
    for root, rise, length, azimuth, height in BARBS:
        axial = np.interp(x, [root, root + rise, root + length], [0, 1, 0], left=0, right=0)
        flank = np.maximum(0, np.cos(theta - azimuth)) ** 10
        r += height * axial * flank
    return r


def _cross_sections(x, theta, roll):
    """Surface positions and outward normals in camera coordinates.

    A radial section is sampled at fixed object-space angles. Rotating it
    about X changes the projection and which surface is in front. Normals
    come from the two surface derivatives, not from screen-space stripes.
    """
    r = radius(x, theta)
    a = theta + roll
    y = r * np.sin(a)
    z = r * np.cos(a)
    dy_dx = np.gradient(y, 1 / SS, axis=0)
    dz_dx = np.gradient(z, 1 / SS, axis=0)
    da = math.tau / theta.shape[1]
    dy_da = (np.roll(y, -1, axis=1) - np.roll(y, 1, axis=1)) / (2 * da)
    dz_da = (np.roll(z, -1, axis=1) - np.roll(z, 1, axis=1)) / (2 * da)
    normal = np.stack((dy_dx * dz_da - dz_dx * dy_da, -dz_da, dy_da), axis=-1)
    normal /= np.maximum(1e-6, np.linalg.norm(normal, axis=-1, keepdims=True))
    return y, z, normal


def render_roll(roll: float) -> Image.Image:
    w, h = FRAME_SIZE
    x = ((np.arange(w * SS) + 0.5) / SS)[:, None]
    theta = (np.arange(96) * math.tau / 96)[None, :]
    ys = ((np.arange(h * SS) + 0.5) / SS - CENTER_Y)[:, None]
    y, z, normal = _cross_sections(x, theta, roll)
    # Fixed object-space longitudinal growth lines. Their projections move
    # around the shaft as it rolls, unlike a static screen-space highlight.
    grain = 0.035 * np.cos(13 * theta + 0.10 * x) + 0.021 * np.cos(29 * theta - 0.07 * x)
    # The freshly broken root and hardened tip are darker than the middle.
    pigment = np.interp(x[:, 0], [4, 6, 12, 43, 53, 60], [.48, .72, 1., 1., .74, .37])
    pixels = np.zeros((h * SS, w * SS, 4), dtype=np.uint8)
    light = np.array([-.35, -.63, .70]); light /= np.linalg.norm(light)
    ivory = np.array([251., 230., 179.])
    umber = np.array([92., 55., 37.])
    ink = np.array([53., 34., 29.])
    for col, xp in enumerate(x[:, 0]):
        if not ROOT_X <= xp < TIP_X:
            continue
        # Intersect every projected angular segment with each subpixel row.
        # The closest intersection wins, even when a barb occludes the shaft.
        y0, y1 = y[col], np.roll(y[col], -1)
        z0, z1 = z[col], np.roll(z[col], -1)
        dy = y1 - y0
        t = (ys - y0) / np.where(abs(dy) > 1e-8, dy, 1e-8)
        hit = (t >= 0) & (t <= 1) & (abs(dy) > 1e-8)
        depth = np.where(hit, z0 + t * (z1 - z0), -np.inf)
        which = np.argmax(depth, axis=1)
        row = np.arange(h * SS)
        visible = np.isfinite(depth[row, which])
        t = np.clip(t[row, which], 0, 1)
        next_ = (which + 1) % len(y0)
        n = normal[col, which] * (1 - t[:, None]) + normal[col, next_] * t[:, None]
        n /= np.maximum(1e-6, np.linalg.norm(n, axis=1, keepdims=True))
        lambert = np.maximum(0, n @ light)
        shade = np.clip(.26 + .73 * lambert + grain[col, which], 0, 1)
        color = umber + (ivory - umber) * (shade * pigment[col])[:, None]
        # A tight satin ridge on the keratin, not metallic specular bands.
        gloss = np.maximum(0, n @ np.array([-.12, -.31, .943])) ** 18
        color = color * (1 - .17 * gloss[:, None]) + np.array([255., 247., 216.]) * (.17 * gloss[:, None])
        # Dark silhouette rim; darker wherever the profile narrows to a tip.
        distance = np.minimum(ys[:, 0] - y0.min(), y0.max() - ys[:, 0])
        distance = np.minimum(distance, min(xp - ROOT_X, TIP_X - xp))
        rim = np.clip(distance / .58, 0, 1)
        color = ink * (1 - rim[:, None]) + color * rim[:, None]
        pixels[visible, col, :3] = np.clip(color[visible], 0, 255).astype(np.uint8)
        pixels[visible, col, 3] = 255
    return Image.fromarray(pixels, 'RGBA').resize(FRAME_SIZE, Image.Resampling.BOX)


def render_frame(anim, i, n):
    if anim != 'travel':
        raise ValueError(anim)
    return render_roll(math.tau * frame_phase(i, n, True))


def render(out_dir, **opts):
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame,
                          out_dir=out_dir, frame_size=FRAME_SIZE,
                          auto_crop=False, trim=False, actor_metadata=ACTOR_METADATA)
    return [Path(outputs[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent') if outputs.get(k)]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
