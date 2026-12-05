"""The split baggage equipment keeps the original authored contact lines."""
import pytest
from ambition_sprite2d_renderer.targets.props import authority_concourse_props as a
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size


@pytest.mark.parametrize('name, bottom', [
    ('authority_baggage_cart', a.BAGGAGE_CART_FOOT),
    ('authority_baggage_nest', a.BAGGAGE_NEST_FOOT),
    ('authority_baggage_counter', a.BAGGAGE_COUNTER_FOOT),
    ('authority_baggage_bell', a.BAGGAGE_BELL_FOOT),
    *[(f'authority_luggage_{key}', 10 + h) for key, (_,h,_,_) in a.BAGGAGE_CASES.items()],
])
def test_reusable_prop_contact(name, bottom):
    piece = a.PIECES[name]
    im = draw(name, piece, a.PAL)
    assert im.size == frame_size(piece)
    box = im.getbbox()
    assert box and 0 < box[0] < box[2] < im.width
    assert 0 < box[1] < box[3] < im.height
    assert abs(box[3] - bottom * piece.px) <= 2


def test_conveyor_continuous_walk_line():
    name = 'authority_baggage_conveyor'
    p = a.PIECES[name]
    alpha = draw(name, p, a.PAL).getchannel('A')
    left = a.BAGGAGE_CONVEYOR_LEFT
    width = a.CONVEYOR[1] - a.CONVEYOR[0]
    y = round((a.BAGGAGE_CONVEYOR_TOP + 1) * p.px)
    assert alpha.crop((round((left+1)*p.px), y, round((left+width-1)*p.px), y+1)).getextrema()[0] >= 240
    assert abs(alpha.getbbox()[3] - a.BAGGAGE_CONVEYOR_FOOT*p.px) <= 2


def test_claw_and_lamp_are_independent():
    for name in ('authority_baggage_ceiling_lamp', 'authority_baggage_claw'):
        p = a.PIECES[name]
        im = draw(name, p, a.PAL)
        x0,y0,x1,y1 = im.getbbox()
        assert 0 < x0 < x1 < im.width and 0 < y0 < y1 < im.height
        assert im.getchannel('A').getpixel((1, im.height//2)) == 0
