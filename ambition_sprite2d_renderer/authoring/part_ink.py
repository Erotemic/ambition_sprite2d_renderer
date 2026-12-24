"""Cel-shaded shapes for a part of a `PartScene`.

``shape`` fills an outline, keeps its marks (shade, light, folds) inside the
outline, and inks the edge last. Points are in the units of the art: ``unit`` is
the frame pixels of one unit.
"""
from __future__ import annotations

from PIL import ImageChops, ImageFilter

from ..core.curves import catmull_rom_path
from .common_draw import Canvas


def smooth(points, closed=True, steps=6):
    return catmull_rom_path(points, closed=closed, steps=steps)


def fill(points, color):
    """A smooth area of one colour."""
    return ('fill', smooth(points), color, 0)


def stroke(points, color, width):
    """A smooth line."""
    return ('line', smooth(points, closed=False), color, width)


def shape(c, outline, color, marks=(), edge='#120c1a', w=1.8, *, unit=1.):
    if c.cached:
        return
    def local(points):
        return [c._pt((x * unit, y * unit)) for x, y in points]
    layer = Canvas(c.local_size, c.s)
    layer.poly(local(outline), color, None)
    mask = layer.image.getchannel('A')
    for kind, points, ink, width in marks:
        if kind == 'fill':
            layer.poly(local(points), ink, None)
        else:
            layer.line(local(points), ink, width * unit)
    layer.image.putalpha(ImageChops.multiply(layer.image.getchannel('A'), mask))
    c.local.image.alpha_composite(layer.image)
    if edge:
        c.local.line(local(outline), edge, w * unit, True)


def soften(c, radius):
    """Blur what the part has painted so far: light, not a surface. ``radius``
    is in frame pixels. The canvas keeps its image, so the part can paint on."""
    if not c.cached:
        c.local.image.paste(c.local.image.filter(ImageFilter.GaussianBlur(radius * c.s)))


def faded(image, amount):
    """A copy of ``image`` with its alpha scaled."""
    out = image.copy()
    out.putalpha(out.getchannel('A').point(lambda v: int(v * amount)))
    return out
