"""How Fia stands, and her arms: feet apart, a bare elbow under the rolled sleeve, gloves without fingers."""
import pytest

from ambition_sprite2d_renderer.targets.characters import fia_v4
from ambition_sprite2d_renderer.targets.characters._fia_v4 import drawing


@pytest.mark.parametrize("row", ("idle", "talk", "interact", "happy"))
@pytest.mark.parametrize("name", ("fia_v4", "fia_v4_touched", "fia_v4_void"))
def test_she_stands_with_her_feet_apart(name, row):
    """The old rig stood with its knees together. She stands as on her sheet, with both feet flat."""
    for t in (0.0, .3, .7):
        _, v = fia_v4.actor(name).posed(row, t)
        near, far = (J["ankle"][0] for J in v.legs)
        assert far - near > 90 and all(abs(J["pitch"]) < 1 for J in v.legs)


def test_a_move_leaves_and_reaches_the_stance_without_a_jump():
    who = fia_v4.actor("fia_v4")
    for row in ("land", "hurt", "talk", "taunt", "spot_dodge", "sit_down"):
        steps = [who.posed(row, i / 60)[1] for i in range(61)]
        for a, b in zip(steps, steps[1:]):
            assert a.name != b.name or all(abs(p["ankle"][0] - q["ankle"][0]) < 32 for p, q in zip(a.legs, b.legs)), row


def test_the_sleeve_ends_above_the_elbow():
    s = drawing.Shape()
    for view in drawing.VIEWS.values():
        for J in view["arms"]:
            long = J["elbow"][1] - J["shoulder"][1]
            assert long * s.rolled + 12 < long


def test_the_gloves_have_no_fingers():
    """Open and closed, skin shows past the glove. The black hand has no glove."""
    skin = drawing.C["f_skin"]
    for name, i, bare in (("fia_v4", 0, True), ("fia_v4", 1, True), ("fia_v4_touched", 0, False), ("fia_v4_touched", 1, True), ("fia_v4_void", 1, False)):
        _, v = fia_v4.actor(name).posed("idle", 0.0)
        for draw in (lambda p: drawing.draw_hand(p, v, i), lambda p: drawing.draw_fist(p, v, i, 150, "left", "fist")):
            p = v.a.pen(); draw(p)
            assert (skin in "".join(p.out)) == bare, (name, i)


def test_her_arms_hang_at_her_sides_from_behind():
    """The pose at rest has no angles of its own: each view has its own arms."""
    look = fia_v4.actor("fia_v4"); _, v = look.figure(look.look("calm"), "back", look.motion.at("idle", 0.0)[0])
    assert abs(v.arms[0]["wrist"][0] - v.arms[1]["wrist"][0]) > 200
