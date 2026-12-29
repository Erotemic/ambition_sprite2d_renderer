"""The moves that the redrawn cast keeps from the old rigs."""
import pytest

from ambition_sprite2d_renderer.targets.characters import fia_v4, oiler_buff_v2, oiler_v2

ACTORS = {"oiler": oiler_v2.actor, "oiler_buff": oiler_buff_v2.actor, "fia": lambda: fia_v4.actor("fia_v4"), "fia_void": lambda: fia_v4.actor("fia_v4_void")}


@pytest.mark.parametrize("name", ACTORS)
def test_a_standing_foot_is_flat_in_each_view(name):
    """Each view of the old rigs had its own angle for a flat foot."""
    motion = ACTORS[name]().motion
    for row in ("idle", "walk", "talk", "fight_idle", "crouch"):
        if row not in motion.data["clips"]:
            continue
        pose, view, _ = motion.at(row, 0.0)
        assert min(abs((leg or (0, 0, 0))[2]) for leg in pose.legs) <= 3, (row, view, pose.legs)
