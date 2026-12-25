"""T-71 and the two forms of Drew: the frames fit, each row moves, and the names are correct."""
import pytest
from PIL import ImageChops

from ambition_sprite2d_renderer.targets.characters import _picture_palace_robots as rig
from ambition_sprite2d_renderer.targets.characters import art_drew_disguised, art_ndr115, art_t71

ROBOTS = [art_t71.ROBOT, art_ndr115.ROBOT, art_drew_disguised.ROBOT]


@pytest.mark.parametrize('robot', ROBOTS, ids=lambda r: r.target)
def test_each_row_moves_inside_the_frame(robot):
    idle = rig.view_frame(robot)
    counts = {row: n for row, n, _ in rig.BASE_ROWS}
    for row, i in (('idle', 0), ('walk', 3), ('talk', 3), ('interact', 6), ('attack_side', 5), ('hit', 2), ('death', 7)):
        for yaw in (-42, 42):
            x0, y0, x1, y1 = rig.view_frame(robot, row, i, counts[row], yaw).getbbox()
            assert 0 < x0 < x1 < rig.FRAME_SIZE[0] and 0 < y0 < y1 < rig.FRAME_SIZE[1]
        if row != 'idle':
            assert ImageChops.difference(idle, rig.view_frame(robot, row, i, counts[row])).getbbox()


def test_the_turn_goes_narrow_and_then_shows_the_other_side():
    for robot in ROBOTS:
        side, front = (rig.view_frame(robot, yaw=yaw).getbbox() for yaw in (42, 0))
        assert front[2]-front[0] < side[2]-side[0]


def test_the_android_is_called_drew():
    data = art_ndr115.TARGETS['art_ndr115']['actor_metadata']
    assert data['actor'] == {'character_id': 'npc_art_ndr115', 'display_name': 'Drew'}
    assert art_t71.ACTOR_METADATA['actor']['display_name'] == 'T-71'


@pytest.mark.parametrize('robot', ROBOTS, ids=lambda r: r.target)
def test_each_robot_can_defend_itself(robot):
    """The strike goes past the standing body, toward the attacker."""
    stand = rig.view_frame(robot).getbbox()
    contact = rig.view_frame(robot, 'attack_side', 5, 12).getbbox()
    assert contact[2] > stand[2]
    binding = robot.metadata['animation_bindings']['action.melee.primary']
    assert binding['animation'] == 'attack_side' and len(binding['events']) == 2
