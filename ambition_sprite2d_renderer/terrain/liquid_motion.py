"""Shared animated liquid tiles for the themed fixture renderer.

The atlas has two columns, eight rows, and a one-pixel guard on each side
of each frame. See ambition_render/rendering/terrain_skin.rs. Frames are
100 ms apart. The body repeats in both axes. The surface repeats along x.
The physical waterline is five units below the surface picture's top.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from PIL import Image

from .skins import PX_PER_UNIT

PERIOD = 128
BODY_HEIGHT = 64
SURFACE_HEIGHT = 16
SURFACE_LINE = 5
FRAMES = 16
COLUMNS = 2
GUARD = 1


@dataclass(frozen=True)
class LiquidLook:
    base: tuple[int, int, int]
    alpha: float
    light: tuple[int, int, int]
    shade: tuple[int, int, int]
    crest: tuple[int, int, int]
    amplitude: float
    contrast: float


CLEAR = LiquidLook((43, 149, 185), .33, (165, 233, 244), (16, 77, 114),
                   (231, 254, 255), 1.85, .22)
MURKY = LiquidLook((24, 52, 46), .90, (111, 151, 121), (8, 20, 20),
                   (164, 199, 162), 1.25, .16)


def _coords(height):
    y, x = np.mgrid[:height * PX_PER_UNIT, :PERIOD * PX_PER_UNIT]
    return (x + .5) / PX_PER_UNIT, (y + .5) / PX_PER_UNIT


def _rgba(rgb, alpha):
    colour = np.broadcast_to(np.asarray(rgb, dtype=float), (*alpha.shape, 3))
    return Image.fromarray(np.rint(np.clip(np.dstack((colour, alpha * 255)), 0, 255)).astype('uint8'), 'RGBA')


def surface(look: LiquidLook, frame: int) -> Image.Image:
    """Draw a moving crest over the fixed water body and backdrop.

    The crest stays at or above the physical line. Put the base tint only
    above that line, because the body already supplies it below. This keeps
    the opacity of clear water unchanged and leaves the backdrop bounded by
    the authored volume. The light fades to zero before the bottom edge.
    """
    x, y = _coords(SURFACE_HEIGHT)
    phase = (frame % FRAMES) / FRAMES * math.tau
    u = math.tau * x / PERIOD
    wave = SURFACE_LINE - look.amplitude + look.amplitude * (
        .79 * np.sin(2 * u - phase) + .21 * np.sin(5 * u + phase + 1.2))
    d = y - wave
    fill = _rgba(look.base, look.alpha * np.clip(d * PX_PER_UNIT + .5, 0, 1) * (y < SURFACE_LINE))
    wet = np.clip(d * PX_PER_UNIT + .5, 0, 1)
    # Give the crest and the meniscus more contrast than the body currents.
    # All terms have integer spatial and temporal periods.
    fade = np.clip((SURFACE_HEIGHT - 1 - y) / 3, 0, 1)
    fill.alpha_composite(_rgba(look.shade, .24 * np.exp(-((d - 1.7) / .8)**2) * wet * fade))
    shimmer = .42 + .58 * (.5 + .5 * np.sin(7 * u - 2 * phase + .6))**2
    fill.alpha_composite(_rgba(look.light, .44 * np.exp(-((d - 3.1) / 1.3)**2) * shimmer * fade))
    fill.alpha_composite(_rgba(look.crest, (.66 + .26 * shimmer) * np.exp(-(d / .64)**2) * fade))
    glint = np.maximum(0, np.sin(6 * u - 2 * phase + .8))**9
    ripple = d - (5.1 + .55 * np.sin(3 * u + phase))
    fill.alpha_composite(_rgba(look.light, .38 * glint * np.exp(-(ripple / .42)**2) * fade))
    return fill


def body(look: LiquidLook, frame: int) -> Image.Image:
    x, y = _coords(BODY_HEIGHT)
    phase = (frame % FRAMES) / FRAMES * math.tau
    u = math.tau * x / PERIOD
    v = math.tau * y / BODY_HEIGHT
    fade = np.sin(v / 2)**2
    a = 3 * u + 1.4 * np.sin(v - phase) - phase
    b = 4 * u - 1.2 * np.sin(v + phase) + phase + .7
    ribbon = np.exp(-((np.sin(a) + .28 * np.sin(b)) / .20)**2)
    broken = (.5 + .5 * np.sin(2 * u + 2 * v + phase))**2
    im = _rgba(look.base, np.full_like(x, look.alpha))
    im.alpha_composite(_rgba(look.light, look.contrast * fade * ribbon * broken))
    im.alpha_composite(_rgba(look.shade, .12 * fade * (.5 + .5 * np.sin(2 * u - v + phase))**4))
    return im


def atlas(look: LiquidLook, draw, *, repeat_y: bool) -> Image.Image:
    """Pack the frames with periodic x guards and periodic or clamped y guards."""
    first = draw(look, 0)
    w, h = first.size
    stride_x, stride_y = w + 2 * GUARD, h + 2 * GUARD
    page = Image.new('RGBA', (stride_x * COLUMNS, stride_y * (FRAMES // COLUMNS)))
    for i in range(FRAMES):
        frame = np.asarray(draw(look, i))
        padded = np.pad(frame, ((0, 0), (GUARD, GUARD), (0, 0)), mode='wrap')
        padded = np.pad(padded, ((GUARD, GUARD), (0, 0), (0, 0)), mode='wrap' if repeat_y else 'edge')
        page.paste(Image.fromarray(padded), ((i % COLUMNS) * stride_x, (i // COLUMNS) * stride_y))
    return page


def water_clear_motion():
    return atlas(CLEAR, body, repeat_y=True)


def water_murky_motion():
    return atlas(MURKY, body, repeat_y=True)


def water_surface_motion():
    return atlas(CLEAR, surface, repeat_y=False)


def water_murky_surface_motion():
    return atlas(MURKY, surface, repeat_y=False)


PAINTERS = {
    'water_clear_motion': water_clear_motion,
    'water_murky_motion': water_murky_motion,
    'water_surface_motion': water_surface_motion,
    'water_murky_surface_motion': water_murky_surface_motion,
}
