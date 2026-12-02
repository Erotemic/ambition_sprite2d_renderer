"""The standalone painter must match the padded-square rotation."""
import math
import random

import numpy as np
import pytest
from PIL import Image, ImageDraw

from ambition_sprite2d_renderer.authoring.rigdoc import (
    _rotate_bounded, blit_rotated, normalize_degrees, squashed_sprite,
)
from ambition_sprite2d_renderer.core.draw import rotate_transparent_sprite


def legacy_blit(canvas, sprite, pivot, at, angle, opacity=1, *,
                resample=Image.Resampling.BICUBIC, scale_y=1):
    """Reference implementation before the bounded affine transform."""
    if scale_y != 1 and scale_y > 0:
        sprite, pivot = squashed_sprite(sprite, pivot, scale_y)
    angle = normalize_degrees(angle)
    px, py = pivot
    if angle == 0:
        rot = sprite
        anchor = (round(px), round(py))
    else:
        w, h = sprite.size
        radius = math.ceil(max(math.hypot(x - px, y - py)
                               for x in (0, w) for y in (0, h))) + 2
        pad = Image.new("RGBA", (2 * radius, 2 * radius))
        pad.alpha_composite(sprite, (radius - round(px), radius - round(py)))
        rot = rotate_transparent_sprite(pad, -angle, center=(radius, radius), resample=resample)
        anchor = (radius, radius)
    if opacity < 1:
        rot = rot.copy()
        rot.putalpha(rot.getchannel("A").point(lambda v: int(v * opacity)))
    canvas.alpha_composite(rot, (round(at[0]) - anchor[0], round(at[1]) - anchor[1]))


@pytest.mark.parametrize("resample", [Image.Resampling.BICUBIC, Image.Resampling.BILINEAR,
                                     Image.Resampling.NEAREST])
@pytest.mark.parametrize("padding", [False, True])
def test_bounded_rotation_matches_square(resample, padding):
    rng = random.Random(155)
    pixels = np.random.default_rng(155)
    for i in range(100):
        w, h = rng.randint(1, 100), rng.randint(1, 100)
        rgba = pixels.integers(0, 256, (h, w, 4), dtype=np.uint8)
        if padding:
            rgba[:h // 3, :, 3] = 0
            rgba[:, :w // 3, 3] = 0
            if i % 3 == 1:
                rgba[..., 3] = 0
        image = Image.fromarray(rgba)
        # Include exterior pivots, whole and fractional coordinates, clipping,
        # nonzero RGB under transparent pixels, and exact quarter turns.
        pivot = (rng.uniform(-30, w + 30), rng.uniform(-30, h + 30))
        if i % 5 == 0:
            pivot = tuple(round(v) for v in pivot)
        at = (rng.uniform(-10, 170), rng.uniform(-10, 170))
        angle = rng.choice([0, 90, 180, 270, 30, 45, -45, 89.9999, rng.uniform(-180, 180)])
        opacity = rng.choice([1, 0.6, 0])
        scale_y = rng.choice([1, 1, 0.6, 1.3])
        expected = Image.new("RGBA", (160, 160), (43, 90, 20, 123))
        actual = expected.copy()
        legacy_blit(expected, image, pivot, at, angle, opacity, resample=resample, scale_y=scale_y)
        blit_rotated(actual, image, pivot, at, angle, opacity, resample=resample, scale_y=scale_y)
        assert actual.tobytes() == expected.tobytes(), (i, angle, pivot, opacity, scale_y)


def test_exterior_pivot_does_not_allocate_empty_square():
    image = Image.new("RGBA", (120, 24))
    ImageDraw.Draw(image).rectangle((0, 0, 119, 23), fill=(200, 140, 100, 210))
    pivot = (-1500.0, 900.0)
    rotated, anchor = _rotate_bounded(image, pivot, 25, Image.Resampling.BICUBIC)
    # Only the rotated part and filter margin remain, not the distant pivot.
    assert rotated.width < 140
    assert rotated.height < 90
    assert abs(anchor[0]) > 1000


def test_rotation_crops_transparent_source_padding():
    image = Image.new("RGBA", (640, 640))
    ImageDraw.Draw(image).ellipse((290, 310, 355, 409), fill=(100, 200, 71, 230))
    pivot = (320.0, 320.0)
    rotated, _ = _rotate_bounded(image, pivot, 25, Image.Resampling.BICUBIC)
    assert rotated.width < image.width and rotated.height < image.height
