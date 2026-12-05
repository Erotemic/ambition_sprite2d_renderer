"""Paint a two-leaf stage hatch in the closed and open states.

The hinge pins stay on the floor. The leaves rotate about these pins, and
all hardware uses the same projection as its leaf. The rear assembly and
front edge are separate layers so a character can pass between them.
"""
from __future__ import annotations

import math

from PIL import Image

from ..core.draw import blending_draw, resize_transparent_sprite

INK = (37, 26, 25)
WOOD = (151, 96, 57)
HOLE = (14, 12, 20)
IRON = (67, 65, 68)
BRASS = (212, 166, 77)
DUST = (178, 151, 120)


def _shade(rgb, factor):
    return tuple(min(255, max(0, round(v * factor))) for v in rgb)


def layers(size, anchor, *, width=60.0, depth=8.0, lip=3.0,
           openness=0.0, dust_age=None, dust_strength=1.0,
           mouth_rgb=None, lip_rgb=None, dust_rgb=None, supersample=3, output_scale=1):
    """Return rear machinery and front edge at the given floor contact."""
    cx, cy = anchor
    half = width * 0.5
    d = depth * 0.70
    rail = width * 0.075
    inner = half - rail
    inner_d = d * 0.68
    wood = tuple(lip_rgb or WOOD)
    hole = tuple(mouth_rgb or HOLE)
    dust_rgb = tuple(dust_rgb or DUST)
    s = supersample
    # Paint only the local rectangle. The character canvas can be much larger.
    margin = 5 + width * 0.20
    x0 = math.floor(cx - half - margin)
    y0 = math.floor(cy - half - d - margin)
    x1 = math.ceil(cx + half + margin)
    y1 = math.ceil(cy + d + lip + margin)
    local_size = (x1 - x0, y1 - y0)
    raster_size = tuple(v * s for v in local_size)
    rear = Image.new('RGBA', raster_size)
    front = Image.new('RGBA', raster_size)
    dr, df = blending_draw(rear), blending_draw(front)

    def coords(points):
        return [((x - x0) * s, (y - y0) * s) for x, y in points]

    def poly(draw, points, color, edge=None, weight=0.7):
        pts = coords(points)
        draw.polygon(pts, fill=color)
        if edge:
            draw.line(pts + pts[:1], fill=edge, width=max(1, round(weight * s)), joint='curve')

    def line(draw, points, color, weight=0.6):
        draw.line(coords(points), fill=color, width=max(1, round(weight * s)), joint='curve')

    def dot(draw, x, y, r, color):
        draw.ellipse(coords([(x-r, y-r), (x+r, y+r)]), fill=color)

    def floor(u, v):
        return cx + u, cy + v

    # Dark recess and a timber frame with a visible thickness at the near edge.
    def rect(xa, ya, xb, yb):
        return [floor(xa, ya), floor(xb, ya), floor(xb, yb), floor(xa, yb)]

    chamfer = rail * 0.40
    outline = [floor(-half + chamfer, -d), floor(half - chamfer, -d),
               floor(half, -d + chamfer), floor(half, d - chamfer),
               floor(half - chamfer, d), floor(-half + chamfer, d),
               floor(-half, d - chamfer), floor(-half, -d + chamfer)]
    poly(dr, outline, _shade(wood, 0.72), INK, 1.0)
    poly(dr, rect(-inner, -inner_d, inner, inner_d), hole, INK)
    # The inside walls stop at the aperture, not outside the hatch.
    poly(dr, rect(-inner, -inner_d, inner, -inner_d + depth * 0.14), _shade(wood, 0.38))
    poly(dr, rect(-inner, -inner_d, -inner + rail * 0.35, inner_d), _shade(wood, 0.43))
    poly(dr, rect(inner - rail * 0.35, -inner_d, inner, inner_d), _shade(wood, 0.32))
    line(dr, [floor(-half + chamfer, -d + 0.7), floor(half - chamfer, -d + 0.7)], _shade(wood, 1.52), 0.8)
    for side in (-1, 1):
        # The pivot remains fixed even when the leaf is vertical.
        x = side * (inner + rail * 0.53)
        for v in (-d * 0.54, d * 0.54):
            dot(dr, cx + x, cy + v, max(0.55, rail * 0.16), IRON)
            dot(dr, cx + x - 0.18, cy + v - 0.18, max(0.20, rail * 0.055), (184, 177, 154))

    theta = math.radians(73.0) * min(1.0, max(0.0, openness))
    length = inner - 0.32
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    for side in (-1, 1):
        def leaf(u, v, thickness=0.0):
            return (cx + side * (inner - length * u * cos_t),
                    cy + inner_d * v - length * u * sin_t + thickness)

        def patch(ua, va, ub, vb):
            return [leaf(ua, va), leaf(ub, va), leaf(ub, vb), leaf(ua, vb)]

        thickness = lip * 0.48
        # The solid front edge and end grain are visible when the leaf lifts.
        face = [leaf(0, 1), leaf(1, 1), leaf(1, 1, thickness), leaf(0, 1, thickness)]
        poly(dr, face, _shade(wood, 0.57), INK, 0.65)
        poly(dr, [leaf(1, -1), leaf(1, 1), leaf(1, 1, thickness), leaf(1, -1, thickness)], _shade(wood, 0.61), INK, 0.55)
        # Three boards with longitudinal grain and an outline on the leaf.
        poly(dr, patch(0, -1, 1, 1), _shade(wood, 0.85), INK, 0.8)
        light = 0.94 + 0.12 * sin_t + (0.04 if side == -1 else -0.04)
        for k, (va, vb) in enumerate(zip((-0.98, -0.34, 0.34), (-0.38, 0.30, 0.98))):
            color = _shade(wood, light * (1.19, 1.03, 0.88)[k])
            poly(dr, patch(0.025, va, 0.98, vb), color)
            line(dr, [leaf(0.07, va + 0.07), leaf(0.94, va + 0.07)], _shade(color, 1.34), 0.48)
            for g in range(2):
                v = va + (vb - va) * (0.42 + 0.28 * g)
                u0 = 0.13 + 0.10 * ((k + g) % 3)
                pts = [leaf(u0 + t * (0.72 - u0), v + 0.07 * math.sin(8*t + k + g)) for t in (0, .25, .5, .75, 1)]
                line(dr, pts, _shade(color, 0.78), 0.35)
        # Two iron hinge straps and pins. The straps turn with the leaf.
        for v in (-0.66, 0.66):
            poly(dr, patch(0.005, v - .20, .28, v + .20), IRON, INK, 0.48)
            line(dr, [leaf(.03, v - .16), leaf(.24, v - .16)], (135, 131, 127), 0.44)
            for u in (.08, .21):
                x, y = leaf(u, v)
                dot(dr, x, y, max(.38, width * .009), (192, 175, 135))
        # The ring pull is a small brass loop in the leaf's plane.
        ring = [leaf(.76 + .108 * math.cos(a), .34 * math.sin(a)) for a in [math.tau * i / 20 for i in range(21)]]
        line(dr, ring, INK, 1.25)
        line(dr, ring, BRASS, .83)
        line(dr, ring[10:17], (255, 221, 142), .55)
        x, y = leaf(.76, -.34)
        dot(dr, x, y, .70, (114, 82, 40))

    # The lip is the front wall of the opening. It occludes the body below it.
    poly(df, [floor(-half, d - chamfer), floor(-half + chamfer, d),
              floor(half - chamfer, d), floor(half, d - chamfer),
              floor(half, d + lip - chamfer), floor(half - chamfer, d + lip),
              floor(-half + chamfer, d + lip), floor(-half, d + lip - chamfer)],
         _shade(wood, .66), INK, .9)
    poly(df, rect(-half + chamfer, inner_d, half - chamfer, d), _shade(wood, 1.30), INK, .58)
    line(df, [floor(-half + chamfer + .7, d), floor(half - chamfer - .7, d)], _shade(wood, 1.60), .65)
    line(df, [floor(-half + chamfer + 1, d + lip - .85), floor(half - chamfer - 1, d + lip - .85)], _shade(wood, .43), .55)
    for u in (-0.74, 0.74):
        dot(df, cx + half * u, cy + d + lip * .49, .68, INK)
        dot(df, cx + half * u - .10, cy + d + lip * .42, .42, BRASS)

    if dust_age is not None and 0 <= dust_age < 1 and dust_strength > 0:
        # Small puffs move away from the hinge and dissipate. No floor shadow.
        t = dust_age
        for side in (-1, 1):
            for k in range(4):
                x = cx + side * half * (.63 + .10*k + (.30 + .08*k)*t)
                y = cy - depth * (.12 + .16*k + (.54 + .10*k)*t)
                r = width * (.036 + .009*k) * (.55 + .65*t) * dust_strength
                a = round(115 * (1-t)**2 * min(1, dust_strength))
                if a > 0:
                    dot(dr, x, y, r, dust_rgb + (a,))
                    dot(dr, x - r*.23, y - r*.25, r*.51, _shade(dust_rgb, 1.25) + (round(a*.72),))

    def place(local):
        out = Image.new('RGBA', tuple(v * output_scale for v in size))
        out.alpha_composite(
            resize_transparent_sprite(local, tuple(v * output_scale for v in local_size)),
            (x0 * output_scale, y0 * output_scale),
        )
        return out

    return place(rear), place(front)


def render(size, anchor, **kwargs):
    rear, front = layers(size, anchor, **kwargs)
    rear.alpha_composite(front)
    return rear


CLOSED_FILE = 'trapdoor_closed.png'


def closed_texture():
    """The same closed leaves used for the persistent runtime marker."""
    # Two pixels per unit. Leave space for the near lip at the bottom.
    return render((64, 18), (32, 8), openness=0, supersample=4, output_scale=2)


def opening_cycle(p):
    """Open rapidly, hold the aperture, and close before the clear frame."""
    if p < .30:
        return 1 - (1 - p / .30)**2
    if p < .59:
        return 1.0
    t = min(1.0, (p - .59) / .25)
    return 1 - t*t
