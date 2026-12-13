"""Native articulated wheel and four-arm robots retain distinct body plans."""
import math
import pytest
from ambition_sprite2d_renderer.targets.characters import wheel_robots as wheel, multiarm_robots as arm
from ambition_sprite2d_renderer.targets.characters._civic_nonhuman_rig import ROWS,MIRROR_OF,TURN_YAWS,YAW

CASES=[(m,r) for m in (wheel,arm) for r in m.ROBOTS]

@pytest.mark.parametrize('module,spec',CASES,ids=[r.target for _,r in CASES])
def test_every_authored_frame_is_inside_canvas(module,spec):
    for row,n,_ in ROWS:
        source=MIRROR_OF.get(row,row)
        for i in range(n):
            yaw=TURN_YAWS[i] if source=='turnaround' else -YAW if row in MIRROR_OF else YAW
            image=module.view_frame(spec,source,i,n,yaw)
            x0,y0,x1,y1=image.getbbox()
            assert 0<x0<x1<image.width and 0<y0<y1<image.height,(spec.target,row,i,image.getbbox())
    for yaw in (0,90,-90,135,-135,180):
        im=module.view_frame(spec,yaw=yaw)
        x0,y0,x1,y1=im.getbbox()
        assert 0<x0<x1<im.width and 0<y0<y1<im.height
    meta=module.TARGETS[spec.target]['actor_metadata']
    assert spec.objective in meta['authoring_description']
    assert meta['body']['locomotion_hint']==('Roll' if module is wheel else 'Walk')
    assert meta['animation_bindings']['interaction.use']['animation']=='interact'

@pytest.mark.parametrize('r',arm.ROBOTS,ids=lambda r:r.target)
def test_four_distinct_arm_sockets_and_fixed_link_lengths(r):
    for work in (0.,.5,1.):
        roots=[]
        for side in (-1,1):
            for level in (0,1):
                root,joint,tip,lengths=arm.arm_pose(r,side,level,work,.25)
                roots.append(root)
                assert math.dist(root,joint)==pytest.approx(lengths[0])
                assert math.dist(joint,tip)==pytest.approx(lengths[1])
                assert side*tip[0]>side*root[0]
        assert len(set(roots))==4
    for i in range(60):
        t=(i+.5)/60
        planted=0
        for j in range(len(arm.leg_anchors(r))):
            _,root,knee,tip,lengths=arm.leg_pose(r,j,t,True,0.,0.)
            assert math.dist(root,knee)==pytest.approx(lengths[0])
            assert math.dist(knee,tip)==pytest.approx(lengths[1])
            if abs(tip[1]-r.hip_height)<1e-5:
                planted+=1
                assert arm.leg_pose(r,j,t+1e-4,True,0.,0.)[3][2]<tip[2]
        assert planted>=len(arm.leg_anchors(r))//2

@pytest.mark.parametrize('r',wheel.ROBOTS,ids=lambda r:r.target)
def test_wheel_layout_and_roll_frames(r):
    layout=wheel.wheels(r)
    assert len(layout)=={'mono':1,'trolley':3,'track':2}[r.style]
    assert len({p for _,p,_ in layout})==len(layout)
    assert len({p[1]+radius for _,p,radius in layout})==1
    assert wheel.view_frame(r,'walk',0,18,45).tobytes()!=wheel.view_frame(r,'walk',3,18,45).tobytes()
