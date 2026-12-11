"""A mantle is outside its sleeve crowns, independently of arm depth."""
import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts
from ambition_sprite2d_renderer.chargen import extras, mantle, rig
from ambition_sprite2d_renderer.chargen.depth import DepthSample, DepthSorter, channel
from ambition_sprite2d_renderer.chargen.drawkit import Part
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.limb_projection import ProjectedSolver
from ambition_sprite2d_renderer.chargen.motion import build_library, _solve_frames
from ambition_sprite2d_renderer.experiments.mallory_mesh import eve_chargen


def test_rest_order_repairs_flap_after_upper_arm_rebase():
    def p(name,bone,z,feature=None):
        return Part(name,bone,z,[],name,feature=feature)
    parts = [p('torso','torso',30),p('torso__top','torso',30.2),
             p('pelvis__belt','pelvis',31.4),
             p('mantle_body','torso',34,mantle.FEATURE),
             p('mantle_clasp','torso',35,mantle.FEATURE),
             p('near_arm_u','near_arm_u',57.4),p('near_arm_u__top','near_arm_u',57.6),
             p('near_mantle_flap','near_mantle',44.3,mantle.FEATURE),
             p('far_arm_u','far_arm_u',40.5),p('far_arm_u__top','far_arm_u',40.7),
             p('far_mantle_flap','far_mantle',41.3,mantle.FEATURE),
             p('near_arm_l','near_arm_l',57.),p('near_hand','near_grip',58.)]
    old={p.name:p.z for p in parts}
    new={p.name:p.z for p in mantle.order_rest_parts(parts)}
    for side in ('near','far'):
        assert new['pelvis__belt']<new[side+'_arm_u']<new[side+'_arm_u__top']<new[side+'_mantle_flap']<new['mantle_body']
    for name in ('near_arm_l','near_hand','mantle_body','mantle_clasp','torso__top'):
        assert new[name]==old[name]
    bare=[p for p in parts if p.feature!=mantle.FEATURE]
    assert mantle.order_rest_parts(bare) is bare


@pytest.mark.parametrize('key',['front','front_3q','side','back_3q','back'])
def test_mantle_depth_matches_native_pose_channels(tmp_path,key):
    view=VIEW_BY_KEY[key]
    spec=eve_chargen.character_spec('down')
    # Real garment and skeleton, with the ordinary head to keep this test
    # independent of the expensive sculpted facial art.
    with extras.using(eve_chargen.garment_parts):
        fig,drawn=rig.draw_views(spec,[view])
    dv=drawn[0];raw=rig.view_document(spec,fig,dv,tmp_path/'eve.svg',tmp_path)
    by_name={p['name']:p for p in raw['parts']}
    for side in ('near','far'):
        upper=by_name[side+'_arm_u__top']
        flap=by_name.get(side+'_mantle_flap')
        if flap:
            assert upper['depth_group']==flap['depth_group']
            assert upper['z']<flap['z']
        if upper['z']>by_name['torso']['z']:
            assert upper['z']<by_name['mantle_body']['z']
    solver=ProjectedSolver(fig,view,raw,rig.PX_PER_CM,mode='readable')
    lib=build_library(fig)
    for name in ('idle','talk','walk','run','crouch','jump'):
        for f in _solve_frames(lib[name],solver):
            order={p['name']:i for i,p in enumerate(ordered_parts(raw['parts'],f))}
            for side in ('near','far'):
                upper=side+'_arm_u__top';flap=side+'_mantle_flap'
                assert order[upper]<order['mantle_body']
                if flap in order:
                    assert order[upper]<order[flap]<order['mantle_body']
                if key=='front':
                    assert order['torso__top']<order[upper]
                    assert order['torso__top']<order[side+'_arm_l__top']
                    assert order['mantle_body']<order[side+'_hand']
                elif key=='back':
                    assert order[upper]<order['torso']
                    assert order[side+'_arm_l__top']<order['torso']
                    assert order[side+'_hand']<order['torso']


def test_mantle_does_not_override_distal_head_crossings():
    parts=[dict(name='torso',bone='torso',z=30),dict(name='head',bone='head',z=50),
           dict(name='mantle_body',bone='torso',z=34,feature=mantle.FEATURE),
           *[dict(name=g,bone=g,z=40+i,depth_group=g)
             for i,g in enumerate(('near_arm_u','near_arm_l','near_grip'))]]
    view=VIEW_BY_KEY['front']
    samples={g:DepthSample(20,10,0,10) for g in ('near_arm_u','near_arm_l','near_grip')}
    solver=DepthSorter({'parts':parts},view,1.,readable_arms=True)
    f=solver.resolve(samples,geometric_arms=True)
    assert 30<f[channel('near_arm_u')]<34
    assert f[channel('near_arm_l')]>50 and f[channel('near_grip')]>50
    plain=DepthSorter({'parts':[p for p in parts if p['name']!='mantle_body']},view,1.,readable_arms=True)
    assert plain.resolve(samples,geometric_arms=True)[channel('near_arm_u')]>50


def test_raised_forearm_only_tucks_when_behind_cloth():
    parts=[dict(name='torso',bone='torso',z=30),dict(name='head',bone='head',z=50),
           dict(name='mantle_body',bone='torso',z=34,feature=mantle.FEATURE),
           *[dict(name=g,bone=g,z=40+i,depth_group=g)
             for i,g in enumerate(('near_arm_u','near_arm_l','near_grip'))]]
    solver=DepthSorter({'parts':parts},VIEW_BY_KEY['front'],1.,readable_arms=True)
    samples={g:DepthSample(20,10,0,-10) for g in ('near_arm_u','near_arm_l','near_grip')}
    from dataclasses import replace
    group='near_arm_l'
    for clearance, covered in ((-5.,True),(-.1,True),(5.,False),(0.,False),(-5.,True),(None,False)):
        samples[group]=replace(samples[group],mantle_clearance=clearance)
        result=solver.resolve(samples)
        assert (result[channel(group)]<34)==covered
        assert result[channel(group)]>30
        assert result[channel('near_grip')]>34
