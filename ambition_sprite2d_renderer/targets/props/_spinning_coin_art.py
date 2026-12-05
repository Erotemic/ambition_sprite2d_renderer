"""Orthographic rotation of the shared struck pickup coin.

The front and rear faces have the same mint design. The sidewall is an
extruded elliptical disk, not a separate sprite or an ellipse that collapses
into a line at 90 degrees. Reeds are sampled in angular surface coordinates,
so their pitch is foreshortened naturally near the ends of the visible rim.
"""
from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image

from ._town_kit import Canvas
from .item_pickups import paint_minted_coin_face


@lru_cache(maxsize=1)
def _minted_face() -> Image.Image:
    canvas = Canvas("minted_coin_face", 32, 32, ppu=8)
    paint_minted_coin_face(canvas, high_contrast=True)
    return canvas.image()


def render_spinning_coin(
    frame_size: tuple[int, int],
    *, center: tuple[float, float],
    radii: tuple[float, float],
    thickness: float,
    yaw: float,
) -> Image.Image:
    """Render a two-sided coin at one angle, in final-frame pixel units."""
    # A half-turn is one complete cycle because the two faces are identical.
    yaw %= math.pi
    face = abs(math.cos(yaw))
    depth = math.sin(yaw)
    cx, cy = center
    rx, ry = radii
    half_depth = thickness * depth / 2
    rx_projected = rx * face
    facing_right = yaw > math.pi / 2
    front = cx + (half_depth if facing_right else -half_depth)
    back = 2 * cx - front

    # Supersample the complete solid and projected face together. A box
    # filter yields coverage without faint ringing outside the silhouette.
    ss = 4
    w, h = frame_size
    ys, xs = np.mgrid[:h * ss, :w * ss]
    x = (xs + .5) / ss
    y = (ys + .5) / ss
    v = (y - cy) / ry
    span = rx_projected * np.sqrt(np.maximum(0., 1 - v*v))
    left = min(front, back) - span
    right = max(front, back) + span
    solid = (np.abs(v) < 1) & (x >= left) & (x < right)

    # The visible cylindrical wall is lit in its angular coordinates. At
    # edge-on the same equations shade the whole thickness, with no special
    # placeholder shape or disappearing outline.
    theta = np.arcsin(np.clip(v, -1., 1.))
    # An even series of actual axial grooves, not a screen-space dot pattern.
    reed = .5 + .5 * np.cos(30 * theta + .25)
    light = .44 + .43 * np.exp(-((theta + .40) / .60)**2) + .11 * np.cos(theta)
    light -= .36 * reed**7
    light += .14 * np.maximum(0., np.cos(30 * theta - 1.10))**12
    light = np.clip(light, 0., 1.)
    side_dark = np.array([105., 57., 21.])
    side_light = np.array([255., 213., 113.])
    rgb = side_dark + (side_light - side_dark) * light[..., None]
    # Dark outside contour, with a bright, smooth lip framing the grooves.
    distance = np.minimum(x - left, right - x)
    distance = np.minimum(distance, ry - np.abs(y - cy))
    lip = np.clip(1. - np.abs(distance - .80) / .50, 0., 1.)
    rgb = rgb * (1 - .34 * lip[..., None]) + np.array([255., 226., 148.]) * (.34 * lip[..., None])
    rgb = np.where((distance < .38)[..., None], [91., 52., 23.], rgb)
    side = Image.fromarray(np.dstack((np.rint(np.clip(rgb, 0, 255)).astype(np.uint8),
                                     solid.astype(np.uint8) * 255)), "RGBA")

    if rx_projected > 1e-6:
        # Map final-frame pixels back to the original minted-face coordinates.
        # The face always reads upright; on the reverse half of the turn we
        # see the other minted face, rather than a mirrored numeral.
        src = _minted_face()
        sx = (11.1 * 8) / (rx_projected * ss)
        sy = (13.0 * 8) / (ry * ss)
        projected = src.transform(side.size, Image.Transform.AFFINE,
                                  (sx, 0, 15.0 * 8 - sx * front * ss,
                                   0, sy, 16.0 * 8 - sy * cy * ss),
                                  resample=Image.Resampling.BICUBIC)
        side.alpha_composite(projected)
        # Keep the solid's analytical contour: the resampled face may have
        # subpixel coverage just outside it, but cannot extend the silhouette.
        side.putalpha(Image.fromarray(solid.astype(np.uint8) * 255, "L"))
    return side.resize(frame_size, Image.Resampling.BOX)
