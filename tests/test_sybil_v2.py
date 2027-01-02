"""Sybil in the style of the main cast."""
import pytest

from ambition_sprite2d_renderer.targets.characters import sybil, sybil_associates, sybil_v2
from ambition_sprite2d_renderer.targets.characters._cast.rig import Pose
from ambition_sprite2d_renderer.targets.characters._sybil_v2 import drawing, parts

A = sybil_v2.actor()
COUNT = {r: n for r, n, _ in A.rows}


def test_she_has_each_row_that_the_game_reads():
    assert set(sybil.ROWS) <= set(COUNT)


@pytest.mark.parametrize("name", sybil_associates.DISGUISES)
def test_a_disguise_has_all_her_moves_and_stays_in_its_frame(name):
    """The one in the tank only floats. The others can be worn in a fight."""
    a, d = sybil_associates.actor(name), sybil_associates.DISGUISES[name]; rows = {r: n for r, n, _ in a.rows}
    assert set(sybil.ROWS) <= set(rows) and (d.afloat or set(COUNT) <= set(rows)) and (not d.sleeps or set(sybil_associates.BED) <= set(rows))
    for row in rows if d.afloat else ("idle", "walk", "turn_round", "smash_forward", "tumble", "air_neutral", "crouch", *(sybil_associates.BED if d.sleeps else ())):
        box = a.frame_of(row, rows[row] // 2, rows[row]).getbbox()
        assert box and box[0] > 0 and box[1] > 0 and box[2] < a.frame[0] * a.pixels and box[3] < a.frame[1] * a.pixels, (row, box)


def test_no_two_disguises_are_the_same():
    kinds = [(d.outfit, tuple(sorted(d.palette.items())), d.afloat) for d in sybil_associates.DISGUISES.values()]
    assert len(set(kinds)) == len(kinds)


@pytest.mark.parametrize("view", list(drawing.VIEWS))
@pytest.mark.parametrize("tunic", (True, False))
def test_each_view_has_all_of_her(view, tunic):
    """Five views. Without the tunic she has a whole body, and her head is whole without its hair."""
    tracks = [p.track for p in parts.figure(drawing.Sybil(tunic=tunic), view)[0]]
    assert {"mane", "neck", "chest", "hips", "near_hand", "far_hand", "near_shoe", "far_shoe"} <= set(tracks)
    assert ({"collar", "peplum", "near_cuff"} <= set(tracks)) == tunic
    assert ("head" in tracks) == (view not in drawing.BEHIND)
    assert len(tracks) == len(set(tracks))


@pytest.mark.parametrize("row", list(COUNT))
def test_a_row_draws_in_its_frame(row):
    for i in {0, COUNT[row] // 2, COUNT[row] - 1}:
        box = A.frame_of(row, i, COUNT[row]).getbbox()
        assert box and box[0] > 0 and box[1] > 0 and box[2] < A.frame[0] * A.pixels and box[3] < A.frame[1] * A.pixels, (row, i, box)


@pytest.mark.parametrize("row", ("walk", "run", "talk", "jab", "attack_side", "smash_forward"))
@pytest.mark.parametrize("t", (0.0, .4, .8))
def test_the_far_arm_is_behind_her_and_the_near_arm_in_front(row, t):
    drawn, v = A.posed(row, t)
    if v.name in ("quarter", "side"):
        tracks = [p.track for p in drawn]
        assert tracks.index("far_lower") < tracks.index("chest") < tracks.index("near_lower")


def test_she_stands_on_both_feet():
    for t in (0.0, .5):
        _, v = A.posed("idle", t)
        assert v.legs[1]["ankle"][0] - v.legs[0]["ankle"][0] > 60 and v.pose.legs == (None, None)


def test_a_sleeve_has_no_line_at_the_shoulder_only_while_it_hangs():
    order = lambda pose: [p.track for p in parts.figure(sybil_v2.look("calm"), "quarter", pose)[0]]
    down, up = order(Pose()), order(Pose(arms=((0, 0), None)))
    assert down.index("near_upper_ink") < down.index("chest") and "creases" in down
    assert up.index("near_upper_ink") > up.index("chest") and "creases" not in up
