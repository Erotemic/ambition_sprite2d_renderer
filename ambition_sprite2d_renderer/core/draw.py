"""Shared PIL drawing helpers — the one home for primitives that were
reimplemented ~21× across targets (``rgba`` alone had 13 copies, all
behaviourally identical).

Pillow + stdlib only (see :mod:`ambition_sprite2d_renderer.core`). Each helper
here is the canonical version of a primitive that already existed, byte-for-byte
identical to the majority implementation, so targets can adopt it with no pixel
change (verified by the parity harness as each file is migrated).

Coordinate/colour conventions match the existing drawers: colours are RGBA
4-tuples, ``bbox`` is centre-based, geometry is authored in logical pixels and
multiplied by the working scale ``s`` at paint time.
"""
from __future__ import annotations

from math import ceil
from typing import Callable, Iterable, List, Tuple

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

from ..profiling import profile

Color = Tuple[int, int, int, int]
Point = Tuple[float, float]
Box = Tuple[float, float, float, float]

try:  # Pillow ≥ 9.1
    RESAMPLING = Image.Resampling
except AttributeError:  # pragma: no cover
    RESAMPLING = Image


def rgba(hex_color: str, alpha: int = 255) -> Color:
    """``"#RRGGBB"`` (or any PIL colour string) → an RGBA 4-tuple."""
    r, g, b = ImageColor.getrgb(hex_color)
    return (r, g, b, alpha)


def hex_rgba(value: str, alpha: int = 255) -> Color:
    """Get an RGBA color from six hex digits with an optional hash."""
    return rgba("#" + value.lstrip("#"), alpha)


def with_alpha(color: Tuple[int, int, int] | Color, alpha: int = 255) -> Color:
    """Replace the alpha channel of an RGB/RGBA tuple."""
    return (color[0], color[1], color[2], alpha)


def bbox(cx: float, cy: float, w: float, h: float) -> Box:
    """Centre-based bounding box: ``(left, top, right, bottom)``."""
    return (cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0)


def bbox_from_center(center: Point, w: float, h: float) -> Box:
    """``bbox`` taking a ``(cx, cy)`` tuple (the ``_bbox(center, w, h)`` form)."""
    return bbox(center[0], center[1], w, h)


def poly_scaled(points: Iterable[Point], s: float) -> List[Point]:
    """Scale a list of logical points by the working scale ``s``."""
    return [(x * s, y * s) for x, y in points]


def downsample(img: Image.Image, size: Tuple[int, int]) -> Image.Image:
    """LANCZOS resize — the supersample → final-resolution step."""
    return img.resize(size, RESAMPLING.LANCZOS)


@profile
def resize_transparent_sprite(
    img: Image.Image,
    size: Tuple[int, int],
    *,
    resample=RESAMPLING.BICUBIC,
    reducing_gap=None,
) -> Image.Image:
    """Resize RGBA sprite art without a pale Lanczos fringe.

    Sprite silhouettes are high-contrast signals laid over transparency.  A
    Lanczos kernel has negative lobes, so supersample reduction can create
    faint non-zero-alpha pixels several texels outside a white silhouette.
    Those pixels become the familiar light, pixelated halo once the texture is
    enlarged or linearly filtered in game.

    Use a premultiplied-alpha working image so transparent RGB cannot leak into
    the edge, and default to bicubic filtering because it is smooth without
    Lanczos's out-of-support ringing.  Callers may select another non-ringing
    filter explicitly when a product requires it.
    """
    kwargs = {}
    if reducing_gap is not None:
        kwargs["reducing_gap"] = reducing_gap
    if img.mode == "RGBA":
        premultiplied = img.convert("RGBa")
        resized = premultiplied.resize(size, resample=resample, **kwargs)
        return resized.convert("RGBA")
    return img.resize(size, resample=resample, **kwargs)


@profile
def rotate_transparent_sprite(
    img: Image.Image,
    angle: float,
    *,
    resample=RESAMPLING.BICUBIC,
    center=None,
    expand: bool = False,
) -> Image.Image:
    """Rotate RGBA sprite art in premultiplied-alpha space.

    SVG rig parts are transformed independently before composition.  The
    premultiplied working mode makes that transform independent of arbitrary
    RGB values hidden beneath fully transparent source pixels.
    """
    kwargs = {"resample": resample, "expand": expand}
    if center is not None:
        kwargs["center"] = center
    if img.mode == "RGBA":
        premultiplied = img.convert("RGBa")
        rotated = premultiplied.rotate(angle, **kwargs)
        return rotated.convert("RGBA")
    return img.rotate(angle, **kwargs)


