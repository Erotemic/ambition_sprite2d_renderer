"""Projected joint and part-authoring invariants, independent of character art."""
import math
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.chargen import rig, spec, limb_projection as lp
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.pose3d import Pose, Hand, Foot
from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument


@pytest.mark.parametrize('target,pole', [((0,0,0),(0,1,0)), ((0,10,0),(0,1,0)),
                                        ((1,2,3),(0,1,0)), ((0,2,0),(0,1,0)),
                                        ((0,2,0),(0,0,0))])
def test_3d_reach_clamps_the_actual_endpoint(target,pole):
    a=(0,0,0);j,b=lp.solve3(a,target,2.,3.,pole)
    assert math.dist(a,j)==pytest.approx(2.)
    assert math.dist(j,b)==pytest.approx(3.)
    if 1.<math.dist(a,target)<5.:
        assert b==pytest.approx(target)


def test_readability_is_bounded_and_preserves_endpoint():
    a=(0.,0.);b=(0.,10.);m=(0.,0.)
    q=lp.readable_joint(a,m,b,(10.,10.))
    assert 0.<math.dist(m,q)<=.8+1e-9
    assert lp.readable_joint(a,(0.,5.),b,(10.,10.))==(0.,5.)


@pytest.fixture(scope='module',params=['front','front_3q','side','back_3q','back'])
def native(request,tmp_path_factory):
    view=VIEW_BY_KEY[request.param];path=tmp_path_factory.mktemp(request.param)
    s=spec.generate('average_female',17)
    fig,drawn=rig.draw_views(s,[view]);svg=path/'actor.svg'
    svg.write_text(rig.character_svg(s,[view],drawn=(fig,drawn)))
    doc=rig.view_document(s,fig,drawn[0],svg,path)
    return fig,view,doc,path,svg


def test_fk_matches_projected_joints(native):
    fig,view,doc,*_=native
    solver=lp.ProjectedSolver(fig,view,doc,rig.PX_PER_CM,mode='direct')
    a=solver.rest.ua['right']+solver.rest.fa['right']
    poses=[Pose(),Pose(root=(0.,10.,0.),hands={'right':Hand((.1*a,.15*a,.7*a))}),
           Pose(root=(0.,-4.,0.),lean=8.,feet={'right':Foot((0.,-9.,12.))})]
    for pose in poses:
        channels=solver.solve(pose);world,_=solver.fk.solve('rest',0.,sampled_channels=channels)
        for up,(origin,direct,end,middle) in solver.diagnostics.items():
            lo=up[:-1]+'l';tip=up.rsplit('_',1)[0]+('_hand' if '_arm_' in up else '_foot')
            assert world[up].origin==pytest.approx(origin,abs=1e-6)
            assert world[lo].origin==pytest.approx(direct,abs=1e-6)
            assert world[tip].origin==pytest.approx(end,abs=1e-6)
            assert middle==direct
            for bone,p,q in ((up,origin,middle),(lo,middle,end)):
                assert channels[f'bone.{bone}.scale_y']==pytest.approx(max(.015,math.dist(p,q)/solver.bone_len[bone]))
    # The native default rig still has its original IK chains.
    assert doc['ik_chains'] and doc['ik_legs']


def test_projected_clip_and_raster_axis_contract(native):
    fig,view,doc,path,svg=native
    import copy
    data=copy.deepcopy(doc)
    data['clips']=lp.compile_clips(fig,view,data,['idle','walk','talk','crouch','jump','run'],mode='readable')
    out=path/'projected.rig.json';out.write_text(json.dumps(data))
    original=svg.read_bytes()
    companion=lp.prepare_art(svg,{view.key:out},mode='readable')
    assert svg.read_bytes()==original
    converted=RigDocument.load(out)
    assert not converted.ik_chains and not converted.ik_legs
    assert converted.data['chargen']['limb_projection']=='readable'
    assert all(p['rest_angle']==90. for p in converted.parts
               if p['bone'].endswith(('_arm_u','_arm_l','_leg_u','_leg_l')))
    assert converted.data['svg_source']['path']==companion.name
    assert any(node.get('transform','').startswith('rotate(') for node in ET.parse(companion).iter())
    for name,c in converted.clips.items():
        # Check both publication frames and interpolated poses. A native
        # limb's attachment remains finite even when facing down the axis.
        for t in (0.,.137,.35,.61,.99):
            world,params=converted.solve(name,t)
            assert all(math.isfinite(x) for b in world.values() for x in (*b.origin,b.angle))
            assert all(math.isfinite(v) for v in params.values())
            for side in ('near','far'):
                for up,lo in (('arm_u','arm_l'),('leg_u','leg_l')):
                    a=world[f'{side}_{up}'];b=world[f'{side}_{lo}']
                    k=f'bone.{side}_{up}.scale_y'
                    # Authored frame samples exactly match the axial scale;
                    # interpolation may differ by a tiny amount at the floor.
                    assert params[k]>0.
                    assert math.dist(a.origin,b.origin)<2*a.length
    with pytest.raises(ValueError,match='unsupported projected preview'):
        lp.compile_clips(fig,view,data,['attack'],mode='readable')


