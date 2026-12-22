"""Eternal Cosmic Mary-O: her sheet says what the game reads from it."""

from __future__ import annotations

from ambition_sprite2d_renderer.registry import discover_all_targets
from ambition_sprite2d_renderer.targets.characters import _mary_o_v2_model as model
from ambition_sprite2d_renderer.targets.characters import mary_o_v2_cosmic as cosmic
from ambition_sprite2d_renderer.targets.characters._mary_o_v2_cosmic_art import frame


def test_the_target_is_discoverable() -> None:
    assert cosmic.TARGET in discover_all_targets().targets


def test_her_body_is_the_body_of_her_grown_forms_in_their_pixels() -> None:
    """Her sheet is published at the scale of her other sheets, so her body
    box is the box of her grown forms, pixel for pixel."""
    fire = model.form_collision_box(model.FIRE_FORM)
    box = cosmic.STAGE.body_box_px()
    assert (box["w"], box["h"]) == (fire["w"], fire["h"])
    feet_x, feet_y = cosmic.STAGE.feet_px
    assert box["y"] + box["h"] == feet_y
    assert abs(box["x"] + box["w"] / 2.0 - feet_x) <= 0.5


def test_the_transformation_is_one_row_as_long_as_the_game_holds_her() -> None:
    rows = {name: (frames, ms) for name, frames, ms in cosmic.ROWS}
    assert rows["transform"] == (cosmic.TRANSFORM_FRAMES, cosmic.TRANSFORM_FRAME_MS)
    assert len(cosmic.transformation()) == cosmic.TRANSFORM_FRAMES


def test_each_frame_is_in_its_stage() -> None:
    """A wing or a star that goes out of the stage is cut at its edge. The
    transformation is the exception: its column of light is the height of the
    frame, and the star comes down from over it. Her way out of the form is
    the same, the other way."""
    stage = cosmic.STAGE
    for name, frames, _ms in cosmic.ROWS:
        if name.startswith(("transform", "shrink")):
            continue
        for index in range(frames):
            box = frame(stage, cosmic.look_for(name, index)).getbbox()
            assert box is not None, (name, index)
            width, height = stage.frame_px
            assert box[0] > 0 and box[1] > 0 and box[2] < width and box[3] < height, (name, index, box)


def test_the_last_frame_of_the_transformation_is_her_idle() -> None:
    """The transformation ends on the frame her idle starts on, so the game
    goes from one to the other with no jump."""
    stage = cosmic.STAGE
    last = frame(stage, cosmic.transformation()[-1])
    idle = frame(stage, cosmic.look_for("idle", 0))
    assert last.tobytes() == idle.tobytes()


def test_a_frame_of_parts_is_its_layers_and_her_body_is_one_of_them() -> None:
    """The game draws a barrier about her body and not about her wings. It
    reads her body by the names of its layers, so they are there, each frame
    that is of parts, and her wings are layers of their own."""
    from ambition_sprite2d_renderer.targets.characters._mary_o_v2_cosmic_art import (
        BODY_TRACKS,
        figure_layers,
        is_of_parts,
    )

    look = cosmic.look_for("idle", 0)
    assert is_of_parts(look)
    names = [name for name, image in figure_layers(cosmic.STAGE, look)[0] if image.getbbox()]
    assert set(BODY_TRACKS) <= set(names)
    assert {"far_wing", "near_wing", "hair"} <= set(names) - set(BODY_TRACKS)
    # Her wings are behind her figure.
    assert names.index("near_wing") < names.index("body")


def test_the_transformation_is_not_of_parts_where_light_is_on_the_whole_figure() -> None:
    """Light on the whole figure and a turn of it are in no part, so those
    frames stay the sheet's (`_publish_parts` leaves the row out)."""
    from ambition_sprite2d_renderer.targets.characters._mary_o_v2_cosmic_art import is_of_parts

    assert any(not is_of_parts(look) for look in cosmic.transformation())


def test_each_base_form_has_an_entry_and_a_return_to_its_own_body() -> None:
    from ambition_sprite2d_renderer.targets.characters import _mary_o_v2_model as model

    rows = {name: (frames, ms) for name, frames, ms in cosmic.ROWS}
    final_pictures = []
    for form, entry, leave in (
        (model.SHORT_FORM, "transform_small", "shrink_small"),
        (model.CLASSIC_TALL_FORM, "transform_tall", "shrink_tall"),
        (model.FIRE_FORM, "transform", "shrink"),
    ):
        enters, leaves = cosmic.transformation(form), cosmic.detransformation(form)
        assert rows[entry][0] == len(enters)
        assert rows[leave][0] == len(leaves)
        assert not enters[0].cosmic and enters[0].base_form == form
        assert frame(cosmic.STAGE, enters[-1]).tobytes() == frame(cosmic.STAGE, cosmic.look_for("idle", 0)).tobytes()
        assert leaves[0].cosmic and leaves[0].wing == 1.0
        assert not leaves[-1].cosmic and leaves[-1].base_form == form
        assert leaves[-1].light == 0.0 and leaves[-1].crown is None
        final_pictures.append(frame(cosmic.STAGE, leaves[-1]).tobytes())
    assert len(set(final_pictures)) == 3


def test_her_smash_skins_draw_every_row_of_the_tall_fighter() -> None:
    """A skin draws each move of the fighter that wears it: a row it lacks
    is a move with no picture."""
    assert {cosmic.FIGHTER_TARGET, model.FIRE_FIGHTER_FORM.target_name} <= set(discover_all_targets().targets)
    assert cosmic.FIGHTER_ROWS == model.TALL_FORM.rows
    assert model.FIRE_FIGHTER_FORM.rows == model.TALL_FORM.rows


def test_her_fighter_skin_lies_down_when_the_pose_turns_her() -> None:
    """The fighter's poses turn her body (`Pose.body_angle`): her skin's body
    is the rig's, which draws the turn, where the procedural one stood."""
    import dataclasses

    from ambition_sprite2d_renderer.targets.characters._mary_o_v2_cosmic_art import figure_layers

    look = dataclasses.replace(cosmic.look_for("prone", 0), rigged=True)
    body = dict(figure_layers(cosmic.STAGE, look)[0])["body"].getbbox()
    width, height = body[2] - body[0], body[3] - body[1]
    assert width > height, f"her prone body is {width} wide and {height} tall"


def test_her_fighter_skins_wear_the_tall_fighters_body_in_every_row() -> None:
    """The game fits a skin to its fighter row by row, body onto body. Her
    skins' bodies are the tall fighter's, so each fits one to one: with a
    standing box in its crouch her cosmic skin was drawn at half her size."""
    from ambition_sprite2d_renderer.targets.characters import mary_o_v2

    tall = mary_o_v2._tall_fighter_bodies()
    cosmic_bodies = cosmic.fighter_hurtboxes()
    assert set(cosmic_bodies) == {name for name, _frames, _ms in model.TALL_FORM.rows}
    standing = cosmic.STAGE.body_box_px()
    idle = cosmic_bodies["idle"]["parts"][0]
    assert {k: idle[k] for k in ("x", "y", "w", "h")} == standing
    for row, body in cosmic_bodies.items():
        box, own = body["parts"][0], tall[row]["parts"][0]
        assert (box["w"], box["h"]) == (own["w"], own["h"]), row
        assert box["y"] + box["h"] == standing["y"] + standing["h"], row
    crouch = cosmic_bodies["crouch"]["parts"][0]
    assert abs(crouch["h"] - standing["h"] / 2) <= 4, crouch
