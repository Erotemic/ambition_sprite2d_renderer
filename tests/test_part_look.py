"""A look publishes the parts it changes, and joins with its base table."""
import json
from dataclasses import replace
from pathlib import Path

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring import rigdoc
from ambition_sprite2d_renderer.authoring.part_flipbook import LookOver, PartDraw, PartFlipbook, PartRaster
from ambition_sprite2d_renderer.authoring.part_look import _anchors, changed_parts, joined
from ambition_sprite2d_renderer.publication_worker import part_look_base
from ambition_sprite2d_renderer.quality import VARIANTS, build_parts_variant


def _book(target, parts, frames, **fields):
    rasters = [PartRaster(name, Image.new("RGBA", (8, 8), colour), (4., 4.)) for name, colour in parts]
    clips = {"idle": (0.1, [[PartDraw(part, at, 0., (1., 1.), track) for part, at, track in frame] for frame in frames])}
    return PartFlipbook(target=target, frame_size=(32, 32), feet=(16., 32.), parts=rasters, clips=clips,
                        placement="continuous", **fields)


def _pair():
    base = _book("bird", [("body", "red"), ("crest", "gold")],
                 [[(0, (0., -8.), "body"), (0, (0., -8.), "body~mirror"), (1, (0., -20.), "crest"), (0, (6., -8.), "hand")]])
    look = _book("bird_hooded", [("hood", "purple")], [[(0, (0., -18.), "nape"), (0, (0., -20.), "hood")]],
                 over=LookOver("bird", ["crest"], {"idle": [[None, "body~mirror"]]}))
    return base, look


def _rig(directory, *parts, clips=None):
    """A rig whose parts are ``(name, z, colour)``."""
    directory.mkdir()
    shapes = "".join(f'<rect id="{name}-0" width="4" height="4" fill="{colour}"/>' for name, _z, colour in parts)
    (directory / "bird.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg">{shapes}</svg>')
    doc = {"frame": {"width": 32}, "bones": {}, "clips": clips or {"idle": {}}, "svg_source": {"path": "bird.svg"},
           "parts": [{"name": name, "bone": "head", "z": z, "include": [f"{name}-0"], "svg_source_order": at}
                     for at, (name, z, _colour) in enumerate(parts)]}
    path = directory / "bird_side.rig.json"
    path.write_text(json.dumps(doc))
    return {"side": path}


def test_a_look_changes_parts_with_other_art_and_ignores_a_shifted_order(tmp_path):
    base = _rig(tmp_path / "base", ("body", 1, "red"), ("crest", 2, "gold"), ("visor", 3, "black"), ("hand", 4, "red"))
    look = _rig(tmp_path / "look", ("body", 1, "red"), ("visor", 2, "white"), ("hood", 3, "purple"), ("hand", 3.5, "red"))
    assert changed_parts(base, look) == ({"visor", "hood"}, {"visor", "crest"})
    moving = _rig(tmp_path / "moving", ("body", 1, "red"), clips={"walk": {}})
    with pytest.raises(ValueError, match="different clips"):
        changed_parts(base, moving)


def test_an_added_part_is_placed_after_the_last_track_of_the_part_before_it():
    order = ("nape", "body", "crest", "hood", "hand")
    drawn = {"body": "body~mirror", "hand": "hand"}
    assert _anchors(order, {"nape", "hood"}, drawn) == {"nape": None, "hood": "body~mirror"}


def test_a_published_look_joins_with_its_base(tmp_path):
    base, look = _pair()
    base.write(tmp_path)
    table = look.write(tmp_path)["ron"]
    assert part_look_base(table) == "bird"
    assert part_look_base(tmp_path / "bird_parts.ron") is None
    whole = joined(PartFlipbook.from_published(table), PartFlipbook.from_published(tmp_path / "bird_parts.ron"))
    (frame,) = whole.clips["idle"][1]
    assert [draw.track for draw in frame] == ["nape", "body", "body~mirror", "hood", "hand"]
    assert [whole.parts[draw.part].name for draw in frame] == ["hood", "body", "body", "hood", "body"]


def test_a_look_does_not_join_with_a_base_that_lost_its_anchor():
    base, look = _pair()
    lost = replace(base, clips={"idle": (0.1, [[draw for draw in base.clips["idle"][1][0] if draw.track != "body~mirror"]])})
    with pytest.raises(ValueError, match="does not draw"):
        joined(look, lost)


def test_a_quality_tier_of_a_look_keeps_its_base_and_no_draws(tmp_path):
    _base, look = _pair()
    table = look.write(tmp_path)["ron"]
    (tmp_path / "bird_hooded_spritesheet.ron").write_text('[(target: "bird_hooded", image: "x.png", frame_width: 32, frame_height: 32, rows: [])]')
    tier = tmp_path / "tier" / table.name
    build_parts_variant(table, tier, VARIANTS[0])
    small = PartFlipbook.from_published(tier)
    assert (small.over.base, small.over.without, small.over.after, small.clips) == ("bird", ["crest"], {}, {})
    assert len(small.parts) == 1


def test_a_part_selection_paints_only_its_parts_and_reports_the_whole_order():
    template = Path(__file__).resolve().parent.parent / "ambition_sprite2d_renderer/data/rig_templates/player_robot_fable.rig.json"
    doc = rigdoc.RigDocument.load(template)
    whole = doc.render_at("idle", 0.0)
    names = [part["name"] for part in rigdoc.visible_parts(doc.parts, doc.features)]

    def painted(selected, **options):
        selection = rigdoc.PartSelection(frozenset(selected))
        token = rigdoc.part_selection.set(selection)
        try:
            return doc.render_at("idle", 0.0, **options), selection.order
        finally:
            rigdoc.part_selection.reset(token)

    nothing, order = painted(())
    assert nothing.getbbox() is None
    assert sorted(order) == sorted(names)
    assert painted(names)[0].tobytes() == whole.tobytes()
    # A measurement of the figure is of the whole figure.
    assert painted((), raster_input=True)[0].tobytes() == doc.render_at("idle", 0.0, raster_input=True).tobytes()
