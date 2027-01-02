"""Mallory's powered forms: the same body and moves as her base form, in their own hair and clothes."""
import pytest

from ambition_sprite2d_renderer.targets.characters import mallory_heart_of_gold, mallory_heart_of_gold_v2, mallory_malice, mallory_malice_v2, mallory_v2
from ambition_sprite2d_renderer.targets.characters._alice_v3.parts import picture
from ambition_sprite2d_renderer.targets.characters._mallory_v2 import forms, parts

FORMS = {"chaos": (mallory_malice_v2, mallory_malice), "gold": (mallory_heart_of_gold_v2, mallory_heart_of_gold)}
name_of = lambda r: r if isinstance(r, str) else r[0]


@pytest.mark.parametrize("form", FORMS)
def test_a_form_has_every_move_of_its_old_art(form):
    new, old = FORMS[form]; have = {r for r, *_ in new.ROWS}; assert {name_of(r) for r in old.ROWS if "~" not in name_of(r)} - {"turn_away", "sprint"} <= have


@pytest.mark.parametrize("form", FORMS)
@pytest.mark.parametrize("row", sorted(r for r, *_ in mallory_v2.ROWS if r != "turnaround") + ["invocation", "probability_seed_cast", "probability_seed_hold", "probability_ward_cast", "probability_field_cast"])
def test_every_part_fits_in_its_reach(form, row):
    actor = FORMS[form][0].actor(); row = {"chaos": "chaos_", "gold": "heart_"}[form] + row if row == "invocation" else row; count = {r: n for r, n, _ in actor.rows}[row]
    for i in range(count):
        for q in actor.posed(row, actor.time(row, i, count))[0]: picture(q.svg, tuple(q.reach), .12)


@pytest.mark.parametrize("form", FORMS)
@pytest.mark.parametrize("view", ["front", "quarter", "side", "back"])
def test_she_is_whole_under_her_hair_and_clothes(form, view):
    names = {p.track for p in parts.figure(FORMS[form][0].actor().look("calm"), view)[0]}
    assert {"top", "hips", "head", "mane", "near_upper", "far_upper", "near_lower", "far_lower", "near_thigh", "far_thigh"} <= names and sum(n.startswith("lock_") for n in names) == len(forms.LOCKS[view])
    assert ("near_panel" in names) == (form == "gold") and not names & {"near_skirt", "coat_chest", "tail"}


def test_a_worn_thing_turns_with_her_chest():
    """In the 3/4 and side views a clasp or the heart is narrower than it is high, it leans, and its far side is the narrow one."""
    from ambition_sprite2d_renderer.targets.characters._cast import marks
    from ambition_sprite2d_renderer.targets.characters._mallory_v2 import drawing
    seats = [drawing.VIEWS["quarter"]["medal"], *(s[v] for s in (forms.THROAT, forms.CHEST) for v in ("quarter", "side"))]
    for s in seats:
        assert s.across[0] < 1 and s.down[0] > 0; left, right = s.put([(-10, 0), (10, 0)], 10); assert abs(right[0] - s.x) <= abs(left[0] - s.x)
    for s in (forms.THROAT["front"], forms.CHEST["front"]): assert (s.across, s.down) == ((1.0, 0.0), (0.0, 1.0))
    assert marks.Seat(3, 4).put([(1, 2)]) == [(4, 6)]
