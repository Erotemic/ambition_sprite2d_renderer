"""Mallory's new drawing: she is whole under her coat, each part fits, and she keeps the moves of her old rig."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.targets.characters import mallory_v2
from ambition_sprite2d_renderer.targets.characters._alice_v3.parts import picture
from ambition_sprite2d_renderer.targets.characters._cast import cloth
from ambition_sprite2d_renderer.targets.characters._cast.rig import Pose
from ambition_sprite2d_renderer.targets.characters._mallory_v2 import drawing, parts

ACTOR = mallory_v2.actor()
CLIPS = ACTOR.motion.data["clips"]


@pytest.mark.parametrize("view", ["front", "quarter", "side", "back"])
def test_she_is_whole_without_her_coat(view):
    names = {p.track for p in parts.figure(replace(mallory_v2.look("calm"), coat=False), view)[0]}
    assert {"chest", "hips", "head", "near_upper", "far_upper", "near_thigh", "far_thigh"} <= names and not names & {"lining", "near_skirt", "near_chest", "coat_chest"}


@pytest.mark.parametrize("row", sorted(CLIPS))
def test_every_part_fits_in_its_reach(row):
    count = CLIPS[row]["frames"]
    for i in range(count):
        for q in ACTOR.posed(row, ACTOR.time(row, i, count))[0]: picture(q.svg, tuple(q.reach), .12)


@pytest.mark.parametrize("row", ["roll_forward", "roll_back", "tech_roll"])
def test_a_roll_stays_on_the_floor(row):
    for k in range(11):
        pose, view, _ = ACTOR.motion.at(row, k / 10); v = parts.Placed(drawing.Mallory(), "side", pose)
        assert abs(max([v.move(p)[1] + r for p, r in mallory_v2.THICK.items()] + [J["knee"][1] + 28 for J in v.legs] + [v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)]) - 696) < 2


def test_an_edge_of_the_coat_stays_a_smooth_line():
    """A corner of an outline is exactly at its own height. It must still be on its own side of the cloth."""
    v = parts.Placed(drawing.Mallory(), "side", Pose(scarf=40)); h = cloth.Hanging(v, v.waist, 40); q = drawing.SKIRT["side"][0]; bend = h.bend(q, h.near); x = [bend(p)[0] for p in q[:5]]
    steps = [b - a for a, b in zip(x, x[1:])]; assert all(s <= 4 for s in steps), x
