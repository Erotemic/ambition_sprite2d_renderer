"""Characters that share pictures and movements come back exactly."""
import pytest
from PIL import Image

from ambition_sprite2d_renderer import wardrobes
from ambition_sprite2d_renderer.authoring.part_flipbook import PartDraw, PartFlipbook, PartRaster
from ambition_sprite2d_renderer.authoring.part_wardrobe import joined, share


def _raster(name, color, size=(4, 6)):
    return PartRaster(name, Image.new("RGBA", size, color), (1.0, 2.0))


def _person(name, x, shirt, tint, *, step=1.0, face="#aa0000"):
    """Two frames of a torso, a leg and a face. ``x``: where the frame has its feet."""
    parts = [_raster("shirt", shirt), _raster("leg", "#cccccc"), _raster("face", face, (2, 2))]
    frames = [[PartDraw(1, (x + i * step, -2.0), 0.1 * i, track="leg"),
               PartDraw(0, (x, -8.0), track="torso", tint=tint),
               PartDraw(2, (x, -12.0 - i), track="face")] for i in range(2)]
    if name == "b":
        frames[1] = [frames[1][1], frames[1][0], frames[1][2]]
    return PartFlipbook(name, (20, 20), (10.0, 20.0), parts, {"walk": (0.1, frames)})


def test_each_character_comes_back_exactly_and_shared_art_is_stored_once(tmp_path):
    people = {"a": _person("a", 0.5, "#dddddd", (1.0, 0.0, 0.0)), "b": _person("b", 0.0, "#dddddd", (0.0, 0.5, 1.0), face="#00aa00")}
    shared, worn = share("wardrobe_x", people)
    assert sorted(part.name for part in shared.parts) == ["face", "leg", "shirt"]
    assert [len(worn[name].parts) for name in "ab"].count(0) == 1, "one face is private, and the other is the picture of the movement"
    assert sum(table.draw_count() for table in worn.values()) == 0, "all the movements are shared"
    shared.write(tmp_path)
    base = PartFlipbook.from_published(tmp_path / "wardrobe_x_parts.ron")
    for name, table in worn.items():
        table.write(tmp_path)
        whole = joined(PartFlipbook.from_published(tmp_path / f"{name}_parts.ron"), base)
        for index in range(2):
            assert whole.recompose("walk", index).tobytes() == people[name].recompose("walk", index).tobytes()
            assert [d.track for d in whole.clips["walk"][1][index]] == [d.track for d in people[name].clips["walk"][1][index]]


def test_a_movement_that_differs_stays_with_its_character():
    people = {"a": _person("a", 0.0, "#dddddd", (1.0, 1.0, 1.0)), "b": _person("b", 0.0, "#dddddd", (1.0, 1.0, 1.0), step=2.0)}
    _shared, worn = share("wardrobe_x", people)
    for table in worn.values():
        assert {draw.track for frame in table.clips["walk"][1] for draw in frame} == {"leg"}


def test_a_resident_file_names_its_wardrobe_in_its_game_section(tmp_path):
    (tmp_path / "clerk.chargen.yaml").write_text("name: x\nnote:\n  wardrobe: no\ngame:\n  character_id: npc_x\n  wardrobe: average_male\n")
    (tmp_path / "other.chargen.yaml").write_text("name: y\ngame:\n  character_id: npc_y\n")
    assert wardrobes.members(tmp_path) == {"average_male": ["clerk"]}


@pytest.mark.parametrize(("logical", "member"), [("sprites/full/clerk_parts.ron", True), ("sprites/full/clerk_parts_1.png", True),
                                                  ("sprites/full/clerk_spritesheet.ron", False), ("sprites/full/old_clerk_parts.ron", False)])
def test_only_the_part_table_and_its_pages_are_kept_for_the_wardrobe_stage(logical, member):
    assert wardrobes.is_member_table(logical, "clerk") is member
