"""Alice v3: her rows, her layer order, her feet and her grip."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import alice_v2, alice_v3
from ambition_sprite2d_renderer.targets.characters._alice_v2_contacts import CONTACT_CUES
from ambition_sprite2d_renderer.targets.characters._alice_v3 import body, motion, moves, parts

TIMES = [i / 12 for i in range(13)]


def placed(row, t):
    pose, view = motion.pose_at(row, t)
    return body.Placed(motion.look_at(row, t), view, pose)


def test_she_publishes_every_row_of_v2():
    sheet = alice_v3.AliceSheet()
    assert [r[0] for r in sheet.rows()] == [*alice_v2.ROWS, *motion.CHAIRS]
    assert all(motion.pose_at(row, 0.5) for row in sheet.doc.clips)


@pytest.mark.parametrize("row", list(alice_v3.AliceDocument().clips))
def test_her_far_arm_is_behind_her_and_her_near_arm_is_in_front(row):
    for t in (0.0, 0.35, 0.7):
        pose, view = motion.pose_at(row, t)
        order = [p.track for p in parts.figure(motion.look_at(row, t), view, pose)[0]]
        assert len(order) == len(set(order))
        assert order.index("far_sleeve") < order.index("trunk_behind") < order.index("trunk")
        if view != "back":
            assert order.index("near_cuff") > max(order.index("head"), order.index("trunk"))


@pytest.mark.parametrize("row", list(moves.MOVES))
def test_a_staff_move_keeps_both_grips_and_a_quarter_of_the_pole_behind_her_hand(row):
    for t in TIMES:
        v = placed(row, t)
        assert v.pole_at[2] >= 0.28 * body.POLE - 1e-6
        if v.pose.far_grip is not None:
            arm = v.arms[1]
            fist = body.far_along(arm["wrist"], body.way(arm["elbow"], arm["wrist"]), 17)
            assert math.dist(fist, v.far_grip_at) < 1.0


@pytest.mark.parametrize("row", list(moves.MOVES))
def test_a_standing_foot_is_on_the_floor(row):
    for t in TIMES:
        v = placed(row, t)
        for leg, rest, foot in zip(v.legs, v.rest_legs, v.pose.stance or ()):
            if foot[2]:
                continue
            a, r = rest["ankle"], math.radians(leg["pitch"])
            sole = max(body.turn((rest[k][0] - a[0], v.s.floor - a[1]), (0, 0), r)[1] for k in ("heel", "toe")) + leg["ankle"][1]
            assert abs(sole - v.s.floor) < 1.0


def test_each_contact_has_the_shape_of_her_staff():
    hits = alice_v2.attack_hitboxes(alice_v3.AliceSheet())
    assert set(hits) == set(CONTACT_CUES)
    reach = lambda row: hits[row]["bbox"]["x"] + hits[row]["bbox"]["w"]
    assert reach("attack_side") > reach("jab")
    for row, box in hits.items():
        if row not in ("air_back", "smash_down", "hash_collision"):
            shape = box["bbox"]
            assert shape["x"] + shape["w"] / 2 > alice_v3.FRAME_CX * alice_v3.RENDER_SCALE, row
    # The back air strikes behind her, with the butt of the pole.
    middle = alice_v3.FRAME_CX * alice_v3.RENDER_SCALE
    assert reach("air_back") < middle < hits["air_forward"]["bbox"]["x"] + hits["air_forward"]["bbox"]["w"]
    assert hits["smash_down"]["bbox"]["x"] < middle < reach("smash_down")


def test_equal_drawings_are_one_picture():
    """The coat swings in steps, so the frames of a walk share its pictures."""
    svgs = set()
    for i in range(48):
        pose, view = motion.pose_at("walk", i / 48)
        svgs |= {p.svg for p in parts.figure(motion.look_at("walk", 0), view, pose)[0] if p.track == "trunk"}
    assert len(svgs) < 24


def test_she_sets_the_pole_behind_her_without_a_jump():
    import math
    doc = alice_v3.AliceDocument()
    for row in motion.CHAIRS:
        last = {}
        for i in range(doc.clips[row]["frames"]):
            t = doc.frame_time(row, i)
            _, v = doc.figure(row, t)
            joints = {(k, name): point for k, limb in enumerate((*v.arms, *v.legs))
                      for name, point in limb.items()
                      if name in {"hip", "knee", "ankle", "shoulder", "elbow", "wrist", "finger"}}
            at, angle, tail = v.pole_at
            joints["tip"] = body.far_along(at, angle, body.POLE - tail)
            joints["butt"] = body.far_along(at, angle, -tail)
            if v.pose.stowed:
                assert joints["butt"][1] <= v.s.floor - 20 + 1e-6
            assert all(math.dist(point, last.get(key, point)) <= 40 for key, point in joints.items()), (row, i)
            last = joints
