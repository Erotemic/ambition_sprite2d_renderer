"""Regression tests for filtering and transforming transparent sprites.

The player robot's white shell exposed Lanczos negative-lobe ringing as
isolated pale pixels outside the real silhouette.  These tests pin the shared
RGBA transform seam instead of special-casing that asset.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from ambition_sprite2d_renderer.core.draw import (
    blending_draw,
    blur_transparent_sprite,
    paint_blurred_overlay,
    resize_transparent_sprite,
    rotate_transparent_sprite,
)


def test_bicubic_sprite_reduction_does_not_grow_a_lanczos_halo() -> None:
    source = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    ImageDraw.Draw(source).rectangle((10, 10, 29, 29), fill=(255, 255, 255, 255))

    reduced = resize_transparent_sprite(source, (10, 10), reducing_gap=3.0)

    # The source occupies exactly output pixels 2..7.  Lanczos produces faint
    # alpha at the outer image boundary for this fixture; bicubic does not.
    assert reduced.getchannel("A").getbbox() == (2, 2, 8, 8)
    assert all(
        reduced.getpixel((x, y))[3] == 0
        for y in range(10)
        for x in range(10)
        if not (2 <= x < 8 and 2 <= y < 8)
    )


def test_rotation_ignores_rgb_hidden_beneath_transparency() -> None:
    clean = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    dirty = Image.new("RGBA", (24, 24), (255, 255, 255, 0))
    for image in (clean, dirty):
        ImageDraw.Draw(image).rectangle((7, 4, 16, 19), fill=(18, 120, 220, 255))

    clean_rotated = rotate_transparent_sprite(clean, 23.5, center=(12, 12))
    dirty_rotated = rotate_transparent_sprite(dirty, 23.5, center=(12, 12))

    assert dirty_rotated.tobytes() == clean_rotated.tobytes()


def test_blur_ignores_rgb_hidden_beneath_transparency() -> None:
    clean = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    dirty = Image.new("RGBA", (24, 24), (255, 255, 255, 0))
    for image in (clean, dirty):
        ImageDraw.Draw(image).rectangle((7, 4, 16, 19), fill=(18, 120, 220, 255))

    blurred = blur_transparent_sprite(clean, 2.0)
    assert blurred.tobytes() == blur_transparent_sprite(dirty, 2.0).tobytes()
    assert 0 < blurred.getpixel((6, 12))[3] < 255


def test_blurred_overlay_keeps_canvas_edges_and_straight_color() -> None:
    def paint(draw):
        draw.rectangle((20, -3, 23, 8), fill=(20, 160, 230, 240))
        # This transparent mark changes the straight blur in the visible tail.
        draw.rectangle((36, 0, 41, 8), fill=(255, 4, 10, 0))

    for premultiplied in (True, False):
        layer = Image.new("RGBA", (49, 47))
        paint(blending_draw(layer))
        expected = Image.new("RGBA", layer.size)
        expected.alpha_composite(blur_transparent_sprite(layer, 2.6, premultiplied=premultiplied))
        actual = Image.new("RGBA", layer.size)
        paint_blurred_overlay(actual, paint, 2.6, premultiplied=premultiplied)
        assert actual.tobytes() == expected.tobytes()


def test_unrotated_parts_reduce_on_the_frame_grid() -> None:
    """An unrotated part must keep the sampling phase of the whole frame."""
    from ambition_sprite2d_renderer.authoring import rigdoc
    from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook

    back = Image.new("RGBA", (73, 100), (40, 100, 210, 255))

    def render(_row, _index, _count):
        frame = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        rigdoc.blit_rotated(frame, back, (0, 0), (13, 9), 0, part_name="back")
        return rigdoc.downsampled_canvas(frame, (32, 32))

    flipbook = build_rig_flipbook(
        "rest_parts", [("idle", 1, 100)], render, None, (0, 0), (32, 32)
    )
    assert flipbook.recompose("idle", 0).tobytes() == render("idle", 0, 1).tobytes()
