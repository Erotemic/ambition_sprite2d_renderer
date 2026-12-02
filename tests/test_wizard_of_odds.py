"""Check the staff attachment through the held and stowed poses."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.targets.characters import wizard_of_odds as wizard


def _draws(row, i, n):
    with recorded_paint(paint=False) as record:
        frame = wizard._render_frame(row, i, n)
    return {draw.name: draw for draw in record.ops_for(frame)}


@pytest.mark.parametrize('row', ['idle', 'walk', 'cast', 'attack_side', 'charge'])
def test_held_staff_tracks_hand_and_die(row):
    count = next(n for name, n, _ in wizard.ROWS if name == row)
    for i in range(count):
        draws = _draws(row, i, count)
        staff, die, hand = (draws[key] for key in ('staff', 'staff_die', 'near_hand'))
        assert staff.parent == 'near_hand'
        assert die.parent == 'staff'
        assert math.dist(staff.world, hand.world) == pytest.approx(3.5, abs=1./wizard.K.scale + .2)
        assert math.dist(staff.world, die.world) == pytest.approx(wizard.STAFF_TIP, abs=1./wizard.K.scale + .2)


@pytest.mark.parametrize('row,parent', [('front', 'front_r_hand'), ('jump', 'torso'), ('death', None)])
def test_staff_mount_for_other_poses(row, parent):
    count = next(n for name, n, _ in wizard.ROWS if name == row)
    for i in range(count):
        draws = _draws(row, i, count)
        assert draws['staff'].parent == parent
        assert draws['staff_die'].parent == 'staff'
