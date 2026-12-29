"""Galwah v2: his rows, his layer order, his feet, his pistol and what his attacks hit."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import galwah_v2
from ambition_sprite2d_renderer.targets.characters._galwah_v2 import drawing, motion, moves, parts

A = galwah_v2.actor()
COUNT = {row: n for row, n, _ in galwah_v2.ROWS}
ROWS = [row for row in COUNT if row != "turnaround"]
ATTACKS = ("jab", "jab_2", "jab_3", "attack_side", "attack_up", "attack_down", "dash_attack", "smash_forward", "smash_up", "smash_down", "air_neutral", "air_forward", "air_back", "air_up", "air_down",
           "special_neutral", "special_air", "special_side", "special_up", "special_down_hit", "getup_attack", "ledge_attack", "duel")
TIMES = [i / 12 for i in range(13)]


def test_he_has_the_rows_of_his_old_sheet_and_all_of_his_attacks():
    old = {"rest", "walk", "theorem", "duel", "death", "talk", "interact", "draw", "idle"}
    assert old | set(ATTACKS) | {"taunt", "special_down", "smash_forward_charge", "smash_up_charge", "smash_down_charge"} <= set(COUNT)


@pytest.mark.parametrize("row", ROWS)
def test_every_row_draws_with_his_arms_in_order(row):
    """The far arm is behind all of him and the near arm is in front of all of him, in the quarter and the side view."""
    for t in (0.0, .45, .75):
        drawn, v = A.posed(row, t)
        order = [p.track for p in drawn if not p.track.startswith("fx_")]
        assert len(order) == len(set(order)), order
        if v.view not in ("quarter", "side"):
            continue
        far = [i for i, name in enumerate(order) if name.startswith("far_") and name[4:] in ("hand", "sleeve", "sleeve_ink", "forearm", "forearm_ink", "cuff")]
        near = [i for i, name in enumerate(order) if name.startswith("near_") and name[5:] in ("hand", "sleeve", "sleeve_ink", "forearm", "forearm_ink", "cuff")]
        body = [i for i, name in enumerate(order) if i not in far + near and name not in ("pistol", "watch")]
        assert max(far) < min(body) and max(body) < min(near), order


@pytest.mark.parametrize("row", ROWS)
def test_there_is_one_pistol(row):
    """It is in the holster or in his hand. It gets into the holster only near the holster."""
    before = None
    for t in ((0.0, .27, .45, .8, .87) if row in ("duel", "draw", "special_neutral", "special_air") else (.45,)):
        assert [p.track for p in A.posed(row, t)[0]].count("pistol") == 1
    for t in [i / 40 for i in range(41)]:
        v, _ = A.solved(row, t)
        held = v.pose.tool == "pistol"
        assert held == (v.held is not None)
        if before is not None and held != before:
            assert math.dist(v.fist(0), v.stowed()[0]) < 60, t
        before = held


def test_the_pistol_fires_at_the_time_of_the_game():
    count = COUNT["duel"]
    at = [i for i in range(count) if any(p.track == "fx_muzzle_flash" for p in A.posed("duel", A.time("duel", i, count))[0])]
    assert at and abs(at[0] / (count - 1) - .48 / .86) < .06


@pytest.mark.parametrize("row", ATTACKS)
def test_every_attack_hits_where_it_goes(row):
    box = galwah_v2.attack_hitboxes()[row]
    middle = galwah_v2.FRAME[0] * A.pixels / 2
    x, y, w, h = box["bbox"]
    assert box["active_frames"] and 0 < box["active_frames"][0] and box["active_frames"][-1] < COUNT[row] - 1
    assert 0 <= x and x + w <= galwah_v2.FRAME[0] * A.pixels and 0 <= y
    if row == "air_back":
        assert x + w / 2 < middle
    elif row in ("smash_down", "air_neutral"):
        assert x < middle - 60 and x + w > middle + 60
    else:
        assert x + w / 2 > middle


def test_the_high_kicks_go_over_his_head():
    head = A.on_frame(A.solved("idle", 0)[0], (0, -140))[1] * A.pixels
    for row in ("attack_up", "smash_up", "air_up", "special_up"):
        assert galwah_v2.attack_hitboxes()[row]["bbox"][1] < head, row


@pytest.mark.parametrize("row", ROWS)
def test_no_foot_goes_through_the_floor(row):
    for t in TIMES:
        v, _ = A.solved(row, t)
        assert max(v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)) < v.s.floor + 1.5


@pytest.mark.parametrize("row", [r for r, (keys, _) in moves.MOVES.items() if not r.startswith(("air_", "special_air", "special_up"))])
def test_a_foot_that_stands_is_on_the_floor(row):
    for t in TIMES:
        v, _ = A.solved(row, t)
        for leg, rest, foot in zip(v.legs, v.rest_legs, v.pose.stance or ()):
            if foot[2] == 0:
                assert abs(v._sole(leg, rest) - v.s.floor) < 1.5


def test_speed_strokes_are_only_there_while_it_hits():
    for row in ATTACKS:
        for t in (.1, .2, .7, .8, .95):
            strokes = [p for p in A.posed(row, t)[0] if p.track.startswith("fx_strokes")]
            assert not strokes or motion.hitting(row, t), (row, t)


@pytest.mark.parametrize("view", list(drawing.VIEWS))
def test_each_face_draws_in_each_view(view):
    for name in drawing.FACES:
        assert any(p.track == ("back_hair" if view == "back" else "head") for p in parts.figure(galwah_v2.look(name), view)[0])


def test_the_turnaround_and_the_portraits_draw(tmp_path):
    """The shared publisher gives the plain pose of the cast."""
    assert galwah_v2.render_frame("turnaround", 0, 5).getbbox() and A.guide().width > 0


def test_the_holster_is_under_the_coat_as_he_stands():
    """All of it and of the pistol is covered: the picture is the same without them."""
    from PIL import ImageChops
    for row, t in (("idle", 0.0), ("fight_idle", 0.0), ("talk", .5), ("walk", .3), ("taunt", .9), ("special_side", .9)):
        drawn, v = A.posed(row, t)
        bare = [p for p in drawn if p.track not in ("holster", "pistol")]
        a, b = (A.draw([(x, v, 1.0, None)], supersample=1, scale=2) for x in (drawn, bare))
        changed = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).convert("L").point(lambda k: 255 * (k > 40))
        assert sum(1 for k in changed.tobytes() if k) < 20, row


@pytest.mark.parametrize("row", list(motion.ROLLS))
def test_a_roll_stays_on_the_floor(row):
    """The lowest pixel of him is at the floor in each frame after the kept start."""
    kept = motion.ROLLS[row][0]
    for i in range(COUNT[row]):
        if kept and i / (COUNT[row] - 1) <= kept + motion.JOIN:
            continue
        low = A.frame_of(row, i, COUNT[row]).getchannel("A").getbbox()[3] / A.pixels
        assert abs(low - A.ground) < 6, i
