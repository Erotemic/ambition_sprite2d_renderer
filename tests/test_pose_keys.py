from typing import NamedTuple

from ambition_sprite2d_renderer.authoring.rig import lerp, sample_pose_keys


class Pose(NamedTuple):
    at: float
    ease: str
    height: float
    airborne: bool


def test_pose_key_keeps_the_segment_contact_at_its_end():
    planted = Pose(0.25, "linear", 0.0, False)
    airborne = Pose(0.75, "in_quad", 16.0, True)
    keys = (planted, airborne)

    def blend(before, after, weight):
        return Pose(
            lerp(before.at, after.at, weight),
            after.ease,
            lerp(before.height, after.height, weight),
            before.airborne,
        )

    assert sample_pose_keys(keys, 0.0, blend) == planted
    middle = sample_pose_keys(keys, 0.5, blend)
    assert middle.height == 4.0
    assert middle.airborne is False
    end = sample_pose_keys(keys, 0.75, blend)
    assert end.height == 16.0
    assert end.airborne is False
    assert sample_pose_keys(keys, 1.0, blend) == airborne
