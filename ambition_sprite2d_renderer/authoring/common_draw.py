from __future__ import annotations

from functools import partial
import math
from typing import Callable, Iterable, Literal, Sequence, Tuple

from PIL import Image, ImageColor, ImageDraw

from ..core.curves import bezier_path, catmull_rom_path
from ..core.draw import Box, blending_draw, blur_transparent_sprite, downsample, overlay_draw, poly_scaled, rgba
from .canvas_detail import canvas_detail, detailed_size
from .rig import add, clamp, ellipse_points, lerp, lerp_tuple, mul, norm, perp, rotate_point, sub, unit, vec

Point = Tuple[float, float]
Color = Tuple[int, int, int, int]

DEFAULT_VECTOR_INK = "#29303a"

#: The contour of the cartoon people, for art that has a thin brown one: the
#: colours that the art says (None is each dark one), the colour to draw, and
#: how much wider.
CARTOON = (None, "#2a1428", 1.4)


def cartoon(*inks):
    """The contour of the cartoon people in place of strokes of ``inks`` only.

    Name them when the art also has dark cloth, leaves or far limbs that are
    strokes: those are not a contour."""
    return (frozenset(inks), *CARTOON[1:])


def contour_stroke(contour, color, width):
    """The colour and the width of a stroke that can be the contour."""
    if contour is None or color is None:
        return color, width
    of, ink, wider = contour
    if of is None:
        value = ImageColor.getrgb(color) if isinstance(color, str) else color
        if sum(value[:3]) >= 240:
            return color, width
    elif color != of and not (isinstance(of, frozenset) and color in of):
        return color, width
    # A wide stroke has its colour over it: the line shows only at the sides.
    return ink, min(width * wider, width + 1.)


class Canvas:
    """Paint a local raster at a fixed supersample scale.

    Apply the optional transform to points before scaling. Stroke widths
    use the logical units of the canvas.
    """

    def __init__(self, size, super_scale=3, *, oval_samples=44, transform=None):
        self.size = size
        self.s = max(super_scale, canvas_detail.get())
        self.oval_samples = oval_samples
        self.transform = transform
        #: None, or a contour to draw in place of that of the art.
        self.contour = None
        self.image = Image.new("RGBA", tuple(v * self.s for v in size))
        self.d = ImageDraw.Draw(self.image)  # raw-draw-ok: paint the local source raster.

    def _pixels(self, points):
        if self.transform is not None:
            points = map(self.transform, points)
        return poly_scaled(points, self.s)

    def line(self, p, c=DEFAULT_VECTOR_INK, w=1.5, closed=False):
        if len(p) < 2:
            return
        c, w = contour_stroke(self.contour, c, w)
        points = self._pixels(p)
        if closed:
            points.append(points[0])
        self.d.line(points, fill=c, width=max(1, round(w * self.s)), joint="curve")
        if not closed:
            radius = w * self.s / 2
            for x, y in (points[0], points[-1]):
                self.d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=c)

    def poly(self, p, c, edge=DEFAULT_VECTOR_INK, w=1.8):
        self.d.polygon(self._pixels(p), fill=c)
        if edge:
            self.line(p, edge, w, True)

    def oval(self, c, rx, ry, fill, edge=DEFAULT_VECTOR_INK, w=1.5, angle=0):
        points = ellipse_points(c, (rx, ry), angle, samples=self.oval_samples)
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

    def finish(self, *, opacity=1.0):
        if opacity < 1.0:
            self.image.putalpha(self.image.getchannel("A").point(lambda alpha: round(alpha * opacity)))
        return downsample(self.image, detailed_size(self.image.size, tuple(self.size)))


def scale_alpha(color: Color, amount: float, *, rounding: Literal["nearest", "down"] = "nearest") -> Color:
    """Multiply the alpha by a fraction from zero to one."""
    opacity = color[3] * clamp(amount)
    return (*color[:3], int(opacity) if rounding == "down" else round(opacity))


scale_alpha_down = partial(scale_alpha, rounding="down")


def multiply_alpha(color: Color, factor: float) -> Color:
    """Multiply alpha, then round and clamp it to the byte range."""
    opacity = max(0, min(255, round(color[3] * factor)))
    return (*color[:3], opacity)


