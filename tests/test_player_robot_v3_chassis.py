"""Scout's chassis is a rigid box. Each front that a move shows is as wide as the back behind it: a narrower one shows the inside of the back."""
import re
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.targets.characters import player_robot_v3

SVG = Path(player_robot_v3.__file__).parents[2] / "data/characters/player_robot_v3_svg"


def _shape(text, name):
    tag = re.search(rf'<path\b[^>]*\bid="{name}"[^>]*>', text, re.S)
    assert tag, name
    return tag[0]


@pytest.mark.parametrize("name", ("path3280-3", "torso-open-shell", "torso-profile-shell"))
def test_the_front_of_the_chassis_is_not_squeezed(name):
    assert "transform=" not in _shape((SVG / "player-robot-v3.svg").read_text(), name)


@pytest.mark.parametrize("coat", ("ninja", "pirate"))
@pytest.mark.parametrize("piece", ("edge", "fill"))
def test_a_coat_has_the_width_of_the_chassis(coat, piece):
    assert "transform=" not in _shape((SVG / "player-robot-v3-costumes.svg").read_text(), f"{coat}-coat-profile-{piece}")


def test_each_arm_stays_in_its_socket():
    """In every row of the three-quarter view: a strike once slid the shoulders along the chest, up to 10 units off."""
    import math

    doc = player_robot_v3.load_doc()

    def socket(row, t, bone):
        world, _ = doc.solve(row, t)
        chest = world["torso"]
        a = math.radians(chest.angle)
        x, y = (world[bone].origin[k] - chest.origin[k] for k in (0, 1))
        return x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)

    for bone in ("near_arm_u", "far_arm_u"):
        rest = socket("idle", 0.0, bone)
        for row, count, _ in player_robot_v3.ROWS:
            if row in doc.clips:
                for i in range(count):
                    assert math.dist(socket(row, doc.frame_time(row, i, count), bone), rest) < 2.0, (row, i, bone)