def settle_faint_colours(img: Image.Image, faint: int = 12, reach: int = 2) -> Image.Image:
    """`img` with a true colour in each pixel of alpha `faint` or less.

    Eight bits of premultiplied colour cannot hold the hue of a pixel that is
    nearly clear, so a resize leaves many of them white. The game blends a pixel
    with its neighbours before it uses the alpha, so a white one beside a dark
    outline shows as a light dot. A faint pixel takes the mean colour of the
    firm ones within `reach`; one with no firm pixel near keeps its colour."""
    import numpy as np

    alpha = img.getchannel("A")
    firm = alpha.point(lambda a: a if a > faint else 0)
    held = Image.new("RGB", img.size)
    held.paste(img.convert("RGB"), mask=firm)
    blur = ImageFilter.BoxBlur(reach)
    weight = np.asarray(firm.filter(blur), np.float32)
    colour = np.asarray(held.filter(blur), np.float32)
    out = np.array(img)
    taken = (out[..., 3] <= faint) & (weight >= 1)
    out[taken, :3] = np.clip(colour[taken] * 255 / weight[taken][:, None], 0, 255).round()
    return Image.fromarray(out, "RGBA")


def blur_transparent_sprite(img: Image.Image, radius: float, *, premultiplied: bool = True) -> Image.Image:
    """Blur an image with a radius in raster pixels.

    For RGBA, premultiply before the blur to keep transparent RGB from
    changing the edge color. Set `premultiplied=False` for artwork that
    applies the blur to each RGBA channel separately.
    """
    blur = ImageFilter.GaussianBlur(radius)
    if premultiplied and img.mode == "RGBA":
        return img.convert("RGBa").filter(blur).convert("RGBA")
    return img.filter(blur)


def font(size: int):
    """A bold DejaVu TrueType font at ``size`` px, falling back gracefully."""
    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size=max(8, int(size)))
        except OSError:
            pass
    return ImageFont.load_default()


def draw_outlined_text(
    draw, xy: tuple[int, int], text: str, *, font, fill: Color, outline: Color,
) -> None:
    """Paint text over a one-pixel outline in all eight directions."""
    x, y = xy
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx or dy:
                draw.text((x + dx, y + dy), text, font=font, fill=outline)
    draw.text(xy, text, font=font, fill=fill)


def overlay_draw(img: Image.Image, *, size: tuple[int, int] | None = None):
    """Return ``(scratch_layer, ImageDraw)`` for safe translucent compositing.

    THE alpha-clobber guard. Drawing a translucent fill straight onto an RGBA
    image with ``ImageDraw.Draw(img)`` *replaces* the destination pixel —
    including its alpha — instead of blending over it, so anything already drawn
    underneath is clobbered. The fix (the "gnu_ton rule") is to paint the
    translucent shapes onto a fresh transparent layer and then blend::

        layer, d = overlay_draw(img)
        d.polygon(pts, fill=(200, 40, 40, 90))   # translucent
        img.alpha_composite(layer)               # real blend, no clobber

    This is the one canonical home for the scratch-layer pattern that was
    re-implemented in ``skeleton.composite_polygon``,
    ``generic_explosions._composite_polygon``, and the rigdoc painter. Those
    have subtly different scratch modes (plain vs ``"RGBA"``), so unifying them
    onto this is a deliberate, parity-checked change — not a blind swap.

    Pass ``size`` for an overlay that covers only a region. Paint all
    strokes that belong to one shape on its overlay before compositing.
    """
    layer = Image.new("RGBA", img.size if size is None else size)
    return layer, ImageDraw.Draw(layer, "RGBA")  # raw-draw-ok: Paint the source layer for compositing.


def _ink_alpha(ink):
    """Alpha of a Pillow ink: None for absent, else 0..255."""
    if ink is None:
        return None
    if isinstance(ink, (tuple, list)) and len(ink) >= 4:
        return int(ink[3])
    return 255


#: Called after every ink op of a :func:`blending_draw` as
#: ``(image, op, args, kwargs, erases)`` while a part flipbook records a
#: procedural painter (``part_flipbook.recorded_paint``); ``None`` otherwise.
#: An op painted on its own layer first (:func:`composite_polygon`) passes
#: that layer as ``painted``.
SHAPE_RECORDER = None


