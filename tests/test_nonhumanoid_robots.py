"""Exercise the native geometry and runtime-facing contracts of two body plans."""
import math
import pytest
from ambition_sprite2d_renderer.targets.characters import hover_robots as hover
from ambition_sprite2d_renderer.targets.characters import tripod_robots as walker
from ambition_sprite2d_renderer.targets.characters._civic_nonhuman_rig import ROWS,MIRROR_OF,TURN_YAWS,YAW

CASES=[(hover,r) for r in hover.ROBOTS]+[(walker,r) for r in walker.ROBOTS]

@pytest.mark.parametrize('module,spec',CASES,ids=[r.target for _,r in CASES])
def test_view_and_animation_bounds(module,spec):
    # The frame margin is deliberate. Do not accept a frame touching the edge.
    for row,n,_ in ROWS:
        source=MIRROR_OF.get(row,row)
        for i in range(n):
            yaw=TURN_YAWS[i] if source=='turnaround' else -YAW if row in MIRROR_OF else YAW
            im=module.view_frame(spec,source,i,n,yaw)
            x0,y0,x1,y1=im.getbbox()
            assert 0<x0<x1<im.width and 0<y0<y1<im.height, (spec.target,row,i,im.getbbox())
    for yaw in (0,90,-90,135,-135,180):
        im=module.view_frame(spec,yaw=yaw)
        x0,y0,x1,y1=im.getbbox()
        assert 0<x0<x1<im.width and 0<y0<y1<im.height
    meta=module.TARGETS[spec.target]['actor_metadata']
    assert meta['body']['body_plan']==('Floating' if module is hover else 'Multileg')
    assert meta['body']['locomotion_hint']==('Hover' if module is hover else 'Walk')
    assert meta['animation_bindings']['interaction.use']['animation']=='interact'
    assert spec.objective in meta['authoring_description']

@pytest.mark.parametrize('spec',hover.ROBOTS,ids=lambda r:r.target)
def test_manipulator_lengths_and_outward_reach(spec):
    for side in (-1,1):
        for work in (0.,.25,.5,.75,1.):
            root,joint,tip=hover.manipulator_pose(spec,side,work,.25)
            assert math.dist(root,joint)==pytest.approx(19.)
            assert math.dist(joint,tip)==pytest.approx(20.)
            assert side*tip[0]>side*root[0]

@pytest.mark.parametrize('spec',walker.ROBOTS,ids=lambda r:r.target)
def test_three_legs_share_a_supporting_gait(spec):
    # One swing leg at a time; planted feet move backwards in body coordinates.
    for i in range(60):
        t=(i+.5)/60
        poses=[walker.leg_pose(spec,j,t,True,0.,0.) for j in range(3)]
        assert len({name for name,*_ in poses})==3
        assert len({hip for _,hip,*_ in poses})==3
        planted=0
        for j,(name,hip,knee,tip,lengths) in enumerate(poses):
            assert math.dist(hip,knee)==pytest.approx(lengths[0])
            assert math.dist(knee,tip)==pytest.approx(lengths[1])
            if abs(tip[1]-spec.hip_height)<1e-5:
                planted+=1
                next_tip=walker.leg_pose(spec,j,t+1e-4,True,0.,0.)[3]
                assert next_tip[2]<tip[2]
        assert planted>=2