def shade_rgb(color: Color | str, factor: float) -> Color:
    """Scale each RGB channel and return opaque ink."""
    channels = rgba(color) if isinstance(color, str) else color
    return tuple(round(clamp(channel * factor, 0, 255)) for channel in channels[:3]) + (255,)


def lerp_color(a: Sequence[float], b: Sequence[float], t: float) -> tuple[int, ...]:
    """Interpolate and round each channel. Weights can extrapolate."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def lerp_color_clamped(a: Sequence[float], b: Sequence[float], t: float) -> tuple[int, ...]:
    """Keep the weight between zero and one before interpolation."""
    return lerp_color(a, b, clamp(t))


def mix_color(a: Sequence[float], b: Sequence[float], t: float) -> tuple[int, ...]:
    """Use the weighted sum of each channel. Round after the sum."""
    return tuple(round(x * (1.0 - t) + y * t) for x, y in zip(a, b))


def _rounded_scaled_points(points: Iterable[Point], scale: float) -> list[tuple[int, int]]:
    return [(round(x * scale), round(y * scale)) for x, y in points]


def draw_scaled_line(draw, points: Iterable[Point], fill, width: float = 1, *, scale: float = 1) -> None:
    """Paint an open path with curved joins and native Pillow endpoints."""
    pixels = _rounded_scaled_points(points, scale)
    draw.line(pixels, fill=fill, width=max(1, round(width * scale)), joint="curve")


def draw_scaled_polygon(
    draw, points: Iterable[Point], fill, outline=None, width: float = 1, *, scale: float = 1
) -> None:
    """Fill a polygon, then paint its optional outline as a closed stroke."""
    pixels = _rounded_scaled_points(points, scale)
    draw.polygon(pixels, fill=fill)
    if outline:
        draw.line(pixels + pixels[:1], fill=outline, width=max(1, round(width * scale)), joint="curve")


def draw_scaled_ellipse(
    draw, cx: float, cy: float, rx: float, ry: float, fill, outline=None, width: float = 1, *, scale: float
) -> None:
    """Paint a Pillow ellipse with rounded raster bounds and stroke width."""
    box = (cx - rx, cy - ry, cx + rx, cy + ry)
    draw_scaled_ellipse_box(draw, box, fill, outline, width, scale=scale)


def draw_scaled_ellipse_box(
    draw, box: Box, fill, outline=None, width: float = 1, *, scale: float = 1
) -> None:
    """Paint an ellipse from its bounds. Round each edge to a raster pixel."""
    pixels = tuple(round(value * scale) for value in box)
    draw.ellipse(pixels, fill=fill, outline=outline, width=max(1, round(width * scale)))


def draw_scaled_rounded_rectangle(
    draw, box: Box, fill, outline=None, width: float = 1, *, radius: float, scale: float = 1
) -> None:
    """Paint a rounded rectangle. Use at least one pixel for its corner radius."""
    pixels = tuple(round(value * scale) for value in box)
    draw.rounded_rectangle(
        pixels, radius=max(1, round(radius * scale)), fill=fill,
        outline=outline, width=max(1, round(width * scale)),
    )


def draw_scaled_circle(draw, center: Point, radius: float, fill, outline=None, width: float = 1, *, scale: float) -> None:
    """Paint a Pillow ellipse with the same radius on both axes."""
    x, y = center
    draw_scaled_ellipse(draw, x, y, radius, radius, fill, outline, width, scale=scale)


class ContourPen:
    """Paint transformed contours with integer sample positions.

    Lines use Pillow's curved joins and its native endpoints. Composite
    translucent strokes by default. Use ``replace_alpha`` for a source
    layer whose strokes set its alpha.
    """

    def __init__(self, image: Image.Image, scale: int, transform: Callable[[Point], Point] | None = None, *,
                 oval_samples: int = 48, replace_alpha: bool = False):
        self.image = image
        self.scale = scale
        self.transform = transform if transform is not None else lambda point: point
        self.oval_samples = oval_samples
        self.replace_alpha = replace_alpha
        if replace_alpha:
            self._draw = ImageDraw.Draw(image)  # raw-draw-ok: Source-layer strokes set alpha.
        else:
            self._draw = blending_draw(image)

    def poly(self, points: Iterable[Point], fill, outline=None, width: float = 1) -> None:
        draw_scaled_polygon(self._draw, map(self.transform, points), fill, outline, width, scale=self.scale)

    def shape(self, points: Sequence[Point], fill, outline=None, width: float = 1) -> None:
        path = catmull_rom_path(points, steps=9)
        self.poly(path + path[:1], fill, outline, width)

    def line(self, points: Iterable[Point], fill, width: float = 1) -> None:
        draw_scaled_line(self._draw, map(self.transform, points), fill, width, scale=self.scale)

    def curve(self, points: Sequence[Point], fill, width: float = 1) -> None:
        self.line(catmull_rom_path(points, closed=False, steps=9), fill, width)

    def ellipse(self, center: Point, radii: Point, fill, outline=None, width: float = 1) -> None:
        self.poly(ellipse_points(center, radii, samples=self.oval_samples), fill, outline, width)

    def disk(self, center: Point, radius: float, fill, outline=None, width: float = 1) -> None:
        self.ellipse(center, (radius, radius), fill, outline, width)

    def transformed(self, transform: Callable[[Point], Point]) -> ContourPen:
        """Apply a local transform before the current transform."""
        return ContourPen(self.image, self.scale, lambda point: self.transform(transform(point)),
                          oval_samples=self.oval_samples, replace_alpha=self.replace_alpha)

    def local(self, origin: Point, axis: Point = (1, 0)) -> ContourPen:
        normal = perp(axis)
        return self.transformed(lambda point: add(origin, add(mul(axis, point[0]), mul(normal, point[1]))))

    def tube(self, knots: Sequence[Point], radii: Sequence[float], fill, outline=None, width: float = 1.5,
             highlight=None) -> None:
        """Paint a curved tube with radii at equal intervals along the samples."""
        path = catmull_rom_path(knots, closed=False, steps=8)
        left, right = [], []
        for i, point in enumerate(path):
            t = i / max(1, len(path) - 1) * (len(radii) - 1)
            j = min(int(t), len(radii) - 2)
            radius = lerp(radii[j], radii[j + 1], t - j)
            tangent = sub(path[min(i + 1, len(path) - 1)], path[max(0, i - 1)])
            offset = mul(perp(unit(tangent, min_length=1e-4)), radius)
            left.append(add(point, offset))
            right.append(sub(point, offset))
        self.poly(left + right[::-1], fill, outline, width)
        if highlight:
            stripe = [lerp_tuple(point, edge, .57) for point, edge in zip(path, left)]
            self.curve(stripe[::4] + [path[-1]], highlight, max(.7, width * .8))


class OutlinedPen:
    """Paint outlined shapes in logical pixels on an existing RGBA image.

    Use integer stroke widths at the supplied scale. Composite a translucent
    shape with its outline as one layer. Set `replace_alpha` for artwork
    whose strokes replace the destination alpha.
    """

    def __init__(self, image: Image.Image, scale: int, outline: Color, *, replace_alpha: bool = False):
        self.image = image
        self.scale = scale
        self.outline = outline
        self.replace_alpha = replace_alpha
        self._draw = ImageDraw.Draw(image, "RGBA")  # raw-draw-ok: Paint opaque strokes or explicit alpha replacements.

    def _width(self, width: float) -> int:
        return max(1, int(width * self.scale))

    def _ellipse_box(self, center: Point, rx: float, ry: float) -> tuple[float, float, float, float]:
        x, y = center
        return ((x - rx) * self.scale, (y - ry) * self.scale,
                (x + rx) * self.scale, (y + ry) * self.scale)

    @staticmethod
    def _bounds(points: Sequence[Point], pad: float) -> tuple[float, float, float, float]:
        xs, ys = zip(*points)
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    def _over(self, box: Sequence[float], paint) -> None:
        x0, y0 = max(0, int(box[0]) - 4), max(0, int(box[1]) - 4)
        x1 = min(self.image.width, int(box[2]) + 5)
        y1 = min(self.image.height, int(box[3]) + 5)
        if x1 <= x0 or y1 <= y0:
            return
        layer, draw = overlay_draw(self.image, size=(x1 - x0, y1 - y0))
        paint(draw, -x0, -y0)
        self.image.alpha_composite(layer, (x0, y0))

    def _compose(self, *colors: Color | None) -> bool:
        return not self.replace_alpha and any(color is not None and color[3] < 255 for color in colors)

    def poly(self, pts: Sequence[Point], fill: Color, line: float = 1.4, outline: Color | None = None) -> None:
        if len(pts) < 3:
            return
        points = poly_scaled(pts, self.scale)
        width = self._width(line)
        outline = self.outline if outline is None else outline

        def paint(draw, dx, dy):
            shifted = [(x + dx, y + dy) for x, y in points]
            draw.polygon(shifted, fill=fill)
            if line > 0:
                draw.line(shifted + [shifted[0]], fill=outline, width=width, joint="curve")

        if self._compose(fill, outline if line > 0 else None):
            self._over(self._bounds(points, width), paint)
        else:
            paint(self._draw, 0, 0)

    def shape(self, pts: Sequence[Point], fill: Color, line: float = 1.4, outline: Color | None = None,
              steps: int = 8) -> None:
        self.poly(catmull_rom_path(pts, steps=steps), fill, line, outline)

    def ellipse(self, center: Point, rx: float, ry: float, fill: Color | None,
                line: float = 1.2, outline: Color | None = None) -> None:
        box = self._ellipse_box(center, rx, ry)
        width = self._width(line) if line > 0 else 0
        ink = (self.outline if outline is None else outline) if line > 0 else None

        def paint(draw, dx, dy):
            draw.ellipse((box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy),
                         fill=fill, outline=ink, width=width)

        if self._compose(fill, ink):
            self._over(box, paint)
        else:
            paint(self._draw, 0, 0)

    def circle(self, center: Point, radius: float, fill: Color, line: float = 1.2, outline: Color | None = None):
        self.ellipse(center, radius, radius, fill, line, outline)

    def line(self, pts: Sequence[Point], fill: Color, width: float) -> None:
        points = poly_scaled(pts, self.scale)
        pixels = self._width(width)

        def paint(draw, dx, dy):
            draw.line([(x + dx, y + dy) for x, y in points], fill=fill, width=pixels, joint="curve")

        if self._compose(fill):
            self._over(self._bounds(points, pixels), paint)
        else:
            paint(self._draw, 0, 0)

    def arc(self, center: Point, rx: float, ry: float, start: float, end: float, fill: Color, width: float) -> None:
        box = self._ellipse_box(center, rx, ry)
        pixels = self._width(width)
        self._over(box, lambda draw, dx, dy: draw.arc(
            (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy), start, end, fill=fill, width=pixels))

    def ring(self, center: Point, rx: float, ry: float, fill: Color, width: float) -> None:
        box = self._ellipse_box(center, rx, ry)
        pixels = self._width(width)
        self._over(box, lambda draw, dx, dy: draw.ellipse(
            (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy), outline=fill, width=pixels))

    def stroke(self, pts: Sequence[Point], fill: Color, width: float, line: float = 1.2, outline: Color | None = None):
        """Paint a stroke with round caps and an optional outline."""
        if line > 0:
            ink = self.outline if outline is None else outline
            self.line(pts, ink, width + 2 * line)
            for point in (pts[0], pts[-1]):
                self.circle(point, width / 2 + line, ink, 0)
        self.line(pts, fill, width)
        for point in (pts[0], pts[-1]):
            self.circle(point, width / 2, fill, 0)

    def tube(self, a: Point, b: Point, w0: float, w1: float, fill: Color, line: float = 1.3) -> None:
        """Paint a limb with a width at each end and round joint caps."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length, dx / length
        points = [(a[0] + nx * w0 / 2, a[1] + ny * w0 / 2),
                  (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2),
                  (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2),
                  (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2)]
        self.circle(a, w0 / 2, fill, line)
        self.circle(b, w1 / 2, fill, line)
        self.poly(points, fill, line)
        self.circle(a, max(0.0, w0 / 2 - line * 0.6), fill, 0)
        self.circle(b, max(0.0, w1 / 2 - line * 0.6), fill, 0)

    def glow_ellipse(self, center: Point, rx: float, ry: float, color: Color,
                     blur: float, *, line: float = 0.0) -> None:
        """Blur a filled ellipse or outline on a transparent layer."""
        layer, draw = overlay_draw(self.image)
        box = self._ellipse_box(center, rx, ry)
        if line > 0:
            draw.ellipse(box, outline=color, width=self._width(line))
        else:
            draw.ellipse(box, fill=color)
        self.image.alpha_composite(blur_transparent_sprite(layer, blur * self.scale, premultiplied=False))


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

