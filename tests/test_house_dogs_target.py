"""The three house dogs (Honey, Roadie, Bezoar) on the companion dog's rig.

Each has its own drawing and its own leg length, and borrows the companion
dog's clips. Three things must agree on the leg length: the drawing, the
joints of the rig, and how far a clip lowers the body. When they do not, the
paws are in the ground or over it.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.characters import _house_dog

DOGS = sorted(_house_dog.LEG_SCALE)


def _companion() -> dict:
    return json.loads(_house_dog.COMPANION_RIG_PATH.read_text())


@pytest.mark.parametrize("dog", DOGS)
def test_a_house_dog_plays_each_row_of_the_companion_dog(dog: str) -> None:
    rows = [name for name, _frames, _ms in _house_dog.doc(dog).rows()]
    assert rows == list(_companion()["clips"]), "a house dog has the companion dog's rows, in its order"


@pytest.mark.parametrize("dog", DOGS)
def test_the_leg_joints_are_where_the_drawing_has_them(dog: str) -> None:
    scale = _house_dog.LEG_SCALE[dog]
    companion = {part["name"]: part["pivot"] for part in _companion()["parts"]}
    for part in json.loads(_house_dog.rig_path(dog).read_text())["parts"]:
        # Articulated mouths have character-local pivots.
        if dog in _house_dog.JAW_PIVOTS and part["name"] in {"jaw", "tongue"}:
            continue
        if dog in {"dog_bezoar", "dog_roadie"} and part["name"] == "neck":
            assert part["pivot"] == companion["head"]
            continue
        reference = "body" if part["name"] == "neck" else ("head" if part["name"] == "rest_mouth" else part["name"])
        x, y = companion[reference]
        assert part["pivot"] == pytest.approx([x, _house_dog.leg_y(y, scale)], abs=0.01), part["name"]


@pytest.mark.parametrize("dog", [dog for dog in DOGS if dog not in _house_dog.JAW_PIVOTS])
def test_a_bark_shows_one_mouth(dog: str) -> None:
    """Other dogs retain their exclusive mouth swaps."""
    doc = _house_dog.doc(dog)
    for name, frames, _ms in doc.rows():
        for frame in range(frames):
            shown = doc.sample(name, doc.frame_time(name, frame, frames))
            # A channel a clip does not state is at the default of its part.
            rest, bark = shown.get("rest_mouth", 1.0), shown.get("bark_mouth", 0.0)
            parted = shown.get("parted_mouth", 0.0)
            assert sorted((rest, bark, parted)) == [0., 0., 1.], (name, frame, rest, bark, parted)


@pytest.mark.parametrize("dog", sorted(_house_dog.LEFT_SIDE))
def test_a_dog_with_a_left_side_has_a_mirrored_row_for_each_row(dog: str) -> None:
    left = _house_dog.doc(dog, left_side=True)
    assert [name for name, _f, _ms in left.rows()] == [name for name, _f, _ms in _house_dog.doc(dog).rows()]
    assert left.data["frame"]["center_x"] * 2 == left.data["frame"]["width"], "a mirrored row turns about the middle of the frame"


@pytest.mark.parametrize("dog", DOGS)
@pytest.mark.parametrize("row", ["idle", "sit_idle", "petted"])
def test_the_paws_are_on_the_ground(dog: str, row: str) -> None:
    """Standing, sitting and lying down to be petted: the lowest drawn point
    of the dog is at the ground line of its frame, as the companion dog's is."""
    def lowest(doc, frame: int) -> int:
        frames = next(count for name, count, _ms in doc.rows() if name == row)
        alpha = np.asarray(doc.render_frame(row, frame, frames).convert("RGBA"))[..., 3]
        return int(np.nonzero(alpha.max(axis=1) > 40)[0].max())

    from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument

    companion = RigDocument.load(_house_dog.COMPANION_RIG_PATH)
    house = _house_dog.doc(dog)
    for frame in (0, 3):
        assert abs(lowest(house, frame) - lowest(companion, frame)) <= 2, f"{dog} {row} frame {frame}"


@pytest.mark.parametrize("left_side", [False, True])
def test_honey_articulates_one_rigid_jaw(left_side: bool) -> None:
    doc = _house_dog.doc("dog_honey", left_side=left_side)
    parts = {p["name"]: p for p in doc.data["parts"]}
    jaw = parts["jaw"]
    assert jaw["bone"] == "jaw" and jaw["include"] == ["lower-jaw"]
    assert not {"rest_mouth", "parted_mouth", "bark_mouth"} & parts.keys()
    assert "opacity_channel" not in jaw and jaw["z"] < parts["head"]["z"]
    bone = next(b for b in doc.data["bones"] if b["name"] == "jaw")
    assert bone["parent"] == "head"
    dx, dy = [(p-h)*doc.data["svg_source"]["scale"]
              for p, h in zip(jaw["pivot"], parts["head"]["pivot"])]
    assert bone["offset"] == pytest.approx((dx, dy))
    for row, n, _ms in doc.rows():
        for i in range(101):
            t = i / 100.
            world, params = doc.solve(row, t)
            head, lower = world["head"], world["jaw"]
            angle = params["jaw"]
            assert 0 <= angle <= 24.000001
            assert lower.angle - head.angle == pytest.approx(angle, abs=1e-6)
            assert lower.origin == pytest.approx(head.to_world((dx, dy)), abs=1e-6)
            assert params.get("bone.jaw.scale_y", 1.) == 1.
            if row not in {"bark", "happy", "hurt", "petted"}:
                assert angle == 0.
        assert doc.sample(row, 0.)["jaw"] == pytest.approx(0., abs=1e-6)
        assert doc.sample(row, 1.)["jaw"] == pytest.approx(0., abs=1e-6)
    assert doc.sample("bark", .5)["jaw"] == pytest.approx(24.)


