"""Bob v2: his rows, his layer order, his feet, his grip and what his tools hit."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import bob, bob_v2
from ambition_sprite2d_renderer.targets.characters._bob_v2 import drawing, items, motion, moves, parts, rig

TIMES = [i / 12 for i in range(13)]
ROWS = list(bob_v2.BobDocument().clips)


def test_both_hands_are_on_the_wrench_when_a_two_handed_strike_lands():
    for row in ("jab", "jab_2", "jab_3", "attack_side", "attack_down", "smash_forward", "smash_down", "air_forward", "air_down"):
        a, b = moves.HITS[row][0]
        assert placed(row, a * .4 + b * .6).both, row


def placed(row, t):
    pose, view = motion.pose_at(row, t)
    return rig.Placed(motion.look_at(row, t), view, pose)


def test_he_publishes_every_row_of_v1():
    assert {r[0] for r in bob.BOB_ROWS} <= {r[0] for r in bob_v2.rows_of()}


@pytest.mark.parametrize("row", ROWS)
def test_his_far_arm_is_behind_him_and_his_near_arm_is_in_front(row):
    for t in (0.0, 0.35, 0.7):
        pose, view = motion.pose_at(row, t)
        order = [p.track for p in parts.figure(motion.look_at(row, t), view, pose)[0]]
        assert len(order) == len(set(order))
        assert order.index("far_forearm") < order.index("pelvis_ink") < order.index("trunk")
        if view != "back":
            assert order.index("near_hand") > max(order.index("head"), order.index("trunk"), order.index("near_sleeve"))


@pytest.mark.parametrize("row", list(moves.MOVES))
def test_a_wrench_move_keeps_both_grips_and_the_end_of_the_handle(row):
    for t in TIMES:
        v = placed(row, t)
        if v.pose.tool not in items.LONG:
            continue
        assert v.pose.tail >= items.TAIL - 1e-6
        assert math.dist(v.fist(0), v.held[0]) < 1.0
        if v.both:
            assert v.apart >= rig.APART
            assert math.dist(v.fist(1), rig.far_along(v.held[0], v.held[1], v.apart)) < 4.0


@pytest.mark.parametrize("row", list(moves.MOVES))
def test_a_standing_foot_is_on_the_floor(row):
    for t in TIMES:
        v = placed(row, t)
        for leg, rest, foot in zip(v.legs, v.rest_legs, v.pose.stance or ()):
            if not foot[2]:
                assert abs(v._sole(leg, rest) - v.s.floor) < 1.5


@pytest.mark.parametrize("row", ROWS)
def test_no_foot_goes_through_the_floor(row):
    for t in TIMES:
        v = placed(row, t)
        assert max(v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)) < v.s.floor + 1.5


def test_each_strike_hits_on_the_side_that_it_goes_to():
    hits = bob_v2.attack_hitboxes()
    assert set(moves.HITS) <= set(hits)
    middle = bob_v2.FRAME_CX * bob_v2.RENDER_SCALE
    centre = lambda row: hits[row]["bbox"][0] + hits[row]["bbox"][2] / 2
    for row in ("jab", "jab_2", "jab_3", "attack_side", "attack_down", "dash_attack", "smash_forward", "air_forward", "rivet_gun", "torque_rush", "bulkhead_drop", "bulkhead_dive"):
        assert centre(row) > middle, row
    assert centre("air_back") < middle
    head = bob_v2.on_frame(placed("idle", 0), (0, -206))[1] * bob_v2.RENDER_SCALE
    for row in ("attack_up", "smash_up", "air_up", "antenna_launch"):
        assert hits[row]["bbox"][1] < head, row


def test_a_strike_reaches_farther_than_the_jab():
    hits = bob_v2.attack_hitboxes()
    reach = lambda row: hits[row]["bbox"][0] + hits[row]["bbox"][2]
    assert reach("smash_forward") > reach("jab") and reach("attack_side") > reach("jab")


@pytest.mark.parametrize("view", list(drawing.VIEWS))
@pytest.mark.parametrize("name", list(drawing.FACES))
def test_each_face_draws_in_each_view(view, name):
    look = drawing.Bob(face=drawing.Face(**drawing.FACES[name]))
    assert any(p.track == "head" for p in parts.figure(look, view)[0])


def test_equal_drawings_are_one_picture():
    """What bends in a part moves in steps, so the frames of a walk share their pictures."""
    svgs = {p.svg for i in range(48) for p in parts.figure(motion.look_at("walk", 0), "quarter", motion.pose_at("walk", i / 48)[0])[0] if p.track in ("trunk", "near_thigh", "near_sleeve", "head")}
    assert len(svgs) == 4


@pytest.mark.parametrize("row", ROWS)
def test_the_multi_tool_is_one_tool_at_a_time(row):
    """It is on his belt, or it is one tool in one hand."""
    for t in TIMES:
        v = placed(row, t)
        assert (v.pose.tool is not None) + (v.pose.other == "analyzer") + v.pose.stowed == 1, t


def test_his_moves_use_the_whole_multi_tool():
    used = {tool for row in moves.MOVES for t in TIMES for tool in [placed(row, t).pose.tool] if tool}
    assert used == set(items.LONG) | {"rivet_gun", "bulkhead"}


@pytest.mark.parametrize("tool", list(items.LONG))
def test_the_taunt_and_the_strikes_keep_the_handle_in_each_tool(tool):
    """Each tool is drawn on the same red handle, and it is the same handle while the tool forms."""
    p = drawing.Pen(6, 3)
    items.handle(p, 6 - items.TAIL)
    handle = [x for x in p.out if x.startswith("<path") and "clip" not in x][0]
    for light in (False, True):
        q = drawing.Pen(6, 3)
        draw = lambda r: items.LONG[tool](r, items.TAIL)
        items.forming(q, draw, 6 - items.TAIL) if light else draw(q)
        assert handle in "".join(q.out)