class _BlendingDraw:
    """An ImageDraw twin that composites translucent inks instead of clobbering.

    The systemic fix for the alpha-clobber class (the "gnu_ton rule"): every
    ink-bearing op checks its fill/outline alphas —

    * all opaque (or absent) → drawn directly (byte-identical fast path);
    * any alpha == 0        → drawn directly (deliberate eraser semantics);
    * any 0 < alpha < 255   → drawn on a scratch layer and alpha_composited,
      so translucent shapes BLEND over existing content instead of replacing
      the destination pixels (including alpha) the way raw ImageDraw does.

    Blending onto a fully transparent ground equals clobbering it, so swapping
    ``ImageDraw.Draw(img)`` for :func:`blending_draw` changes output *only*
    where the clobber bug was actually corrupting pixels.

    Non-ink or unlisted methods (``text``, ``textbbox``, ...) pass through to
    the real draw unchanged.
    """

    _INK_OPS = {
        "polygon": ("fill", "outline"),
        "line": ("fill",),
        "ellipse": ("fill", "outline"),
        "rectangle": ("fill", "outline"),
        "rounded_rectangle": ("fill", "outline"),
        "arc": ("fill",),
        "chord": ("fill", "outline"),
        "pieslice": ("fill", "outline"),
        "point": ("fill",),
    }

    # Mode contract (three distinct behaviors, one helper):
    #   RGBA — Pillow's draw REPLACES pixels (incl. alpha); translucent inks
    #          route through a scratch layer + alpha_composite (real blend).
    #   RGB  — Pillow natively blends RGBA inks via Draw(img, "RGBA"); no
    #          scratch needed (there is no destination alpha to clobber).
    #   L/P/other — scalar/index inks only (their native contract); RGBA
    #          tuples raise, exactly as with a plain ImageDraw.
    def __init__(self, img: Image.Image) -> None:
        self._img = img
        self._scratch_blend = img.mode == "RGBA"
        if img.mode in ("RGBA", "RGB"):
            self._draw = ImageDraw.Draw(img, "RGBA")  # raw-draw-ok: The wrapper selects how to composite ink.
        else:
            self._draw = ImageDraw.Draw(img)  # raw-draw-ok: Use the native mode for scalar or index ink.

    # Ops whose SECOND positional argument is the fill ink.
    _POS_FILL = {"polygon", "line", "ellipse", "rectangle", "point"}

    def _op(self, name, args, kwargs):
        sig_inks = self._INK_OPS[name]
        alphas = []
        for key in sig_inks:
            a = _ink_alpha(kwargs.get(key))
            if a is not None:
                alphas.append(a)
        if len(args) > 1 and name in self._POS_FILL:
            a = _ink_alpha(args[1])
            if a is not None:
                alphas.append(a)
        translucent = self._scratch_blend and any(0 < a < 255 for a in alphas)
        if translucent:
            layer, d = overlay_draw(self._img)
            getattr(d, name)(*args, **kwargs)
            # A transparent source pixel leaves its destination as it is, so
            # only the shape's own bounds can change.
            bounds = layer.getbbox()
            if bounds is not None:
                self._img.alpha_composite(layer, bounds[:2], bounds)
        else:
            getattr(self._draw, name)(*args, **kwargs)
        if SHAPE_RECORDER is not None:
            # Drawn directly, an alpha-0 ink ERASES what is under it.
            SHAPE_RECORDER(self._img, name, args, kwargs, not translucent and any(a == 0 for a in alphas))

    def __getattr__(self, name):
        if name in self._INK_OPS:
            def call(*args, **kwargs):
                # Normalize positional inks into kwargs so alpha inspection
                # sees them (Pillow's ink params are all keyword-friendly).
                return self._op(name, args, kwargs)

            return call
        if SHAPE_RECORDER is not None and name in self._PASSED_INK_OPS:
            def painted(*args, **kwargs):
                before = self._img.copy()
                result = getattr(self._draw, name)(*args, **kwargs)
                SHAPE_RECORDER(self._img, name, args, kwargs, False, before=before)
                return result

            return painted
        return getattr(self._draw, name)

    # Ops that pass through unchanged but still paint: a recording sees them.
    _PASSED_INK_OPS = {"text", "multiline_text", "bitmap"}


def blending_draw(img: Image.Image) -> _BlendingDraw:
    """The canonical way to get a draw object for RGBA *content* images."""
    return _BlendingDraw(img)


def paint_blurred_overlay(
    img: Image.Image,
    paint: Callable[[_BlendingDraw], object],
    radius: float,
    *,
    scale: float = 1.0,
    premultiplied: bool = True,
) -> None:
    """Blend painted strokes on a new layer, then blur and composite it.

    Paint in raster coordinates. Multiply the logical blur radius by `scale`.
    """
    layer = Image.new("RGBA", img.size)
    paint(blending_draw(layer))
    radius *= scale
    width, height = layer.size
    region = (0, 0, width, height)
    if img.mode == "RGBA" and 0.0 <= radius < max(width, height):
        try:
            bounds = layer.getbbox() if premultiplied else layer.getbbox(alpha_only=False)
        except TypeError:
            # Older Pillow cannot include all RGBA channels in these bounds.
            bounds = region
        if bounds is None:
            return

        # Pillow's Gaussian blur uses three box passes. Keep the support
        # of all three passes and clip only at the original canvas edges.
        pad = 3 * (ceil(radius) + 1)
        left, top, right, bottom = bounds
        cropped = (max(0, left - pad), max(0, top - pad), min(width, right + pad), min(height, bottom + pad))
        if cropped != region:
            layer = layer.crop(cropped)
            region = cropped
    img.alpha_composite(blur_transparent_sprite(layer, radius, premultiplied=premultiplied), region[:2])


def composite_polygon(img, pts, fill, outline=None, width=0):
    """Translucent polygon via real alpha compositing (see :func:`overlay_draw`)."""
    layer, d = overlay_draw(img)
    d.polygon(list(pts), fill=fill, outline=outline)
    if outline is not None and width and len(pts) > 1:
        d.line(list(pts) + [pts[0]], fill=outline, width=int(width), joint="curve")
    img.alpha_composite(layer)
    if SHAPE_RECORDER is not None:
        SHAPE_RECORDER(img, "polygon", (), {}, False, painted=layer)
