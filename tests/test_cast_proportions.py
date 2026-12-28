"""The main cast agrees: how large the heads are, and that each one stands over its feet. General Earl has a style of his own."""
import pytest

from ambition_sprite2d_renderer.targets.characters import eve_v2, fia_v4, galwah_v2, mallory_v2, oiler_v2

CAST = dict(eve=lambda: eve_v2.actor("eve_v2"), fia=lambda: fia_v4.actor("fia_v4"), galwah=galwah_v2.actor, oiler=oiler_v2.actor, mallory=mallory_v2.actor)


@pytest.mark.parametrize("who", CAST)
def test_the_head_is_one_fifth_of_the_body_or_near_it(who):
    f = CAST[who]().framing("quarter"); a = CAST[who](); share = f.head * a.scale / a.body[2]
    assert .18 <= share <= .25, share                       # a wrap, a hood or a tail of hair is a part of it


@pytest.mark.parametrize("who", CAST)
def test_it_stands_over_its_feet(who):
    a = CAST[who](); _, v = a.posed("idle", 0.0, "quarter", "calm"); feet = sum(J["ankle"][0] for J in v.legs) / 2
    assert abs(v.on_head((a.face_box[0], a.chin))[0] - feet) < 45
