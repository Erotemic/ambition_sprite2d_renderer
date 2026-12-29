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


@pytest.mark.parametrize("who", ["fia", "galwah"])
def test_the_quarter_view_is_one_angle_for_the_cast(who):
    """Both eyes are on the face, and the nose is inside its outline. A sheet that turns the head further is not followed."""
    from ambition_sprite2d_renderer.targets.characters._fia_v4 import drawing as fia
    from ambition_sprite2d_renderer.targets.characters._galwah_v2 import drawing as galwah
    module = dict(fia=fia, galwah=galwah)[who]; eyes = module.FEATURES["quarter"]["eyes"]; face = module.FACE["quarter"]; points = face if isinstance(face, list) else face[0]
    edge = max(q[0] for q in points); assert len(eyes) == 2 and all(x + w < edge for x, _, w, *_ in eyes); low = [q[0] for q in points if -52 < q[1] < -28]; assert max(low) - min(x for x in low if x > 0) < 8
