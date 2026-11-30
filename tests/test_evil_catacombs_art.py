"""Artwork and placement contracts for the two contiguous catacomb props."""
from dataclasses import replace

import numpy as np

from ambition_sprite2d_renderer.targets.props import evil_catacombs_props as art
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size
from ambition_sprite2d_renderer.targets.props._town_kit import Canvas


def test_catacombs_keep_room_coordinates():
    west, east = (art.PIECES[f'catacombs_{side}'] for side in ('west', 'east'))
    assert west.frame == (16, 0, 1280, 512)
    assert east.frame == (1280, 32, 2544, 512)
    assert frame_size(west) == (2528, 1024)
    assert frame_size(east) == (2528, 960)
    assert art.SHRINE_PLATFORMS == ((1328, 1488, 448), (1488, 1920, 384), (1920, 2112, 448))


def test_masonry_is_continuous_across_piece_boundary():
    # Compare two independently rendered windows with the same region of a
    # single larger window, before final raster quantization and dithering.
    whole = Canvas('whole', 160, 480, origin=(1200, 32), ppu=.5)
    art.catacomb_vault(whole, 16, 2544)
    west = Canvas('west', 80, 480, origin=(1200, 32), ppu=.5)
    east = Canvas('east', 80, 480, origin=(1280, 32), ppu=.5)
    art.catacomb_vault(west, 16, 1280)
    art.catacomb_vault(east, 1280, 2544)
    merged = np.concatenate((west.rgb, east.rgb), axis=1)
    # Ignore the subpixel edge of the distant window bounds. Both sides of
    # the actual 1280 seam must agree with the uncut wall.
    np.testing.assert_allclose(merged[:, 6:-6], whole.rgb[:, 6:-6], atol=.5)


def test_west_secret_opening_and_shaft_are_preserved():
    piece = replace(art.PIECES['catacombs_west'], px=1.)
    image = draw('catacombs_west', piece, art.PAL)
    a = np.asarray(image.getchannel('A'))
    assert np.max(a[400:, :32]) == 0  # the cracked wall lives in its own sprite
    assert np.min(a[:32, 24:88]) == 255  # visible depth of the ladder shaft
    assert np.max(a[:32, 88:]) == 0  # no new ceiling geometry
    assert np.min(a[40:399, :]) == 255


def test_east_rubble_platform_caps_align_with_the_map():
    piece = replace(art.PIECES['catacombs_east'], px=1.)
    im = draw('catacombs_east', piece, art.PAL)
    assert im.size == (1264, 480)
    assert im.getchannel('A').getextrema() == (255, 255)
    # Sample the rendered leading lip of each existing platform, rather
    # than infer collision from the visual silhouette.
    for left, right, y in art.SHRINE_PLATFORMS:
        x = left + 12 - 1280
        r, g, b, _ = im.getpixel((x, y + 1 - 32))
        assert r >= 120 and r > g > b
