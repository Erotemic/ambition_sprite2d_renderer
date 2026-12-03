"""The stage cast uses the shared warrior geometry and animation contract."""
from __future__ import annotations

import importlib
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import _history_humanoid_rig as R
from ambition_sprite2d_renderer.targets.characters import _history_humanoid_art as A
from ambition_sprite2d_renderer.targets.characters import _stage_humanoids as S


@pytest.mark.parametrize('d', list(S.DESIGNS.values()), ids=list(S.DESIGNS))
def test_geometry_and_timing(d):
    w,a,r=d.timing
    assert R.attack_pose(d,w).active
    assert not R.attack_pose(d,w+a).active
    assert R.attack_pose(d,w+a+r).strike==0.
    rows=R.rows(d)
    _,n,ms=next(row for row in rows if row[0]=='attack_side')
    assert n*ms==w+a+r
    assert next(row for row in rows if row[0]=='windup')[1]*ms>=w+ms
    for row,n,ms in rows:
        if row.endswith('~mirrored'):continue
        for i in range(n):
            p=R.pose(d,row,i,n)
            arms,grip,axis=R.arms_geometry(d,p)
            assert math.hypot(*axis)==pytest.approx(1.)
            for side in (-1,1):
                shoulder,elbow,wrist=arms[side]
                assert math.dist(shoulder,elbow)==pytest.approx(d.proportions.upper)
                assert math.dist(elbow,wrist)==pytest.approx(d.proportions.fore)
                (hip,knee,ankle),_=R.leg_geometry(d,p,side)
                assert math.dist(hip,knee)==pytest.approx(d.proportions.thigh)
                assert math.dist(knee,ankle)==pytest.approx(d.proportions.shin)
    for side in (-1,1):
        feet=[R.leg_geometry(d,R.Pose(walk=1.,cycle=k/120),side)[0][-1] for k in range(120)]
        for k,ankle in enumerate(feet):
            u=(k/120+(0 if side==1 else .5))%1
            if .02<u<d.gait.stance-.02:
                assert ankle[2]==pytest.approx(R.GROUND-9.,abs=.2)
                assert feet[(k+1)%120][0]<ankle[0]


def test_mime_contact_and_rope_pull():
    d=S.DESIGNS['mime'];idle=R.Pose();push=R.attack_pose(d,600)
    arms,_,_=R.arms_geometry(d,idle)
    assert arms[-1][-1][0]==pytest.approx(arms[1][-1][0],abs=1.)
    a,_,_=R.arms_geometry(d,R.attack_pose(d,320))
    b,_,_=R.arms_geometry(d,R.attack_pose(d,455))
    assert a[-1][-1][0]<a[1][-1][0] and b[-1][-1][0]>b[1][-1][0]
    contact,_,_=R.arms_geometry(d,push)
    for side in (-1,1):
        assert contact[side][-1][0]>arms[side][-1][0]+20.
        assert math.dist(contact[side][0],contact[side][-1])>50.


def test_critic_has_distinct_ranged_release_and_melee():
    d=S.DESIGNS['critic']
    tell=R.pose(d,'brain_windup',0,1)
    shot=R.pose(d,'shoot',0,9)
    assert tell.ranged and tell.load==1.
    assert shot.ranged and shot.strike==1. and not shot.load
    a,_,_=R.arms_geometry(d,tell);b,_,_=R.arms_geometry(d,shot)
    assert b[-1][-1][0]>a[-1][-1][0]+60.
    melee=R.attack_pose(d,250)
    assert melee.active and not melee.ranged
    c,_,_=R.arms_geometry(d,melee)
    assert c[1][-1][0]>c[-1][-1][0]+25.


def test_stagehand_weight_grip_and_arc():
    d=S.DESIGNS['stagehand']
    previous=None
    for ms in range(200,351,10):
        p=R.attack_pose(d,ms);arms,grip,axis=R.arms_geometry(d,p)
        assert arms[-1][-1]==grip
        if previous is not None:
            assert math.dist(axis,previous)<.5
        previous=axis
        for yaw in (R.SIDE_YAW,180-R.SIDE_YAW):
            P=R.projection(yaw);_,b,w=[P(*v) for v in arms[-1]]
            held,hand_axis,options=S.hand_options(d,p,yaw,-1,yaw<90,axis)
            assert held
            _,_,_,offset,angle,anatomical=A.hand_mount(d,w,0.,yaw<90,held,-1,yaw,hand_axis,**options)
            assert A.add(anatomical,A.rot(offset,angle))==pytest.approx(w)


@pytest.mark.parametrize('name', list(S.DESIGNS))
def test_published_parts(name,tmp_path):
    m=importlib.import_module('ambition_sprite2d_renderer.targets.characters.'+name)
    m.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/(name+'_parts.ron'))
    assert fb.realize=='parts'
    assert set(fb.clips)=={r for r,_,_ in m.ROWS}
    if name=='critic':
        assert fb.track_parents['offhand']=='arm_+1_hand'
        assert fb.track_parents['hat']=='head'
        assert 'weapon' in {draw.track for draw in fb.clips['brain_windup'][1][0]}
        assert all(draw.track!='weapon' for pose in fb.clips['shoot'][1] for draw in pose)
    elif name=='stagehand':
        assert fb.track_parents['weapon']=='arm_-1_hand'
    for row,n,ms in m.ROWS:
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            draws=fb.clips[row][1][i]
            assert not any('alarm' in draw.track for draw in draws)
            image=fb.recompose(row,i)
            box=visible_bbox(image)
            if not box:
                assert row.startswith('death')
                continue
            assert box[0]>0 and box[1]>0 and box[2]<image.width and box[3]<image.height,(row,i,box)
            if row in fb.tweens:
                image=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(image,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                box=visible_bbox(image)
                if box:
                    assert box[0]>0 and box[1]>0 and box[2]<image.width and box[3]<image.height,(row,i,box)
