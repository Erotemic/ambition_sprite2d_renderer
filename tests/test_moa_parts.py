"""Check the moa's fixed limb lengths, authored views and published parts."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import moa
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def test_existing_clip_contract():
    assert moa.FRAME_SIZE == (352, 320)
    assert {row for row, _, _ in K.ENEMY_ROWS if row != 'windup'} <= {row for row, _, _ in moa.ROWS}
    assert moa.ROWS[-1][0] == 'turnaround'


@pytest.mark.parametrize('row,count,_duration', moa.ROWS[:-1])
def test_leg_and_neck_lengths(row, count, _duration):
    for i in range(count):
        p = moa.pose(row, i, count)
        for near in (False, True):
            hip, hock, ankle, _ = moa.leg_geometry(p, near, 'side')
            assert math.dist(hip, hock) == pytest.approx(44.)
            assert math.dist(hock, ankle) == pytest.approx(59.)
        points, lengths = moa.neck_geometry(p, 'side')
        for a, b, length in zip(points, points[1:], lengths):
            assert math.dist(a, b) == pytest.approx(length)


def test_walk_targets_and_support():
    for i in range(128):
        p = moa.pose('walk', i, 128)
        for near in (True, False):
            dx, lift = moa.WALK.foot_offset(p.walk, 0 if near else .5)
            _, _, ankle, _ = moa.leg_geometry(p, near, 'side')
            assert ankle == pytest.approx((moa.PIVOT_X + (13 if near else -21) + dx,
                                           moa.GROUND - 12 - (0 if near else 3) - lift))


def test_authored_frames_fit_cell():
    for row, count, _ in moa.ROWS:
        for i in range(count):
            image = moa.render_frame(row, i, count)
            box = visible_bbox(image)
            if row == 'death' and i == count - 1:
                assert box is None
            else:
                assert box is not None
                assert 0 < box[0] < box[2] < image.width
                assert 0 < box[1] < box[3] < image.height


def test_cold_turnaround_records_the_articulated_pose():
    moa.turn_center.cache_clear()
    with recorded_paint(paint=False) as record:
        frame = moa.render_frame('turnaround', 0, 5)
    assert frame.getbbox() is None
    assert {'torso', 'head', 'neck_base'} <= {part.name for part in record.ops_for(frame)}


def test_published_parts_and_interpolation(tmp_path):
    moa.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / 'moa_parts.ron')
    assert not book.baked_clips
    assert book.realize == 'parts'
    assert set(book.clips) == {row for row, _, _ in moa.ROWS}
    assert book.feet[0] == pytest.approx(moa.turn_center())
    for row in moa.TWEENS:
        frames = book.clips[row][1]
        n = len(frames)
        for i in range(n if row in K.LOOPS else n-1):
            if row == 'death' and i == n-2:
                # The final frame is fully transparent.
                continue
            a, b = frames[i], frames[(i + 1) % n]
            for t in (.25, .5, .75):
                draws = {d.track: d for d in blend_draws(a, b, t, book.track_parents)}
                for parent, child, length in [('neck_base','neck_lower',28.),
                                               ('neck_lower','neck_middle',30.),
                                               ('neck_middle','neck_top',28.),
                                               ('neck_top','head',23.)]:
                    assert math.dist(draws[parent].at, draws[child].at) == pytest.approx(length, abs=.5)
                for side in ('near','far'):
                    for parent, child, length in [('thigh','shank',44.),('shank','foot',59.)]:
                        assert math.dist(draws[f'{side}_{parent}'].at, draws[f'{side}_{child}'].at) == pytest.approx(length, abs=.5)
