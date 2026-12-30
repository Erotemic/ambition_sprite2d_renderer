"""Density-aware publication of independent flat scenery cards."""
from dataclasses import dataclass
from functools import lru_cache
from math import ceil
from typing import Callable

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt


@lru_cache(maxsize=128)
def _frame(size,draw):
    c=Canvas(size,super_scale=3)
    draw(c)
    im=c.finish()
    bounds=im.getbbox()
    if not bounds or min(bounds[:2])<=0 or bounds[2]>=size[0] or bounds[3]>=size[1]:
        raise ValueError(f'Flat elevation clipped: {draw} {bounds} in {size}')
    return im


@dataclass(frozen=True)
class FlatPropArt(PropArt):
    prop_role = "scenery"
    painter: Callable | None = None

    def preview_frame(self, density):
        """Repaint in logical units. Do not change the publication frame size."""
        if type(density) is not int or density not in (1,2,3):
            raise ValueError('Flat preview density must be 1, 2 or 3')
        if density==1:
            return self.assemble()
        c=Canvas(self.size,super_scale=2*density)
        self.painter(c)
        im=c.image.resize(tuple(n*density for n in self.size),Image.Resampling.LANCZOS)
        bounds=im.getbbox()
        if not bounds or min(bounds[:2])<=0 or bounds[2]>=im.width or bounds[3]>=im.height:
            raise ValueError('Dense flat elevation clipped')
        return im


def flat_art(size,draw,material='stone'):
    return FlatPropArt(size,lambda:(_frame(size,draw),),material,painter=draw)


@dataclass(frozen=True)
class _Western:
    """`draw`, then the Western look over it (`western_toon.building`)."""
    draw: Callable
    contour: float

    def __call__(self, canvas):
        from ...authoring.western_toon import building

        self.draw(canvas)
        building(canvas, self.contour)


#: A thin bar has a thin line, or the line is all that is left of it.
_CONTOUR = {'stone': 4.0, 'wood': 2.6, 'soil': 0.0}
#: A piece that repeats side by side has no contour: its line would show at
#: each joint.
_JOINED = ('retaining', 'edge', 'promenade', 'masonry_deck', 'rail', 'deck', 'wall', 'floor', 'planter', 'greenery', 'laundry')


def western_art(size, draw, material='stone'):
    """Flat art of a Western building or fitting, in the look of
    `authoring.western_toon`. Art that the look's own pen drew stays as it is."""
    name = getattr(draw, 'func', draw).__name__
    contour = 0.0 if any(part in name for part in _JOINED) else _CONTOUR.get(material, 1.2)
    return flat_art(size, _Western(draw, contour), material)


def _even_last_rows(im, density):
    """Give the last rows of a landform the colour of the rows above them. The
    resampling brightens a flat cut's last row, and the game continues that
    row down as the ground under the card."""
    a = np.asarray(im).copy()
    # The last wide solid row: the resampling can leave a faint row below it.
    foot = min(a.shape[0] - 1, max(y for y in range(a.shape[0]) if (a[y, :, 3] >= 250).mean() > 0.4) + density)
    clean = foot - 5 * density
    a[clean + 1:foot + 1, :, :3] = np.where(a[clean:clean + 1, :, 3:] > 0, a[clean:clean + 1, :, :3], a[clean + 1:foot + 1, :, :3])
    return Image.fromarray(a, im.mode)


@dataclass(frozen=True)
class GroundPropArt(FlatPropArt):
    def preview_frame(self, density):
        im = super().preview_frame(density)
        return im if density == 1 else _even_last_rows(im, density)


def ground_art(size, draw, material='stone'):
    """Flat art whose foot is ground that the game continues down."""
    return GroundPropArt(size, lambda: (_even_last_rows(_frame(size, draw), 1),), material, painter=draw)


@dataclass(frozen=True)
class SoftPropArt(PropArt):
    prop_role = "scenery"
    render_at_density: Callable | None = None

    def preview_frame(self, density):
        return self.render_at_density(density)


def soft_art(source, radius):
    """Filter a flat frame in premultiplied alpha. Keep a clear border."""
    pad = ceil(3 * radius) + 2
    size = tuple(n + 2 * pad for n in source.size)

    def render(density):
        image = source.preview_frame(density)
        frame = ImageOps.expand(image.convert("RGBa"), pad * density)
        blurred = Image.fromarray(np.asarray(frame), "RGBA").filter(ImageFilter.GaussianBlur(radius * density))
        return Image.fromarray(np.asarray(blurred), "RGBa").convert("RGBA")

    return SoftPropArt(size, lambda: (render(1),), source.material, render_at_density=render)
