"""Shared quadruped gait contract: four distinct anchors, fixed links, stance."""
import math
import pytest
from ambition_sprite2d_renderer.targets.characters import robot_dogs as dogs


@pytest.mark.parametrize('spec', dogs.ROBOTS, ids=lambda r:r.target)
def test_quadruped_contacts(spec):
    for i in range(120):
        t=(i+.5)/120
        bob=-1.1*math.cos(4*math.tau*t)
        poses=[dogs.leg_pose(spec,j,t,True,bob) for j in range(4)]
        assert len({p[1] for p in poses})==4
        support=0
        for j,(_,root,knee,tip,lengths) in enumerate(poses):
            assert math.dist(root,knee)==pytest.approx(lengths[0])
            assert math.dist(knee,tip)==pytest.approx(lengths[1])
            assert tip[1]<=spec.height-bob+1e-6
            if abs(tip[1]-(spec.height-bob))<1e-5:
                support+=1
                # Relative to a body moving forward, a support foot moves back.
                assert dogs.leg_pose(spec,j,t+1e-5,True,bob)[3][2]<tip[2]
        assert support>=3
    meta=dogs.TARGETS[spec.target]['actor_metadata']
    assert meta['body']['body_plan']=='Quadruped'
    assert meta['body']['locomotion_hint']=='Walk'
    assert spec.objective in meta['authoring_description']


@pytest.mark.parametrize('spec', dogs.ROBOTS, ids=lambda r:r.target)
def test_leg_joints_follow_the_turn(spec):
    from ambition_sprite2d_renderer.targets.characters._civic_nonhuman_rig import TURN_YAWS

    for index, (_, _, front, _) in enumerate(dogs.LEGS):
        _, *joints, _ = dogs.leg_pose(spec, index, 0, False)
        for joint in joints:
            track = [dogs.project_joint(joint, yaw / dogs.YAW, front > 0) for yaw in TURN_YAWS]
            assert max(math.dist(a, b) for a, b in zip(track, track[1:])) < 12


@pytest.mark.parametrize('spec', dogs.ROBOTS, ids=lambda r:r.target)
def test_published_walk_follows_the_support_foot(spec, tmp_path):
    from ambition_sprite2d_renderer.core.equivalence import parse_ron

    dogs.TARGETS[spec.target]['render'](tmp_path)
    book = parse_ron((tmp_path / f'{spec.target}_parts.ron').read_text())
    # The right hind foot is on the floor through the first half step.
    def foot(t):
        return dogs.leg_pose(spec, 0, t, True)[3][2]
    travel = (foot(.1) - foot(.6)) / .5
    for row in ('walk', 'walk~mirrored'):
        assert book['gait_cycle_px'][row] == pytest.approx(travel)
