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
class SoftPropArt(PropArt):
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
