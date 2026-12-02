"""Check the dodo's articulated ground motion and runtime publication."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import dodo as d


def test_flightless_wildlife():
    assert d.ACTOR_METADATA['actor']['character_id'] == 'dodo'
    assert d.ACTOR_METADATA['actions']['default_preset'] == 'peaceful'
    assert 'flightless' in d.ACTOR_METADATA['body']['traits']
    assert 'fly' not in {name for name, _, _ in d.ROWS}


@pytest.mark.parametrize('row', d.TWEENS)
def test_geometry(row):
    for i in range(96):
        p = d.pose(row, i, 96)
        base, head, _ = d.neck_geometry(p, 'side')
        assert math.dist(base, head) == pytest.approx(d.NECK_LENGTH)
        for near in (False, True):
            hip, knee, ankle, _ = d.leg_geometry(p, near, 'side')
            assert math.dist(hip, knee) == pytest.approx(d.UPPER)
            assert math.dist(knee, ankle) == pytest.approx(d.LOWER)
            x = d.ROOT[0] + (13 if near else -19)
            y = d.GROUND - 10 - (0 if near else 2)
            if p.gait:
                dx, lift = p.gait.foot_offset(p.phase, 0 if near else .5)
                x += dx
                y -= lift
            x += p.collapse * (16 if near else -8)
            assert ankle == pytest.approx((x, y))


def test_forage_reaches_ground():
    p = d.pose('forage', 5, 10)
    _, head, _ = d.neck_geometry(p, 'side')
    tip = d.add(head, d.rot((58, 20), p.head_pitch))
    assert d.GROUND - 8 <= tip[1] <= d.GROUND


def test_authored_frames_fit():
    for row, count, _ in d.ROWS:
        for i in range(count):
            im = d.render_frame(row, i, count)
            x0, y0, x1, y1 = visible_bbox(im)
            assert 0 < x0 < x1 < im.width
            assert 0 < y0 < y1 < im.height


def test_publication(tmp_path):
    d.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / 'dodo_parts.ron')
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {row for row, _, _ in d.ROWS}
    assert book.feet[0] == pytest.approx(d.turn_center())
    for row in d.TWEENS:
        frames = book.clips[row][1]
        count = len(frames)
        for i in range(count if row in d.LOOPS else count - 1):
            for u in (.25, .5, .75):
                draws = blend_draws(frames[i], frames[(i + 1) % count], u,
                                    book.track_parents)
                tracks = {draw.track: draw for draw in draws}
                for parent, child, length in [('neck', 'head', d.NECK_LENGTH)]+[
                    (side + '_' + a, side + '_' + b, length)
                    for side in ('near', 'far')
                    for a,b,length in [('thigh','shank',d.UPPER),('shank','foot',d.LOWER)]]:
                    assert math.dist(tracks[parent].at, tracks[child].at) == pytest.approx(length, abs=.5)
                for flip in (False, True):
                    canvas = Image.new('RGBA', book.frame_size)
                    book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                    x0,y0,x1,y1 = visible_bbox(canvas)
                    assert 0 < x0 < x1 < canvas.width
                    assert 0 < y0 < y1 < canvas.height
