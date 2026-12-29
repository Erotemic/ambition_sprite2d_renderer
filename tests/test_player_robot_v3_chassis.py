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
