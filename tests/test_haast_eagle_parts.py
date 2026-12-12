"""Check the eagle's action contract, limb geometry and published parts."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import haast_eagle as e
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def test_clip_contract():
    rows = {row for row, _, _ in e.ROWS}
    assert {row for row, _, _ in K.ENEMY_ROWS if row != 'windup'} <= rows
    assert 'brain_windup' in rows
    assert e.ACTOR_METADATA['actor']['character_id'] == 'haast_eagle'
    assert e.ACTOR_METADATA['body']['body_plan'] == 'Avian'
    assert e.ACTOR_METADATA['body']['locomotion_hint'] == 'Float'


@pytest.mark.parametrize('row', e.TWEENS)
def test_geometry(row):
    for i in range(96):
        p = e.pose(row, i, 96)
        for near in (False, True):
            shoulder, wrist, tip, *_ = e.wing_geometry(p, near)
            assert math.dist(shoulder, wrist) == pytest.approx(e.ARM)
            assert math.dist(wrist, tip) == pytest.approx(e.HAND)
            hip, knee, foot, *_ = e.leg_geometry(p, near)
            assert math.dist(hip, knee) == pytest.approx(e.THIGH)
            assert math.dist(knee, foot) == pytest.approx(e.SHANK)


def test_all_frames_fit():
    for row, count, _ in e.ROWS:
        for i in range(count):
            im = e.render_frame(row, i, count)
            box = visible_bbox(im)
            if row == 'death' and i == count-1:
                assert box is None
            else:
                assert box is not None
                assert 0 < box[0] < box[2] < im.width
                assert 0 < box[1] < box[3] < im.height


def test_published_parts(tmp_path):
    e.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path/'haast_eagle_parts.ron')
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {name for name, _, _ in e.ROWS}
    assert book.feet[0] == pytest.approx(e.turn_center())
    for row in e.TWEENS:
        frames = book.clips[row][1]
        count = len(frames)
        for i in range(count if row in e.LOOPS else count-1):
            if row == 'death' and i == count-2:
                continue
            for u in (.25, .5, .75):
                draws = blend_draws(frames[i], frames[(i+1)%count], u, book.track_parents)
                tracks = {d.track:d for d in draws}
                for side in ('near', 'far'):
                    for a,b,L in [('wing','hand',e.ARM),('thigh','shank',e.THIGH),('shank','foot',e.SHANK)]:
                        assert math.dist(tracks[side+'_'+a].at,tracks[side+'_'+b].at) == pytest.approx(L,abs=.5)
                for flip in (False,True):
                    canvas = Image.new('RGBA',book.frame_size)
                    book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                    box = visible_bbox(canvas)
                    assert box is not None
                    assert 0 < box[0] < box[2] < canvas.width
                    assert 0 < box[1] < box[3] < canvas.height


def test_preparation_reaches_forward_and_lifts_wings():
    p = e.pose('brain_windup', 1, 4)
    assert p.grip < .2
    for near in (False, True):
        shoulder, _, tip, *_ = e.wing_geometry(p, near)
        hip, _, foot, *_ = e.leg_geometry(p, near)
        assert tip[1] < shoulder[1] - 60
        assert foot[0] > hip[0] + 15
    # The feet retract for a glide and the tail drops in the windup.
    glide = e.pose('glide', 0, 8)
    assert glide.grip > .8
    assert p.tail < -70
