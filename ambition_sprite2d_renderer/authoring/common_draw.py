from __future__ import annotations

import math
from typing import Iterable, Tuple

from PIL import Image, ImageDraw

from ..core.curves import bezier_path
from ..core.draw import downsample, poly_scaled
from .rig import add, mul, norm, perp, rotate_point, sub, unit, vec

Point = Tuple[float, float]
Color = Tuple[int, int, int, int]

DEFAULT_VECTOR_INK = "#29303a"


class Canvas:
    """Paint a local raster in logical pixels at a fixed supersample scale."""

    def __init__(self, size, super_scale=3, *, oval_samples=44):
        self.size = size
        self.s = super_scale
        self.oval_samples = oval_samples
        self.image = Image.new("RGBA", tuple(v * self.s for v in size))
        self.d = ImageDraw.Draw(self.image)  # raw-draw-ok: paint the local source raster.

    def line(self, p, c=DEFAULT_VECTOR_INK, w=1.5, closed=False):
        if len(p) < 2:
            return
        points = poly_scaled(p, self.s)
        if closed:
            points.append(points[0])
        self.d.line(points, fill=c, width=max(1, round(w * self.s)), joint="curve")
        if not closed:
            radius = w * self.s / 2
            for x, y in (points[0], points[-1]):
                self.d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=c)

    def poly(self, p, c, edge=DEFAULT_VECTOR_INK, w=1.8):
        self.d.polygon(poly_scaled(p, self.s), fill=c)
        if edge:
            self.line(p, edge, w, True)

    def oval(self, c, rx, ry, fill, edge=DEFAULT_VECTOR_INK, w=1.5, angle=0):
        angles = (math.tau * i / self.oval_samples for i in range(self.oval_samples))
        points = [add(c, rotate_point((rx * math.cos(t), ry * math.sin(t)), angle)) for t in angles]
        self.poly(points, fill, edge, w)

    def disk(self, c, r, fill, edge=DEFAULT_VECTOR_INK, w=1.5):
        self.oval(c, r, r, fill, edge, w)

    def box(self, c, rx, ry, fill, edge=DEFAULT_VECTOR_INK, w=1.6, r=4, angle=0):
        points = []
        r = min(r, rx, ry)
        corners = [(rx - r, ry - r, 0), (-rx + r, ry - r, 90),
                   (-rx + r, -ry + r, 180), (rx - r, -ry + r, 270)]
        for x, y, offset in corners:
            for i in range(7):
                points.append(add(c, rotate_point(add((x, y), vec(r, offset + i * 15)), angle)))
        self.poly(points, fill, edge, w)

    def tube(self, a, b, r, c, light=None, dark=None, edge=DEFAULT_VECTOR_INK, *,
             light_stroke=None, dark_stroke=None):
        """Paint a tube with optional strokes along its sides.

        Each stroke override gives its signed offset as a fraction of the
        radius and its width in logical pixels. Positive offsets lie on
        the clockwise side of the line from a to b.
        """
        span = sub(b, a)
        if norm(span) < .001:
            return
        normal = perp(unit(span))
        self.poly([add(a, mul(normal, r)), add(b, mul(normal, r)),
                   add(b, mul(normal, -r)), add(a, mul(normal, -r))], c, edge, 1.5)
        if light:
            offset, width = light_stroke if light_stroke is not None else (-.58, max(.6, r * .34))
            shift = mul(normal, r * offset)
            self.line([add(a, shift), add(b, shift)], light, width)
        if dark:
            offset, width = dark_stroke if dark_stroke is not None else (.61, max(.7, r * .45))
            shift = mul(normal, r * offset)
            self.line([add(a, shift), add(b, shift)], dark, width)

    def bolt(self, c, r=3, fill="#b4b6ae"):
        self.disk(c, r, fill, DEFAULT_VECTOR_INK, .9)
        self.line([add(c, (-r * .50, r * .25)), add(c, (r * .50, -r * .25))], DEFAULT_VECTOR_INK, .8)

    def gear(self, c, r, teeth, ang, fill, light, hub):
        points = [add(c, vec(r * (1 if i % 4 in (1, 2) else .79), ang + 360 * i / (teeth * 4)))
                  for i in range(teeth * 4)]
        self.poly(points, fill, DEFAULT_VECTOR_INK, 1.4)
        self.disk(c, r * .61, light, DEFAULT_VECTOR_INK, 1.0)
        self.disk(c, r * .24, hub, DEFAULT_VECTOR_INK, 1.1)
        for k in range(3):
            self.disk(add(c, vec(r * .43, ang + 120 * k)), r * .11, hub, None)

    def finish(self):
        return downsample(self.image, self.size)


def align_opaque_bottom(image, ground):
    """Place the last row of solid pixels on the ground row."""
    bounds = image.getchannel("A").point(lambda alpha: 255 if alpha >= 32 else 0).getbbox()
    if bounds is None:
        return image
    result = Image.new("RGBA", image.size)
    result.paste(image, (0, round(ground + 1 - bounds[3])))
    return result


