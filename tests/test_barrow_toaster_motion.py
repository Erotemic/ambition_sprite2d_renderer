"""Physical attachment and gait regressions for the chiral toaster rig."""

import pytest

from ambition_sprite2d_renderer.targets.characters import barrow_minions as toaster
from ambition_sprite2d_renderer.targets.characters._part_scene import PartScene


@pytest.fixture
def tracks(monkeypatch):
    # Inspect actual part placements (including clamping by the shared IK),
    # not just the intended goals, without rendering the full sprite sheet.
    monkeypatch.setattr(PartScene, 'finish', lambda self, **kwargs: self.ops)
    counts = {row: count for row, count, _ in toaster.ROWS}

    def get(row, index):
        ops = toaster._render_frame(row, index, counts[row])
        return {name: (at[0]/PartScene.s, at[1]/PartScene.s)
                for name, _im, _pivot, at, _deg, _sy in ops}

    return get, counts


def test_turnaround_keeps_occupied_slot_and_mirrored_anchor(tracks):
    get, counts = tracks
    n = counts['turnaround']
    for row, yaws in [('turnaround', toaster.TURN_YAWS),
                      ('turnaround~mirrored', toaster.TURN_YAWS[::-1])]:
        mirrored = row in toaster.MIRROR_OF
        center = toaster.FRAME_SIZE[0]-toaster.CENTER_X if mirrored else toaster.CENTER_X
        for i, yaw in enumerate(yaws):
            t = get(row, i)
            assert t['case'][0] == pytest.approx(center, abs=1/3)
            x, y = toaster._turn_projection(yaw)(*toaster.OCCUPIED_SLOT)
            root = tuple(a-b for a,b in zip(t['spirit_body'],t['case']))
            assert root == pytest.approx((x,y), abs=1/3)
            # From the front it remains on the left; across the turn the
            # same slot goes from the far half of the lid to the near half.
            empty = toaster._turn_projection(yaw)(toaster.OCCUPIED_SLOT[0],
                                                     -toaster.OCCUPIED_SLOT[1],
                                                     toaster.LID_Y)
            if yaw == 90:
                assert root[0] < empty[0]-5
            elif yaw < 90:
                assert root[1] > empty[1]+1
            else:
                assert root[1] < empty[1]-1
        assert n == len(yaws)


def test_turn_endpoints_match_the_actual_idle_facing(tracks):
    get, counts = tracks

    def relative(t):
        cx, cy = t['case']
        return {k: (x-cx,y-cy) for k,(x,y) in t.items()}

    for row, previous, after in [('turnaround', 'idle~mirrored', 'idle'),
                                  ('turnaround~mirrored', 'idle', 'idle~mirrored')]:
        for idx, idle in [(0,previous),(counts[row]-1,after)]:
            a, b = relative(get(row,idx)), relative(get(idle,0))
            assert a.keys() == b.keys()
            for name in a:
                assert a[name] == pytest.approx(b[name],abs=1/3), name


@pytest.mark.parametrize('row', ['walk','run','walk~mirrored','run~mirrored'])
def test_actual_ik_feet_sweep_backward_in_stance_and_forward_in_swing(tracks,row):
    get, counts = tracks
    direction = -1 if row in toaster.MIRROR_OF else 1
    n = counts[row]
    # Include fractional frames and the loop seam, not just keyframes.
    ts = [get(row,i*n/24) for i in range(49)]
    for label, index in [('near_rear',0),('far_fore',0),
                         ('near_fore',1),('far_rear',1)]:
        start = index*12
        feet = [t[label+'_foot'] for t in ts[start:start+25]]
        stance, swing = feet[:13], feet[12:]
        assert all(direction*(b[0]-a[0]) < 0 for a,b in zip(stance,stance[1:]))
        assert max(y for _,y in stance)-min(y for _,y in stance) <= 1/3+1e-6
        assert all(direction*(b[0]-a[0]) >= -1/3-1e-6 for a,b in zip(swing,swing[1:]))
        assert min(y for _,y in swing) < stance[0][1]-6
        assert feet[0] == pytest.approx(feet[-1],abs=1/3)
