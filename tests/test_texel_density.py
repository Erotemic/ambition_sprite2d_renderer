"""A pattern finer than the logical frame must survive publication."""

from PIL import Image

from ambition_sprite2d_renderer.authoring import rigdoc
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, build_rig_flipbook
from ambition_sprite2d_renderer.authoring.texel_density import part_density


def test_close_view_keeps_stripes_and_the_same_pivot(tmp_path):
    stripe = Image.new("RGBA", (32, 32), "black")
    for x in range(0, 32, 2):
        stripe.paste("white", (x, 0, x+1, 32))

    def render(row, index, count):
        canvas = Image.new("RGBA", (96, 96))
        rigdoc.blit_rotated(canvas, stripe, (16, 16), (48, 48), 0)
        return rigdoc.downsampled_canvas(canvas, (24, 24))

    book = build_rig_flipbook(
        "sample", [("idle", 1, 100)], render, None, (12, 16), (24, 24),
        part_detail=part_density(body_px=8, world_height=8),
    )
    result = PartFlipbook.from_published(book.write(tmp_path)["ron"])
    draw = result.clips["idle"][1][0][0]
    part = result.part_image(draw.part)
    y = part.height // 2
    x = part.width // 2
    assert abs(part.getpixel((x, y))[0] - part.getpixel((x+1, y))[0]) > 200
    assert result.frame_size == (24, 24)
    assert draw.at == (0, -4)
    assert result.recompose("idle", 0).getpixel((12, 12))[0] in range(120, 136)
