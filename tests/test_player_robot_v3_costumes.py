"""Scout's costumes are parts on his own rig, drawn whole in each view."""
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.targets.characters import player_robot_v3 as scout
from ambition_sprite2d_renderer.targets.characters import player_robot_v3_costumes as costumes

VIEWS = ("load_doc", "load_front_doc", "load_back_doc", "load_pure_side_doc")


@pytest.mark.parametrize("name", costumes.COSTUMES)
def test_a_costume_adds_whole_parts_to_every_view(name):
    for view in VIEWS:
        plain = getattr(scout, view)()
        with scout.wearing(costumes.dresser(name)):
            dressed = getattr(scout, view)()
        added = [part for part in dressed.parts if part["name"].startswith("costume_")]
        assert added, f"{view} shows no {name}"
        assert len(dressed.parts) == len(plain.parts) + len(added)
        # The canvas has room for each piece: none is cut off at its edge.
        x, y, width, height = (float(v) for v in ET.parse(dressed._svg_path()).getroot().get("viewBox").split())
        scale, origin = dressed.svg_source["scale"], dressed.svg_source["origin"]
        for part in added:
            image, pivot = dressed.sprite_image(part, 4.0)
            left = origin[0] + part["pivot"][0] - pivot[0] / (scale * 4)
            top = origin[1] + part["pivot"][1] - pivot[1] / (scale * 4)
            right, bottom = left + image.width / (scale * 4), top + image.height / (scale * 4)
            assert x + 1 < left and right < x + width - 1 and y + 1 < top and bottom < y + height - 1, part["name"]
    assert scout.load_doc() is scout.load_doc(), "the robot is undressed again"
    assert not any(part["name"].startswith("costume_") for part in scout.load_doc().parts)


@pytest.mark.parametrize("name", sorted(costumes.COSTUMES))
def test_a_costume_stays_in_the_frame_in_the_widest_poses(name):
    """Upside down and on his side, a hat is the piece nearest the edge. Art
    that crosses the edge is cut, and the part flipbook refuses the sheet."""
    counts = {row: count for row, count, _ms in scout.ROWS}
    with scout.wearing(costumes.dresser(name)):
        for row, index in (("shield_break_launch", 6), ("shield_break_fall", 6), ("ledge_roll", 4)):
            alpha = scout.render_frame(row, index, counts[row]).getchannel("A")
            left, top, right, bottom = alpha.getbbox()
            assert left > 0 and top > 0 and right < alpha.width and bottom < alpha.height, (row, index)
