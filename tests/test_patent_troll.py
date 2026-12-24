"""The Patent Troll is the bridge troll's rig with an outfit and two held things."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import rotate_point
from ambition_sprite2d_renderer.targets.characters import patent_troll as P, troll as T


def names(row, i, n, **kw):
    return {op.name: op for op in T.scene(row, i, n, dress=P.DRESS, **kw).ops}


@pytest.mark.parametrize('row,count', [(row, n) for row, n, _ in P.BASE_ROWS if row not in ('turnaround', 'death', 'death_idle')])
def test_he_holds_the_stamp_and_the_case_above_the_floor(row, count):
    for i in range(count):
        c = T.scene(row, i, count, dress=P.DRESS)
        draws = {op.name: op for op in c.ops}
        stamp, hand = draws['stamp'], draws['near_arm_hand']
        # The stamp continues the hand that is over its knob.
        assert stamp.degrees == pytest.approx(hand.degrees)
        assert math.dist(stamp.at, hand.at)/c.s < 34.
        low = stamp.at[1]/c.s+max(rotate_point(p, stamp.degrees)[1] for p in P.STAMP_BLOCK)
        assert low <= P.GROUND+1.
        assert draws['case'].at[1]/c.s+35. <= P.GROUND+1.


def test_the_stamp_reaches_the_floor_at_the_slam():
    for i in P.SLAM_CONTACT:
        c = T.scene('slam', i, 16, dress=P.DRESS)
        assert 'mark' in {op.name for op in c.ops}
    box = P.stamp_hitbox('slam', P.SLAM_CONTACT)['poly']
    assert max(y for _, y in box) == pytest.approx(P.GROUND, abs=6.)


def test_the_patents_spill_when_he_falls():
    assert not any(name.startswith('sheet_') for name in names('death', 0, 14))
    end = names('death', 13, 14)
    assert sum(name.startswith('sheet_') for name in end) == 8
    # The rig of the bridge troll did not change.
    assert 'stamp' not in {op.name for op in T.scene('slam', 9, 16).ops}


def test_both_sides_draw_in_the_frame():
    for row, count, _ in P.ROWS:
        for i in {0, count//2, count-1}:
            box = P.render_frame(row, i, count).getchannel('A').getbbox()
            assert box[0] > 0 and box[1] > 0 and box[2] < P.FRAME_SIZE[0] and box[3] < P.FRAME_SIZE[1], (row, i)
