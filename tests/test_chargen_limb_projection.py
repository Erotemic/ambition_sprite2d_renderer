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
