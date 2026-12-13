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
