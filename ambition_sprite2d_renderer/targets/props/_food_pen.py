"""The pen of the food: flat tones, and one bold line round the whole thing.

The people and the monsters have a dark contour and flat colour. The food
keeps its shapes and its coloured lines inside; this pen lays its colour flat
and gives it their contour.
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


def surface(c, points, colors, *, kind='shell', seed=0):
    """Paint a shape in a flat colour with a hard shade at the lower right.

    It takes what the graded ``surface`` takes: the kind and the seed of the
    grain have no use here. The returned mask clips later marks."""
    mask = contour_mask(c, points)
    xs, ys = [x for x, _ in points], [y for _, y in points]
    reach = max(1, round(SHADE * c.s * min(max(xs) - min(xs), max(ys) - min(ys))))
    lit = np.zeros((c.image.height, c.image.width), dtype=np.uint8)
    lit[:-reach, :-reach] = np.asarray(mask)[reach:, reach:]
    shaded = Image.new('RGBA', c.image.size, tint(colors[1], colors[0], .12))
    shaded.paste(tint(colors[2], colors[1], .12), mask=Image.fromarray(lit))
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
    under = Image.new('RGBA', c.image.size, CARTOON[1])
    under.putalpha(wide)
    under.alpha_composite(c.image)
    c.image = under
    return c.finish()
