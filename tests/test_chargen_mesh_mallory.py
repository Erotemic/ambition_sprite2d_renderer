"""Native Mallory reuses the sculpt bridge, cloth bones, and motion library."""
from dataclasses import replace
import numpy as np
import pytest
from ambition_sprite2d_renderer.chargen import body, drape, face, rig, spec, family
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.motion import build_library
from ambition_sprite2d_renderer.experiments.mallory_mesh import mallory_chargen as m, eve_chargen as e
from ambition_sprite2d_renderer.experiments.mallory_mesh.poised_motion import social_library


def test_tailored_spec_and_hanging_modes():
    s=m.character_spec(); assert spec.validate(s)==[]
    assert spec.CharacterSpec.from_json(s.to_json())==s
    assert s.body.height_cm > e.character_spec().body.height_cm
    assert drape.hanging_enabled(s.outfit)
    assert not drape.hanging_enabled(replace(s.outfit,outer_open=False))
    assert not drape.hanging_enabled(replace(s.outfit,outer_vent=.2))
    assert not drape.hanging_enabled(replace(s.outfit,outer_length='hip'))
    assert not drape.hanging_enabled(replace(s.outfit,outer_drape='hanging'))
    assert family.family_of(s).body.hand < family.family_of(e.character_spec()).body.hand


def test_native_facial_regions_and_marks():
    expressions=face.expression_palette('mallory_mesh')
    frame=m.head_frame(45.,6.)
    for name,region in [('neutral','eyes'),('smug','brows'),('surprised','mouth')]:
        texture,marks=m.facial_art(expressions[name],region,size=256)
        assert all(frame.surface.point(x,y)[2]>-1 for pts,_,_ in marks for x,y in pts)
        assert frame.layer(texture,marks).getbbox() is not None
    a=m.facial_art(expressions['neutral'],'mouth',size=256)
    b=m.facial_art(face.with_viseme(expressions['neutral'],'a'),'mouth',size=256)
    assert not np.array_equal(a[0],b[0])


def test_poised_social_profile_preserves_travel_and_contacts():
    fig=body.build(m.character_spec());old=build_library(fig);new=social_library(fig)
    assert old.keys()==new.keys()
    for name in ('walk','run','crouch','jump'):
        assert new[name]==old[name]
    assert new['talk'].keys!=old['talk'].keys
    assert all(p.extra['relaxed_left']==1. for _,p in new['talk'].keys)


def test_native_parts_and_open_front_layering(tmp_path):
    s=m.character_spec();view=VIEWS[0]
    with m.using_art():fig,views=rig.draw_views(s,[view])
    dv=views[0];raw=rig.view_document(s,fig,dv,tmp_path/'mallory.svg',tmp_path)
    by={p['name']:p for p in raw['parts']}
    assert by['head']['bone']=='head'
    assert by['near_hand_relaxed']['bone']=='near_grip'
    assert {*drape.PANEL_BONES}<={b['name'] for b in raw['bones']}
    front=[p for p in raw['parts'] if p['name'].startswith(drape.PANEL_BONES[0]+'__outer_')]
    back=by[drape.PANEL_BONES[1]+'__outer_back']
    assert len(front)==2 and all(p['z']>back['z'] for p in front)
    assert back['z']<by['near_leg_u']['z']
    assert by['ga_formal_torso']['bone']=='torso'
    for dep in ('near','far'):
        for seg in ('arm_u','arm_l'):
            name=f'{dep}_{seg}'
            assert by[name+'_ga_braid']['bone']==name
            assert by[name+'_ga_braid']['depth_group']==name
    assert not any(p['name'].endswith('_skirt__outer') for p in raw['parts'])


def test_open_join_omits_attachment_edge_but_retains_hem():
    from ambition_sprite2d_renderer.chargen.geometry import Loft, RingKey
    from ambition_sprite2d_renderer.chargen.wear import _open_join_ink
    from types import SimpleNamespace
    # Record paths in cm before SVG serialization. A plain rectangular
    # screen projection makes the omitted edge unambiguous.
    view=replace(VIEWS[0],pitch=0.)
    ctx=SimpleNamespace(view=view)
    shell=Loft([RingKey(0.,3.,2.,2.),RingKey(10.,4.,2.,2.)])
    for omit,edge,other in [('top',0.,10.),('bottom',10.,0.)]:
        class Recorder:
            def __init__(self):self.paths=[]
            def line(self,pts,*args,**kwargs):
                if len(pts)>1:self.paths.append(pts)
        p=Recorder()
        polys=_open_join_ink(ctx,p,shell,0.,10.,None,omit=omit,solid=True)
        assert polys and p.paths
        segments=[(a,b) for path in p.paths for a,b in zip(path,path[1:])]
        assert not any(a[1]==b[1]==edge for a,b in segments)
        assert any(a[1]==b[1]==other for a,b in segments)
        assert any(a[1]!=b[1] for a,b in segments)


def test_formal_style_and_opaque_head_foundation():
    from PIL import Image
    from ambition_sprite2d_renderer.chargen import flat_art
    s=m.character_spec()
    assert s.outfit.outer_finish=='formal_piped'
    assert spec.validate(s)==[]
    im=Image.new('RGBA',(4,4)); im.paste((30,40,50,255),(1,1,3,3))
    ordinary=flat_art.fragment(im).xml
    backed=flat_art.fragment(im,backing='#221630').xml
    assert backed.count('<path ')==ordinary.count('<path ')+1
    assert backed.index('fill="#221630"')<backed.index('fill="#1e2832"')
    assert 'fill="#221630"' not in ordinary


@pytest.mark.parametrize('key,front', [('front',True),('front_3q',True),('side',True),('back',False)])
def test_ponytail_has_independent_head_attachment_and_view_depth(tmp_path,key,front):
    from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
    from ambition_sprite2d_renderer.chargen.limb_projection import ProjectedSolver
    from ambition_sprite2d_renderer.chargen.motion import pose_at
    from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts
    s=m.character_spec(); view=VIEW_BY_KEY[key]
    with m.using_art():fig,views=rig.draw_views(s,[view])
    raw=rig.view_document(s,fig,views[0],tmp_path/'mallory.svg',tmp_path)
    bones={b['name']:b for b in raw['bones']}
    parts={p['name']:p for p in raw['parts']}
    assert bones['ponytail']['parent']=='head'
    assert parts['ponytail']['bone']=='ponytail'
    assert 'depth_group' not in parts['ponytail']
    assert (parts['ponytail']['z']<parts['torso']['z']) if front else (parts['ponytail']['z']>parts['head']['z'])
    solver=ProjectedSolver(fig,view,raw,rig.PX_PER_CM,mode='readable')
    clip=social_library(fig)['run']
    for phase in (0.,.25,.5,.75):
        channels=solver.solve(pose_at(clip,phase,solver.rest))
        assert abs(channels['ponytail'])<=11.
        order=[p['name'] for p in ordered_parts(raw['parts'],channels)]
        assert (order.index('ponytail')<order.index('ga_formal_torso')) if front else (order.index('ponytail')>order.index('head'))
