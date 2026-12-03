"""Check anatomy, timing, and published runtime parts."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import chupacabra as c


def test_anatomy_and_fixed_heel_chain():
    for row, n, _ in c.BASE_ROWS:
        for i in range(n):
            p = c.pose(row, i, n)
            for side in (-1, 1):
                for fore in (False, True):
                    a, b, d, e = c.limb_geometry(p, side, fore)
                    lengths = c.ARM_LENGTHS if fore else c.LEG_LENGTHS
                    assert math.dist(a, b) == pytest.approx(lengths[0])
                    assert math.dist(b, d) == pytest.approx(lengths[1])
                    if fore:
                        assert d == pytest.approx(e)
                    else:
                        assert math.dist(d, e) == pytest.approx(c.TARSUS_LENGTH)
                        assert d[1] < e[1]


@pytest.mark.parametrize('fast', [False, True])
def test_foot_stance(fast):
    gait = c.RUN if fast else c.WALK
    for i in range(100):
        p = c.Pose(cycle=i / 100, stride=1., fast=fast)
        contacts = 0
        for side in (-1, 1):
            x, lift = gait.foot_offset(p.cycle, 0 if side > 0 else .5)
            _, _, _, ball = c.limb_geometry(p, side, False)
            assert ball[1] == pytest.approx(c.GROUND - 3 - lift)
            assert ball[2] == pytest.approx(2 + x)
            if not lift:
                contacts += 1
                phase = gait.phase_at(p.cycle, 0 if side > 0 else .5)
                if .01 < phase < gait.stance - .02:
                    nxt = c.limb_geometry(c.Pose(cycle=(i+1)/100, stride=1., fast=fast), side, False)[3]
                    assert nxt[2] < ball[2]
                    assert nxt[1] == pytest.approx(ball[1])
        assert contacts >= 1


def test_bite_clock():
    n = c.MOVE_MS // c.ATTACK_DT
    for i in range(c.WINDUP_MS // c.ATTACK_DT):
        assert c.pose('windup', i, c.WINDUP_MS // c.ATTACK_DT) == c.pose('attack_side', i, n)
    assert c.attack_pose(c.WINDUP_MS).gape == 1.
    assert c.attack_pose(c.WINDUP_MS).strike == 1.
    assert c.attack_pose(c.WINDUP_MS + c.ACTIVE_MS).gape == 0.
    assert c.attack_pose(c.MOVE_MS).strike == 0.
    assert c.pose('notice', 4, 10).alert > .9


def test_runtime_parts(tmp_path):
    c.render(tmp_path)
    book = PartFlipbook.from_published(tmp_path / 'chupacabra_parts.ron')
    assert book.realize == 'parts'
    assert not book.baked_clips
    assert set(book.clips) == {row for row, _, _ in c.ROWS}
    assert book.track_parents['jaw'] == 'head'
    assert book.track_parents['mouth'] == 'head'
    for i in range(7):
        assert book.track_parents[f'spine_{i}'] == 'torso'
    for row, n, ms in c.ROWS:
        assert book.clips[row][0] == pytest.approx(ms / 1000.)
        for i in range(n):
            frame = book.recompose(row, i)
            box = visible_bbox(frame)
            base = c.MIRROR_OF.get(row, row)
            if base == 'death_idle' or (base == 'death' and i == n-1):
                assert box is None
                continue
            assert box and min(box[0], box[1], frame.width-box[2], frame.height-box[3]) >= 2, (row, i, box)
            if row in book.tweens:
                frame = Image.new('RGBA', book.frame_size)
                draws = tween_draws(book, row, i, .5)
                book.draw_frame(frame, row, i, book.feet, draws=draws)
                box = visible_bbox(frame)
                assert box and min(box[0], box[1], frame.width-box[2], frame.height-box[3]) >= 2, (row, i, box, 'midpoint')
                assert not any('alarm' in d.track or 'notice' in d.track for d in draws)
