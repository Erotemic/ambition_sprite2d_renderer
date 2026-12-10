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