def draw_star(draw, center, r, color, edge=None, points=4, angle=-90):
    outline = [add(center, vec(r * (1 if i % 2 == 0 else .28), angle + i * 180 / points))
               for i in range(2 * points)]
    draw.poly(outline, color, edge, 1.1)


def draw_curve(draw, points, fill, edge=DEFAULT_VECTOR_INK, w=1.8, *, samples=14):
    """Paint a closed path from consecutive cubic Bezier segments."""
    draw.poly(bezier_path(points, samples), fill, edge, w)


def stroke_curve(draw, points, colour, width, *, samples=14):
    """Paint an open path from consecutive cubic Bezier segments."""
    draw.line(bezier_path(points, samples), colour, width)

try:
    RESAMPLING = Image.Resampling
except AttributeError:  # pragma: no cover
    RESAMPLING = Image


def draw_capsule(
    draw: ImageDraw.ImageDraw,
    a: Point,
    b: Point,
    radius: float,
    fill: Color,
    outline: Color,
    outline_w: float = 1.0,
) -> None:
    width_o = max(1, int(round(radius * 2.0 + outline_w * 2.0)))
    width_i = max(1, int(round(radius * 2.0)))
    draw.line([a, b], fill=outline, width=width_o)
    draw.line([a, b], fill=fill, width=width_i)
    for c in (a, b):
        x, y = c
        draw.ellipse(
            (
                x - radius - outline_w,
                y - radius - outline_w,
                x + radius + outline_w,
                y + radius + outline_w,
            ),
            fill=outline,
        )
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)


def draw_rotated_rounded_rect(
    base: Image.Image,
    center: Point,
    size: Point,
    angle: float,
    radius: float,
    fill: Color,
    outline: Color | None = None,
    outline_w: float = 0.0,
    *,
    name: str = "rotated_rect",
) -> None:
    """A rounded rectangle turned ``angle`` degrees (counter-clockwise, as
    ``Image.rotate``) about ``center``: painted once unturned (cached by what it
    looks like) and placed by ``rigdoc.blit_rotated``, so a part flipbook stores
    it once and turns it (``shape_rig``)."""
    from . import shape_rig

    w, h = (
        max(2, int(math.ceil(size[0] + outline_w * 4))),
        max(2, int(math.ceil(size[1] + outline_w * 4))),
    )
    pad = int(max(w, h) * 0.35 + abs(outline_w) + 4)
    box = (
        pad + outline_w,
        pad + outline_w,
        pad + outline_w + size[0],
        pad + outline_w + size[1],
    )

    def paint(d) -> None:
        if outline is not None and outline_w > 0:
            obox = (box[0] - outline_w, box[1] - outline_w, box[2] + outline_w, box[3] + outline_w)
            d.rounded_rectangle(obox, radius=radius + outline_w, fill=outline)
        d.rounded_rectangle(box, radius=radius, fill=fill)

    key = ("rounded_rect", round(size[0], 3), round(size[1], 3), round(radius, 3), fill, outline, round(outline_w, 3))
    size_px = (w + pad * 2, h + pad * 2)
    part = shape_rig.piece(key, size_px, (size_px[0] / 2, size_px[1] / 2), paint)
    shape_rig.place(base, part, center, -angle, name)


def draw_rotated_ellipse(
    base: Image.Image,
    center: Point,
    size: Point,
    angle: float,
    fill: Color,
    outline: Color | None = None,
    outline_w: float = 0.0,
    *,
    name: str = "rotated_ellipse",
) -> None:
    """A ellipse turned ``angle`` degrees (counter-clockwise, as
    ``Image.rotate``) about ``center``: painted once unturned (cached by what it
    looks like) and placed by ``rigdoc.blit_rotated``, so a part flipbook stores
    it once and turns it (``shape_rig``)."""
    from . import shape_rig

    w, h = (
        max(2, int(math.ceil(size[0] + outline_w * 4))),
        max(2, int(math.ceil(size[1] + outline_w * 4))),
    )
    pad = int(max(w, h) * 0.35 + abs(outline_w) + 4)
    box = (
        pad + outline_w,
        pad + outline_w,
        pad + outline_w + size[0],
        pad + outline_w + size[1],
    )

    def paint(d) -> None:
        if outline is not None and outline_w > 0:
            obox = (box[0] - outline_w, box[1] - outline_w, box[2] + outline_w, box[3] + outline_w)
            d.ellipse(obox, fill=outline)
        d.ellipse(box, fill=fill)

    key = ("ellipse", round(size[0], 3), round(size[1], 3), fill, outline, round(outline_w, 3))
    size_px = (w + pad * 2, h + pad * 2)
    part = shape_rig.piece(key, size_px, (size_px[0] / 2, size_px[1] / 2), paint)
    shape_rig.place(base, part, center, -angle, name)

