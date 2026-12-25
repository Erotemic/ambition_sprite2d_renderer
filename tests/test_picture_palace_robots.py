"""T-71 and the two forms of Drew: the frames fit, each row moves, and the names are correct."""
import pytest
from PIL import Image, ImageChops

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


@pytest.mark.parametrize('robot', ROBOTS, ids=lambda r: r.target)
def test_a_turn_goes_through_the_front_view(robot):
    """The middle of a turn is the front view, and it is not a profile."""
    n = len(rig.TURN_YAWS)
    middle = rig._render_frame(robot, 'turnaround', n//2, n)
    assert not ImageChops.difference(middle, rig.view_frame(robot, yaw=0)).getbbox()
    assert ImageChops.difference(middle, rig.view_frame(robot, yaw=42)).getbbox()
    for row in ('idle_front', 'talk_front'):
        for i in range(8):
            x0, y0, x1, y1 = rig.view_frame(robot, row, i, 8).getbbox()
            assert 0 < x0 < x1 < rig.FRAME_SIZE[0] and 0 < y0 < y1 < rig.FRAME_SIZE[1]
    assert robot.metadata['visual']['portrait']['animation'] == 'idle_front'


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


@pytest.mark.parametrize('robot', ROBOTS, ids=lambda r: r.target)
def test_the_portrait_is_the_face_from_the_front(robot, tmp_path):
    """The head is in the picture, and the picture is not empty."""
    rig.targets(robot)[robot.target]['render_portraits'](tmp_path)
    with Image.open(tmp_path/f'{robot.target}_portraits.png') as sheet:
        alpha = sheet.convert('RGBA').getchannel('A').crop((0, 0, 256, 320))
    assert alpha.getpixel((128, 100)) == 255
    assert alpha.getpixel((4, 4)) == 0 and alpha.getpixel((251, 4)) == 0
