"""Mary-O's cel-painted, two-sided arcade coin.

Keep the existing orthographic disk and spin contract, but give this demo its
own cartoon material instead of sampling Ambition's realistic minted face.
Both faces carry an upright denomination; the edge remains a solid sidewall
through the half-turn. Every frame is a projection of the same geometry.
"""
from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw

from ..super_mary_o_common import OUTLINE, COIN_GOLD_LIGHT

# An intentionally small, saturated cel palette. Dark warm engraving, yellow
# field, orange shadow, and a cream highlight read without tiny mint details.
INK = OUTLINE[:3]
EDGE_DARK = (185, 91, 15)
EDGE = (233, 145, 18)
EDGE_LIGHT = (255, 207, 52)
RIM = (255, 231, 88)
RIM_SHADE = (241, 159, 22)
FIELD = (255, 211, 44)
FIELD_SHADE = (250, 169, 20)
FIELD_BEVEL = (200, 111, 14)
STAMP = (139, 65, 12)
STAMP_BEVEL = (255, 237, 135)
GLINT = (255, 249, 191)

# The face texture is sampled in local disk coordinates, not drawn separately
# for each angle. Supersampling the projection gives smooth subpixel coverage.
FACE_SIZE = 256


@lru_cache(maxsize=1)
def _cartoon_face() -> np.ndarray:
    """A bold stamped 1, a broad rolled rim, and two-tone cel shading."""
    yy, xx = np.mgrid[:FACE_SIZE, :FACE_SIZE]
    u = 2 * (xx + .5) / FACE_SIZE - 1
    v = 2 * (yy + .5) / FACE_SIZE - 1
    r = np.hypot(u, v)
    rgb = np.empty((FACE_SIZE, FACE_SIZE, 3), dtype=np.uint8)
    rgb[:] = EDGE_DARK
    rgb[r < .965] = RIM_SHADE
    # One broad lit bevel, with a clean terminator rather than metallic noise.
    rgb[(r < .965) & (u + .83 * v < .40)] = RIM
    rgb[(r > .83) & (r < .935) & (u + .83*v < -.62)] = COIN_GOLD_LIGHT[:3]
    # Recessed field, upper lip shadow, and a warm crescent on the lower right.
    rgb[r < .77] = FIELD_BEVEL
    rgb[np.hypot(u + .015, v - .025) < .708] = FIELD_SHADE
    rgb[(r < .704) & (np.hypot(u + .15, v + .19) < .78)] = FIELD
    # A single broad specular stroke on the rim, not a photoreal reflection.
    theta = np.arctan2(v, u)
    rgb[(r > .865) & (r < .94) & (theta > -2.50) & (theta < -1.36)] = GLINT

    # A large, rounded-corner-style block numeral is custom geometry rather
    # than a font. Its shallow inset catches light at the lower/right edge.
    digit = [(-.36, -.27), (-.07, -.51), (.16, -.51), (.22, -.45),
             (.22, .34), (.39, .34), (.39, .48), (-.36, .48),
             (-.36, .34), (-.10, .34), (-.10, -.21), (-.30, -.09),
             (-.36, -.13)]
    def stamp_mask(dx: float, dy: float) -> np.ndarray:
        mask = Image.new("1", (FACE_SIZE, FACE_SIZE))
        points = [((x + dx + 1) * FACE_SIZE / 2,
                   (y + dy + 1) * FACE_SIZE / 2) for x, y in digit]
        ImageDraw.Draw(mask).polygon(points, fill=1)
        return np.asarray(mask)

    rgb[stamp_mask(.040, .047)] = STAMP_BEVEL
    rgb[stamp_mask(0, 0)] = STAMP
    return rgb


def render_spinning_coin(
    frame_size: tuple[int, int],
    *, center: tuple[float, float],
    radii: tuple[float, float],
    thickness: float,
    yaw: float,
) -> Image.Image:
    """Render the cartoon coin at one angle, in final-frame pixel units."""
    # A half-turn is a complete cycle because the two faces are identical.
    yaw %= math.pi
    cx, cy = center
    rx, ry = radii
    rx_projected = rx * abs(math.cos(yaw))
    half_depth = thickness * math.sin(yaw) / 2
    front = cx + (half_depth if yaw > math.pi / 2 else -half_depth)
    back = 2 * cx - front

    ss = 4
    w, h = frame_size
    ys, xs = np.mgrid[:h * ss, :w * ss]
    x, y = (xs + .5) / ss, (ys + .5) / ss
    v = (y - cy) / ry
    span = rx_projected * np.sqrt(np.maximum(0., 1 - v*v))
    left, right = min(front, back) - span, max(front, back) + span
    solid = (np.abs(v) < 1) & (x >= left) & (x < right)

    # Cel-shaded sidewall, with just a handful of wide, angularly spaced
    # grooves. No finely reeded metal, gradients, or tiny denticles.
    rgb = np.empty((*solid.shape, 3), dtype=np.uint8)
    rgb[:] = EDGE
    rgb[v < -.36] = EDGE_LIGHT
    rgb[v > .48] = EDGE_DARK
    theta = np.arcsin(np.clip(v, -1., 1.))
    groove = np.cos(12 * theta) > .94
    rgb[groove] = EDGE_DARK
    # A pale bevel along each edge frames the colored sidewall. At the
    # edge-on pose this still shows the actual thickness, not a line sprite.
    wall_dist = np.minimum(x - left, right - x)
    rgb[(wall_dist < 1.65) & (v < .60)] = EDGE_LIGHT

    if rx_projected > 1e-6:
        u = (x - front) / rx_projected
        face = (u*u + v*v < 1) & solid
        # Sample only the face's own surface coordinates, never the wall.
        sx = np.clip(((u[face] + 1) * .5 * FACE_SIZE).astype(int), 0, FACE_SIZE - 1)
        sy = np.clip(((v[face] + 1) * .5 * FACE_SIZE).astype(int), 0, FACE_SIZE - 1)
        rgb[face] = _cartoon_face()[sy, sx]

    # Screen-space silhouette ink survives foreshortening. This is drawn
    # after the face and wall, so the rotating numeral cannot escape the coin.
    stroke = min(1.35, rx*.10, ry*.10, thickness*.25)
    inner_v = (y - cy) / (ry - stroke)
    inner_span = rx_projected * np.sqrt(np.maximum(0., 1 - inner_v*inner_v))
    interior = ((np.abs(inner_v) < 1) &
                (x >= min(front, back) - inner_span + stroke) &
                (x < max(front, back) + inner_span - stroke))
    rgb[solid & ~interior] = INK
    image = Image.fromarray(np.dstack((rgb, solid.astype(np.uint8) * 255)), "RGBA")
    return image.resize(frame_size, Image.Resampling.BOX)
