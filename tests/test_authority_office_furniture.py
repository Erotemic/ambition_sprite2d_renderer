"""Reusable static furniture has explicit frame-local contact anchors."""
import pytest
from ambition_sprite2d_renderer.targets.props import authority_manifest_office_props as a
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size


@pytest.mark.parametrize('name, left, width, top, bottom', [
    ('authority_office_chair', a.OFFICE_CHAIR_LEFT, a.OFFICE_CHAIR_WIDTH,
     a.OFFICE_CHAIR_SEAT_Y, a.OFFICE_CHAIR_FOOT_Y),
    ('authority_office_counter', a.OFFICE_COUNTER_LEFT, 336,
     a.OFFICE_COUNTER_TOP, a.OFFICE_COUNTER_FOOT),
    ('authority_filing_cabinet_low', a.OFFICE_CABINET_LEFT, 160,
     a.OFFICE_CABINET_TOP, a.OFFICE_CABINET_TOP + 128),
    ('authority_filing_cabinet_tall', a.OFFICE_CABINET_LEFT, 184,
     a.OFFICE_CABINET_TOP, a.OFFICE_CABINET_TOP + 256),
    ('authority_file_tray', a.OFFICE_TRAY_LEFT, 80, a.OFFICE_TRAY_TOP, 46),
])
def test_office_walk_surface_and_foot(name, left, width, top, bottom):
    piece = a.PIECES[name]
    im = draw(name, piece, a.PAL)
    assert im.size == frame_size(piece)
    alpha = im.getchannel('A')
    box = alpha.getbbox()
    assert 0 < box[0] < box[2] < im.width
    assert 0 < box[1] < box[3] < im.height
    assert abs(box[3] / piece.px - bottom) <= 1.0
    # Sampling well within the top excludes the rounded seat corners.
    for t in (.25, .5, .75):
        x = round((left + t * width) * piece.px)
        y = round((top + 1) * piece.px)
        assert alpha.getpixel((x, y)) >= 240, (name, x, y)


def test_counter_slot_is_open():
    name = 'authority_office_counter'
    p = a.PIECES[name]
    alpha = draw(name, p, a.PAL).getchannel('A')
    x, y = 180, a.OFFICE_COUNTER_TOP - 12
    assert alpha.getpixel((round(x*p.px), round(y*p.px))) == 0
    assert 0 < alpha.getpixel((round(120*p.px), round(y*p.px))) < 100


@pytest.mark.parametrize('name, foot', [
    ('authority_ticket_dispenser', a.OFFICE_TICKET_FOOT_Y),
    ('authority_office_stamp', 80),
])
def test_independent_fixture_base(name, foot):
    p = a.PIECES[name]
    box = draw(name, p, a.PAL).getbbox()
    assert abs(box[3] / p.px - foot) <= 1.0
