"""Static reusable plaza furniture keeps its authored placement anchors."""
import numpy as np

from ambition_sprite2d_renderer.targets.props import authority_plaza_props as a
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size


def test_bench_seat_and_floor():
    name = 'authority_bench'
    piece = a.PIECES[name]
    im = draw(name, piece, a.PAL)
    assert im.size == frame_size(piece)
    ppu = piece.px
    alpha = im.getchannel('A')
    # Seat centre, no occupancy or fake floor shadow baked into the sprite.
    x = round((a.BENCH_LEFT + a.BENCH_WIDTH / 2) * ppu)
    y = round((a.BENCH_SEAT_Y + 1) * ppu)
    assert alpha.getpixel((x, y)) > 240
    assert abs(alpha.getbbox()[3] - a.BENCH_FOOT_Y * ppu) <= 2
    assert alpha.getbbox()[0] > 0
    assert alpha.getbbox()[2] < im.width


def test_lamp_variants_share_emitter_and_foot():
    images = []
    for name in ('authority_lamp_post', 'authority_banner_lamp_post'):
        piece = a.PIECES[name]
        im = draw(name, piece, a.PAL)
        assert im.size == frame_size(piece)
        box = im.getbbox()
        assert 0 < box[0] < box[2] < im.width
        assert 0 < box[1] < box[3] < im.height
        # The 1.3-unit outline extends half its width beyond the base.
        assert abs(box[3] - (a.LAMP_FOOT_Y + 0.65) * piece.px) <= 1
        images.append(im)
    # The bracket and banner begin below the emitter, never change the glass.
    ppu = a.PIECES['authority_lamp_post'].px
    x, y = round(a.LAMP_X * ppu), round(a.LAMP_GLASS_Y * ppu)
    radius = round(7.5 * ppu)
    region = (x-radius, y-radius, x+radius, y+radius)
    # Canvas downsampling can differ by a rounding unit across frame sizes.
    left, right = [np.asarray(im.crop(region), dtype=int) for im in images]
    assert np.max(np.abs(left - right)) <= 2
    assert images[0].getpixel((x-round(4 * ppu), y))[3] == 255
