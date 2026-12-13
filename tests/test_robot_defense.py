"""Civilian attacks must publish real motion, not just a hurt/interact alias."""
import pytest
from ambition_sprite2d_renderer.targets.characters import (
    service_robots, civilian_robots, hover_robots, tripod_robots,
    wheel_robots, multiarm_robots, robot_dogs,
)
from ambition_sprite2d_renderer.targets.characters._robot_defense import (
    ATTACK_ROW, ATTACK_FIRST, ATTACK_END, strike_pose,
)

CASES = [(module, spec) for module in (
    service_robots, civilian_robots, hover_robots, tripod_robots,
    wheel_robots, multiarm_robots, robot_dogs,
) for spec in module.ROBOTS]


@pytest.mark.parametrize('module,spec', CASES, ids=[r.target for _,r in CASES])
def test_defensive_clip(module, spec):
    row,n,_ = ATTACK_ROW
    binding = module.TARGETS[spec.target]['actor_metadata']['animation_bindings']['action.melee.primary']
    assert binding['animation'] == row
    assert [e['t'] for e in binding['events']] == [ATTACK_FIRST/n, ATTACK_END/n]
    for yaw in (-45.,0.,45.):
        frames = [module.view_frame(spec,row,i,n,yaw) for i in range(n)]
        for i,im in enumerate(frames):
            x0,y0,x1,y1 = im.getbbox()
            assert 0<x0<x1<im.width and 0<y0<y1<im.height, (row,i,yaw,im.getbbox())
        assert frames[0].tobytes() != frames[ATTACK_FIRST].tobytes()
        assert frames[3].tobytes() != frames[ATTACK_FIRST].tobytes()
        assert frames[-1].tobytes() == frames[0].tobytes()
        assert frames[ATTACK_FIRST].tobytes() != module.view_frame(spec,'interact',5,12,yaw).tobytes()


def test_contact_phase_matches_pose():
    row,n,_=ATTACK_ROW
    assert all(strike_pose(row,i/(n-1)).extension>.99 for i in range(ATTACK_FIRST, ATTACK_END))
    assert strike_pose(row,0)==strike_pose(row,1)==strike_pose('idle',.5)


@pytest.mark.parametrize('spec',robot_dogs.ROBOTS,ids=lambda r:r.target)
def test_petted_pose(spec):
    for yaw in (-45,0,45):
        start=robot_dogs.view_frame(spec,'petted',0,20,yaw)
        middle=robot_dogs.view_frame(spec,'petted',10,20,yaw)
        assert start.tobytes()!=middle.tobytes()
        x0,y0,x1,y1=middle.getbbox()
        assert 0<x0<x1<middle.width and 0<y0<y1<middle.height
