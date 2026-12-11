"""Stage-relative reach, stable effects and kneeling transitions in native FK."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument, part_channel_opacity
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.depth import BodyDepthFrame
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY, add3
from ambition_sprite2d_renderer.chargen.ground_contact import fit_contact_ray, kneeling_pose, reach_world
from ambition_sprite2d_renderer.chargen.motion import Kit, pose_at
from ambition_sprite2d_renderer.chargen.pose3d import Pose, WorldHand, blend, solve_reachable3
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM
from ambition_sprite2d_renderer.experiments.neil_chargen import __main__ as neil
from ambition_sprite2d_renderer.experiments.neil_chargen.ground_moves import GROUND_CLIPS, GROUND_SEAMS


@pytest.fixture(scope='module')
def source():
    fig=build(neil.character_spec())
    return fig,Kit(fig),neil.motion_library(fig)


@pytest.fixture(scope='module')
def docs(tmp_path_factory):
    files=neil.write(tmp_path_factory.mktemp('neil_ground'),clips=('idle',*GROUND_CLIPS))
    return {v:RigDocument.load(p) for v,p in files.rigs.items()}


def test_trunk_inverse_and_weighted_goal(source):
    fig,k,_=source
    a=Pose();b=reach_world(replace(a,root=(4.,24.,-2.),lean=57.,spin=19.,side=-12.),
                           'right',(3.,-11.,24.))
    df=BodyDepthFrame(fig,b,VIEWS[0])
    for p in fig.joints.values():
        assert df.trunk_local(df.trunk_point(p))==pytest.approx(p)
    mid=blend(a,b,.4,k.rest)
    assert mid.world_hands['right'].at==b.world_hands['right'].at
    assert mid.world_hands['right'].weight==pytest.approx(.4)
    with pytest.raises(ValueError,match='invalid world hand'):
        WorldHand((0.,0.,0.),1.1)


@pytest.mark.parametrize('view',VIEWS,ids=lambda v:v.key)
def test_projection_ray_preserves_screen_contact(view):
    from ambition_sprite2d_renderer.chargen.geometry import norm3, scale3
    a=(3.,-20.,5.)
    ray=norm3((view.s,view.sp,-view.c))
    # A target offset in screen x by three and in depth by ten.
    t=add3(add3(a,(3.*view.c,0.,3.*view.s)),scale3(ray,10.))
    q=fit_contact_ray(view,a,t,5.)
    assert view.project(q)==pytest.approx(view.project(t))
    assert math.dist(a,q)==pytest.approx(5.)
    assert fit_contact_ray(view,a,a,5.)==a


@pytest.mark.parametrize('front',['right','left'])
def test_kneel_preserves_front_support_and_knee_clearance(source,front):
    f,k,_=source
    p=kneeling_pose(k,front=front)
    rear='left' if front=='right' else 'right'
    assert p.feet[front].at[1]==0.
    assert p.feet[rear].at[1]<0.
    df=BodyDepthFrame(f,p,VIEWS[0]);j=f.joints
    for side in ('right','left'):
        h=df.pelvis_point(j[side+'_hip']);foot=p.feet[side]
        q,a=solve_reachable3(h,add3(j[side+'_ankle'],foot.at),k.rest.th[side],k.rest.sh[side],foot.pole)
        assert a==pytest.approx(add3(j[side+'_ankle'],foot.at))
        assert math.dist(h,q)==pytest.approx(k.rest.th[side])
        assert math.dist(q,a)==pytest.approx(k.rest.sh[side])
        if side==rear:assert q[1]==pytest.approx(f.sole_y-.10*k.L,abs=1e-5)


@pytest.mark.parametrize('view_key',[v.key for v in VIEWS])
def test_published_wrist_and_stage_art_stay_at_targets(docs,source,view_key):
    fig,k,library=source;doc=docs[view_key];view=VIEW_BY_KEY[view_key]
    rest,_=doc.solve('rest',0.)
    ground=rest['stage_ground']
    stage_parts=[p for p in doc.parts if p['bone']=='stage_ground']
    assert stage_parts and all(p['opacity_default']==0 for p in stage_parts)
    seen=set()
    for clip in ('idle',*GROUND_CLIPS):
        for i in range(65):
            t=i/64.;world,ch=doc.solve(clip,t)
            assert world['stage_ground'].origin==pytest.approx(ground.origin,abs=1e-5)
            assert world['stage_ground'].angle==pytest.approx(ground.angle,abs=1e-5)
            assert all(math.isfinite(v) for b in world.values() for v in (*b.origin,b.angle))
            assert 'projected_trunk' not in ch
            active=[p['name'] for p in stage_parts if part_channel_opacity(p,ch)>0.]
            if clip=='idle':assert not active
            seen.update(active)
            assert sum(n.startswith(('grass_still','grass_bent','grass_spray')) for n in active)<=1
            if clip not in ('touch_grass','grass_sweep'):continue
            p=pose_at(library[clip],t,k.rest);goal=p.world_hands['right']
            x,y=view.project(goal.at)
            target=(doc.frame['center_x']+x*PX_PER_CM,doc.frame['ground_y']+y*PX_PER_CM)
            # Sampling/interpolation tolerance, not inflated limb reach.
            assert math.dist(world['near_arm_hand'].origin,target)<1.05
            for side,physical in (('near','right'),('far','left')):
                for upper,lower,end,lengths in (
                    ('arm_u','arm_l','arm_hand',(k.rest.ua[physical],k.rest.fa[physical])),
                    ('leg_u','leg_l','leg_foot',(k.rest.th[physical],k.rest.sh[physical]))):
                    # Compare to the real 3D length, not the foreshortened
                    # *rest* drawing. The camera's vertical row has norm
                    # sqrt(1+sp^2); readability may displace the middle
                    # joint by at most 8% of the shorter rest projection.
                    budget=.08*min(world[f'{side}_{upper}'].length,world[f'{side}_{lower}'].length)
                    for (a,b),length in zip(((upper,lower),(lower,end)),lengths):
                        u,v=world[f'{side}_{a}'],world[f'{side}_{b}']
                        limit=length*PX_PER_CM*math.sqrt(1.+view.sp**2)+budget
                        assert math.dist(u.origin,v.origin)<=limit+.10
    assert seen=={p['name'] for p in stage_parts}


@pytest.mark.parametrize('view_key',[v.key for v in VIEWS])
def test_kneel_and_sweep_pose_seams(docs,view_key):
    doc=docs[view_key]
    for clip,t,ref,s in GROUND_SEAMS:
        a,ca=doc.solve(clip,t);b,cb=doc.solve(ref,s)
        for bone in a:
            assert a[bone].origin==pytest.approx(b[bone].origin,abs=1e-5)
            assert (a[bone].angle-b[bone].angle+180.)%360.-180.==pytest.approx(0.,abs=1e-5)
        for key in ca.keys()|cb.keys():
            if key.startswith('depth_group.') or key.endswith(('.scale_x','.scale_y')):
                default=1. if key.endswith(('.scale_x','.scale_y')) else 0.
                assert ca.get(key,default)==pytest.approx(cb.get(key,default),abs=1e-5)
