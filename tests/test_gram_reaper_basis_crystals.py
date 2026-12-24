"""The basis crystals: a player must know which one breaks, and which way a
blow sends each of the others."""
import pytest

from ambition_sprite2d_renderer.targets.characters import _basis_crystal as crystal
from ambition_sprite2d_renderer.targets.characters import gram_reaper_basis_anchor as anchor
from ambition_sprite2d_renderer.targets.characters import gram_reaper_basis_node as node

GEMS = [node.GEM, *anchor.GEMS.values()]


def _box(image, threshold):
    return image.getchannel("A").point(lambda a: 255 if a > threshold else 0).getbbox()


def _live(gem):
    for row, count, _ in crystal.ROWS:
        if row != "death":
            for i in range(count):
                yield crystal.render_frame(gem, row, i, count)


@pytest.mark.parametrize("gem", GEMS, ids=lambda gem: gem.name)
def test_a_crystal_stays_in_its_frame_on_its_pivot_with_a_bright_heart(gem):
    # The threads of the basis go to the middle of the frame.
    for image in _live(gem):
        assert image.size == crystal.FRAME_SIZE
        left, top, right, bottom = _box(image, 24)
        assert 1 <= left and 1 <= top and right <= 127 and bottom <= 127
        r, g, b, a = image.getpixel((64, 64))
        assert a == 255 and min(r, g, b) > 200
    assert crystal.render_frame(gem, "death", 7, 8).getchannel("A").getbbox() is None


@pytest.mark.parametrize("gem", GEMS, ids=lambda gem: gem.name)
def test_a_crystal_is_long_only_on_the_ways_it_slides(gem):
    for image in _live(gem):
        left, top, right, bottom = _box(image, 200)
        assert (right - left > 108, bottom - top > 108) == (0 in gem.ways, 1 in gem.ways)


@pytest.mark.parametrize("gem", GEMS, ids=lambda gem: gem.name)
def test_no_crystal_has_the_gold_of_the_open_core(gem):
    for image in _live(gem):
        assert not [p for p in image.getdata() if p[3] > 128 and p[0] > p[2] + 40]