def test_end_on_readability_has_small_continuous_correction():
    prev = 90.
    lengths = (20., 19.)
    # A very short axis passing through zero must not spin the raster.
    for x in (.30,.10,0.,-.10,-.30):
        angle = lp.stable_axis_angle((x,0.),prev,lengths[0])
        assert abs(lp._wrap(angle-prev)) < 1e-8
        prev = angle
    assert lp.stable_axis_angle((10.,0.),90.,20.) == pytest.approx(0.)
    assert lp.stable_axis_angle((-.1,0.),90.,20.,readable=False) == pytest.approx(180.)
    # Do not correct a visible limb. As it approaches the threshold the
    # release tends to zero, rather than stepping to a different candidate.
    a,b=(0.,0.),(0.,20.)
    assert lp.readable_joint(a,(0.,2.),b,lengths)==(0.,2.)
    near=lp.readable_joint(a,(0.,1.699),b,lengths)
    assert math.dist(near,(0.,1.699)) < .001
    assert 0. < math.dist(a,lp.readable_joint(a,a,b,lengths)) <= .08*19.


def test_hand_pivot_and_grip_follow_same_axial_scale(native):
    fig,view,doc,path,svg=native
    import copy
    raw=copy.deepcopy(doc)
    raw['clips']=lp.compile_clips(fig,view,raw,['talk'],mode='readable')
    before=RigDocument(raw);rest,_=before.solve('rest',0.)
    old={p['name']:p for p in raw['parts']}
    out=path/'wrist.rig.json';out.write_text(json.dumps(raw))
    lp.prepare_art(svg,{view.key:out},mode='readable')
    after=RigDocument.load(out)
    for side in ('near','far'):
        name=side+'_hand_open';hand=side+'_arm_hand';grip=side+'_grip'
        part=next(p for p in after.parts if p['name']==name)
        assert part['bone']==hand and part['rest_angle']==90.
        d=tuple((p-q)*float(raw['svg_source']['scale']) for p,q in zip(part['pivot'],old[name]['pivot']))
        assert d==pytest.approx(tuple(a-b for a,b in zip(rest[hand].origin,rest[grip].origin)))
        gx,gy=after.build_skeleton().bones[grip].offset
        for t in (0.,.25,.43,.72,.99):
            world,channels=after.solve('talk',t)
            sy=channels[f'bone.{hand}.scale_y']
            assert lp.MIN_HAND_SCALE<=sy<=1.20
            actual=lp._rot2(lp._sub(world[grip].origin,world[hand].origin),-world[hand].angle)
            assert actual==pytest.approx((gx*sy,gy),abs=1e-6)


def test_reachable_planted_ankles_stay_at_authored_target(native):
    fig,view,doc,*_=native
    solver=lp.ProjectedSolver(fig,view,doc,rig.PX_PER_CM,mode='readable')
    # Lower the pelvis without changing the world-space ankle targets.
    channels=solver.solve(Pose(root=(0.,8.,0.)))
    world,_=solver.fk.solve('rest',0.,sampled_channels=channels)
    for depth,side in lp.SIDES:
        x,y=solver.to_frame(view.project(fig.joints[f'{side}_ankle']))
        expected=(solver.frame['center_x']+x,solver.frame['ground_y']+y)
        assert world[f'{depth}_leg_foot'].origin==pytest.approx(expected,abs=1e-5)


def test_readable_arm_depth_preserves_trunk_and_far_side_order():
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts
    from ambition_sprite2d_renderer.chargen.depth import DepthSample, DepthSorter, channel
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    # Isolate the painter policy from the IK math, then exercise the actual
    # part compositor (including paint attached to a moving limb group).
    arms = ['near_arm_u', 'near_arm_l', 'near_grip',
            'far_arm_u', 'far_arm_l', 'far_grip']
    names = arms + ['near_leg_u']
    doc = {'parts': [dict(name=n, bone=n, z=10+i, depth_group=n)
                     for i,n in enumerate(names)] + [
                        dict(name='near_sleeve', bone='near_arm_u', z=10.5,
                             depth_group='near_arm_u'),
                        dict(name='near_mantle', bone='near_mantle', z=10.8,
                             depth_group='near_arm_u'),
                        dict(name='pelvis', bone='pelvis', z=20),
                        dict(name='torso', bone='torso', z=30),
                        dict(name='coat', bone='torso', z=34),
                        dict(name='head', bone='head', z=50)]}
    samples = {n:DepthSample(-12.,-12.,0.,-20.) for n in names}
    for key in ('front','back','front_3q','side','back_3q'):
        view=VIEW_BY_KEY[key]
        exact=DepthSorter(doc,view,1.).resolve(samples)
        readable=DepthSorter(doc,view,1.,readable_arms=True).resolve(samples)
        assert all(exact[channel(n)]<20 for n in names)
        for n in names:
            front = n in arms and (key=='front' or
                    (key!='back' and n.startswith('near_')))
            assert (34 < readable[channel(n)] < 50) if front else readable[channel(n)] < 20
        order = [p['name'] for p in ordered_parts(doc['parts'], readable)]
        for n in ('near_arm_u','near_sleeve','near_mantle'):
            assert (order.index(n)>order.index('coat')) == (key!='back')
        # A hand reaching the viewer can pass the head in geometric mode.
        # Readable rear views intentionally keep the whole arm behind the
        # trunk instead; neither a strong depth sample nor history can
        # accidentally promote it. Other views retain the measured test.
        reach=dict(samples,far_grip=DepthSample(30.,30.,0.,20.))
        sorter=DepthSorter(doc,view,1.,readable_arms=True)
        sorter.resolve(samples)
        value=sorter.resolve(reach)[channel('far_grip')]
        assert value < 20 if key=='back' else value > 50
        assert DepthSorter(doc,view,1.).resolve(reach)[channel('far_grip')]>50


