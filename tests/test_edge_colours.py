"""Clear and faint pixels at an edge have a colour that the game can filter."""
from PIL import Image

from ambition_sprite2d_renderer.authoring.packer import prepare_frame_for_linear_sampling
from ambition_sprite2d_renderer.image_io import FAINT, save_channels, settle_edge_colours, settle_png


def edge(faint=FAINT):
    """A dark shape, a nearly clear white pixel beside it, and clear black."""
    image = Image.new("RGBA", (8, 5))
    for y in range(5):
        for x in range(3):
            image.putpixel((x, y), (40, 20, 60, 255))
        image.putpixel((3, y), (255, 255, 255, faint))
    return image


def test_a_faint_pixel_takes_the_colour_of_the_shape_it_touches():
    image = edge()
    settled = settle_edge_colours(image)
    assert settled.getpixel((3, 2)) == (40, 20, 60, FAINT)
    assert settled.getchannel("A").tobytes() == image.getchannel("A").tobytes()
    assert settled.crop((0, 0, 3, 5)).tobytes() == image.crop((0, 0, 3, 5)).tobytes()


def test_a_firm_pixel_keeps_its_colour_and_colours_the_clear_one_beside_it():
    settled = settle_edge_colours(edge(FAINT + 1))
    assert settled.getpixel((3, 2)) == (255, 255, 255, FAINT + 1)
    assert settled.getpixel((4, 2)) == (255, 255, 255, 0)


def test_a_second_call_changes_nothing():
    once = settle_edge_colours(edge())
    assert settle_edge_colours(once).tobytes() == once.tobytes()


def test_a_soft_glow_with_no_firm_pixel_keeps_its_colour():
    glow = Image.new("RGBA", (4, 4), (90, 200, 255, FAINT))
    assert settle_edge_colours(glow).tobytes() == glow.tobytes()


def test_a_packed_frame_takes_no_colour_from_the_next_frame():
    page = Image.new("RGBA", (12, 5))
    page.paste((200, 30, 30, 255), (1, 1, 5, 4))
    page.paste((30, 30, 200, 255), (7, 1, 11, 4))
    prepare_frame_for_linear_sampling(page, (1, 1, 4, 3), 1)
    prepare_frame_for_linear_sampling(page, (7, 1, 4, 3), 1)
    assert page.getpixel((5, 2)) == (200, 30, 30, 0)
    assert page.getpixel((6, 2)) == (30, 30, 200, 0)


def test_a_picture_on_disk_is_written_only_when_it_changes(tmp_path):
    path = tmp_path / "loose.png"
    edge().save(path)
    assert settle_png(path)
    assert not settle_png(path)


def test_the_repair_of_published_art_settles_each_frame_and_only_marks_what_it_knows():
    from ambition_sprite2d_renderer.devtools import settle_published_edges as repair

    page = Image.new("RGBA", (12, 5))
    page.paste((200, 30, 30, 255), (1, 1, 5, 4))
    page.paste((30, 30, 200, 255), (7, 1, 11, 4))
    settled = repair.settle_page(page, {(1, 1, 4, 3), (7, 1, 4, 3)})
    assert settled.getpixel((5, 2)) == (200, 30, 30, 0)
    assert settled.getpixel((6, 2)) == (30, 30, 200, 0)

    path, (before, after) = next(iter(repair.CHANGED.items()))
    recipe = {"inputs": {path: before, "other.py": "x"}}
    assert repair.settled_recipe(recipe, {path: after})["inputs"] == {path: after, "other.py": "x"}
    # A later version of the file can draw something else: the art stays stale.
    assert repair.settled_recipe(recipe, {path: "later"}) == recipe
    assert repair.settled_recipe({"inputs": {path: "older"}}, {path: after})["inputs"] == {path: "older"}


def test_a_clear_pixel_that_touches_nothing_firm_is_black():
    image = edge()
    image.putpixel((6, 2), (255, 255, 255, 0))
    assert settle_edge_colours(image).getpixel((6, 2)) == (0, 0, 0, 0)


def test_a_sheet_of_channels_keeps_each_channel_where_the_alpha_is_clear(tmp_path):
    from ambition_sprite2d_renderer.quality import resize_png

    sheet = Image.new("RGBA", (16, 16), (90, 160, 40, 0))
    sheet.putpixel((3, 3), (0, 0, 0, 255))
    full, half = tmp_path / "full.png", tmp_path / "half.png"
    save_channels(sheet, full)
    assert not settle_png(full)
    resize_png(full, half, 0.5)
    assert not settle_png(half)
    with Image.open(full) as kept, Image.open(half) as small:
        assert kept.tobytes() == sheet.tobytes()
        assert small.size == (8, 8) and small.getpixel((7, 7)) == (90, 160, 40, 0)
