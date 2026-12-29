"""The pen of the food and the tools: flat tones, and one bold line round each.

The people and the monsters have a dark contour and flat colour. What a person
can take, eat or fight has the same. The food keeps its shapes and its coloured
lines inside; this pen lays its colour flat and gives it the contour. Furniture
and scenery do not use it: their graded paint and thin line keep them behind.
"""
import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageOps

from ...authoring.common_draw import CARTOON
from ._scenery_surface_art import contour_mask, tint

#: The width of the line outside the food, in logical pixels.
LINE = 1.2
MARGIN = 3
#: The shade is the part of a shape that this fraction of its size, moved up
#: and to the left, does not cover.
SHADE = .15


def _tone(colors, t):
    """The colour at a fraction of a ramp that goes from shadow to light."""
    at = t * (len(colors) - 1)
    low = min(int(at), len(colors) - 2)
    return tint(colors[low], colors[low + 1], at - low)


def surface(c, points, colors, *, kind='shell', seed=0):
    """Paint a shape in a flat colour with a hard shade at the lower right.

    It takes what the graded ``surface`` takes: the kind and the seed of the
    grain have no use here. The returned mask clips later marks."""
    mask = contour_mask(c, points)
    xs, ys = [x for x, _ in points], [y for _, y in points]
    reach = max(1, round(SHADE * c.s * min(max(xs) - min(xs), max(ys) - min(ys))))
    lit = np.zeros((c.image.height, c.image.width), dtype=np.uint8)
    lit[:-reach, :-reach] = np.asarray(mask)[reach:, reach:]
    shaded = Image.new('RGBA', c.image.size, _tone(colors, .29))
    shaded.paste(_tone(colors, .63), mask=Image.fromarray(lit))
    shaded.putalpha(mask)
    c.image.alpha_composite(shaded)
    return mask


def inked(c):
    """The finished canvas, with the contour of the cast behind the food.

    The canvas gets a margin of ``MARGIN`` on each side, for the line."""
    box = c.image.getbbox()
    if box is None or box[0] == 0 or box[1] == 0 or box[2] == c.image.width or box[3] == c.image.height:
        raise ValueError(f'Empty or clipped food canvas: {box} in {c.image.size}')
    c.image = ImageOps.expand(c.image, MARGIN * c.s)
    c.size = tuple(v + 2 * MARGIN for v in c.size)
    solid = c.image.getchannel('A').point(lambda a: 255 if a > 110 else 0)
    reach = max(1, round(LINE * c.s))
    # Two small steps make a rounder corner than one large square.
    wide = solid
    for step in range(reach):
        wide = wide.filter(ImageFilter.MaxFilter(3)) if step % 3 else ImageChops.lighter(
            wide, ImageChops.lighter(ImageChops.lighter(ImageChops.offset(wide, 1, 0), ImageChops.offset(wide, -1, 0)),
                                     ImageChops.lighter(ImageChops.offset(wide, 0, 1), ImageChops.offset(wide, 0, -1))))
    # Only a ring: glass and steam let the room through, not the ink.
    under = Image.new('RGBA', c.image.size, CARTOON[1])
    under.putalpha(ImageChops.subtract(wide, solid.filter(ImageFilter.MinFilter(3))))
    under.alpha_composite(c.image)
    c.image = under
    return c.finish()


def fit_frame(im, size):
    """Put a drawing in its frame, its foot on the anchor of the static props."""
    im = im.crop(im.getbbox())
    w, h = size
    factor = min((w - 8) / im.width, (h - 9) / im.height, 1.)
    if factor < 1.:
        im = im.resize((max(1, round(im.width * factor)), max(1, round(im.height * factor))), Image.Resampling.LANCZOS)
        im = im.crop(im.getbbox())  # Resampling can remove a faint edge pixel.
    out = Image.new('RGBA', size)
    out.alpha_composite(im, ((w - im.width) // 2, h - 4 - im.height))
    return out