def test_pose_seam_changes_only_the_endpoint_and_spatial_channels():
    from ambition_sprite2d_renderer.authoring.rigdoc import sample_channel_spec
    clip={'frames':5,'loop':False,'channels':{
        'arm':{'keys':[[0.,350.,'linear'],[.5,365.,'linear'],[1.,370.,'linear']]},
        'bone.arm.scale_y':{'const':.9},'ability_spark_vis':{'const':1.}}}
    reference={'frames':3,'loop':True,'channels':{
        'arm':{'const':12.},'bone.arm.scale_y':{'const':.95},'ability_spark_vis':{'const':0.}}}
    lp._anchor_pose_endpoint(clip,1.,reference,0.,{'arm'})
    c=clip['channels']
    assert sample_channel_spec(c['arm'],1.,False)==pytest.approx(372.)
    assert sample_channel_spec(c['arm'],.5,False)==365.
    assert sample_channel_spec(c['bone.arm.scale_y'],.75,False)==.9
    assert sample_channel_spec(c['bone.arm.scale_y'],1.,False)==.95
    assert c['ability_spark_vis']=={'const':1.}


def test_pose_seams_require_identical_poses_and_publish_only_requested_clips(native):
    from dataclasses import replace
    from ambition_sprite2d_renderer.chargen.motion import build_library
    fig,view,doc,*_=native
    library=build_library(fig)
    idle=library['idle'];pose=idle.keys[0][1]
    library['seam_study']=replace(idle,name='seam_study',loop=False,frames=3,
                                  keys=[(0.,pose),(1.,pose)])
    opts=dict(library=library,authored_clips=('seam_study',))
    result=lp.compile_clips(fig,view,doc,['seam_study'],**opts,
                            seams=[('seam_study',1.,'idle',0.)])
    assert set(result)=={'seam_study'}
    library['seam_study']=replace(library['seam_study'],keys=[(0.,pose),(1.,replace(pose,lean=17.))])
    with pytest.raises(ValueError,match='same authored pose'):
        lp.compile_clips(fig,view,doc,['seam_study'],**opts,
                         seams=[('seam_study',1.,'idle',0.)])


def test_explicit_hand_direction_projects_nominal_tip_without_readability_cheat(native):
    from ambition_sprite2d_renderer.chargen.arm_constraints import ArmModel, ArmGoal, solve_arm
    from ambition_sprite2d_renderer.chargen.geometry import add3
    from ambition_sprite2d_renderer.chargen.pose3d import ViewSolver
    from ambition_sprite2d_renderer.chargen.depth import BodyDepthFrame
    fig,view,doc,*_=native
    m=ArmModel.from_figure(fig,'right',torso=(),head=())
    A=m.upper+m.lower
    goal=ArmGoal(add3(m.shoulder,(-.36*A,.5*A,.45*A)),(-.6,.45,-.2))
    s=solve_arm(m,goal)
    pose=Pose(hands={'right':s.hand(m)})
    solver=lp.ProjectedSolver(fig,view,doc,rig.PX_PER_CM,mode='readable')
    channels=solver.solve(pose)
    world,_=solver.fk.solve('rest',0.,sampled_channels=channels)
    df=BodyDepthFrame(fig,pose,view)
    hand=world['near_arm_hand']; root=world['near_arm_u'].origin
    expected_w=lp._add(root,solver._project_delta(df.trunk_point(m.shoulder),df.trunk_point(s.wrist)))
    expected_e=lp._add(root,solver._project_delta(df.trunk_point(m.shoulder),df.trunk_point(s.elbow)))
    assert hand.origin==pytest.approx(expected_w,abs=1e-5)
    assert world['near_arm_l'].origin==pytest.approx(expected_e,abs=1e-5)
    delta=solver._project_delta(df.trunk_point(s.wrist),df.trunk_point(s.tip(m)))
    projected=lp._rot2((solver.bone_len['near_arm_hand']*channels['bone.near_arm_hand.scale_y'],0.),hand.angle)
    assert projected==pytest.approx(delta,abs=1e-5)
    with pytest.raises(ValueError,match='requires projected FK'):
        ViewSolver(fig,view,doc,rig.PX_PER_CM).solve(pose)