@pytest.mark.parametrize("left_side", [False, True])
def test_honey_open_jaw_has_a_real_gap(left_side: bool) -> None:
    doc = _house_dog.doc("dog_honey", left_side=left_side)
    def render(angle):
        solved = doc.solve("idle", 0., channel_overrides={"jaw": angle})
        return np.asarray(doc.render_at("idle", 0., solved=solved, scale=4))
    closed, opened = render(0.), render(24.)
    # The upper muzzle is fixed; a point in the mouth becomes transparent
    # as the solid jaw rotates away, rather than turning into a cavity fill.
    assert ((closed[280:310, 620:650, 3] > 230) & (opened[280:310, 620:650, 3] < 10)).sum() > 10


def test_honey_publishes_a_head_local_jaw(tmp_path) -> None:
    """The published attack/expression tweens preserve the hinge, not just
    the authoring skeleton. No scaled cavity sprites or opacity swaps."""
    import math
    from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
    from ambition_sprite2d_renderer.targets.characters import dog_honey

    dog_honey.render(tmp_path)
    flipbook = PartFlipbook.from_published(tmp_path / "dog_honey_parts.ron")
    assert flipbook.track_parents == {"jaw": "head", "tongue": "jaw"}
    assert not flipbook.baked_clips
    for row in ("bark", "happy", "hurt", "petted"):
        for suffix in ("", "~mirrored"):
            name = row + suffix
            assert name in flipbook.tweens
            for i in range(len(flipbook.clips[name][1])):
                for t in (0., .25, .5, .75):
                    draws = {d.track: d for d in tween_draws(flipbook, name, i, t)}
                    jaw, head = draws["jaw"], draws["head"]
                    c, s = math.cos(head.rotation), math.sin(head.rotation)
                    dx, dy = jaw.at[0]-head.at[0], jaw.at[1]-head.at[1]
                    assert (dx*c+dy*s, -dx*s+dy*c) == pytest.approx(
                        (-12.75 if suffix else 12.75, 4.75), abs=.6)
                    assert abs(jaw.scale[0]) == 1. and jaw.scale[1] == 1.
                    assert jaw.opacity == 1.
                    tongue = draws["tongue"]
                    assert abs(tongue.scale[0]) == 1. and tongue.scale[1] == 1.
                    assert tongue.opacity == 1.
                    c, s = math.cos(jaw.rotation), math.sin(jaw.rotation)
                    dx, dy = tongue.at[0]-jaw.at[0], tongue.at[1]-jaw.at[1]
                    x, y = dx*c+dy*s, -dx*s+dy*c
                    if suffix:
                        x = -x
                    assert x == pytest.approx(7., abs=.6)
                    assert math.sin(tongue.rotation-jaw.rotation) == pytest.approx(0., abs=.02)
                    assert math.cos(tongue.rotation-jaw.rotation) == pytest.approx(1., abs=.02)
                    assert y == pytest.approx(1.75, abs=.6)


@pytest.mark.parametrize("left_side", [False, True])
def test_honey_tongue_rests_in_lower_jaw(left_side):
    doc = _house_dog.doc("dog_honey", left_side=left_side)
    parts = {p["name"]: p for p in doc.data["parts"]}
    assert parts["tongue"]["include"] == ["tongue"]
    assert parts["tongue"]["z"] < parts["head"]["z"]
    bone = next(b for b in doc.data["bones"] if b["name"] == "tongue")
    assert bone["parent"] == "jaw"
    assert bone["offset"] == pytest.approx((7., 1.75))
    for row, _n, _ms in doc.rows():
        for t in (0., .125, .25, .5, .75, 1.):
            world, params = doc.solve(row, t)
            tongue, jaw = world["tongue"], world["jaw"]
            assert tongue.origin == pytest.approx(jaw.to_world((7., 1.75)))
            assert tongue.angle == pytest.approx(jaw.angle)
            assert params.get("bone.tongue.x", 0.) == 0.
            assert params.get("bone.tongue.scale_y", 1.) == 1.
    def pink_count(row, t):
        im = np.asarray(doc.render_at(row, t, scale=4))
        # The tongue's warm pink is unique in the source, not a gap fill.
        rgb = im[..., :3].astype(int)
        return sum(np.sum(np.all(np.abs(rgb - color) < 5, axis=-1) & (im[...,3] > 240))
                   for color in ([217,141,147], [237,179,180]))
    assert pink_count("idle", 0.) == 0
    assert pink_count("bark", 0.) == 0
    assert pink_count("bark", .5) > 40
    assert pink_count("happy", .25) > 5
    assert pink_count("bark", 1.) == 0
