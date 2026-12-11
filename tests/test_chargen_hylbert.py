"""Native Hylbert, period suits and local legacy vector silhouettes."""
from dataclasses import replace
import math
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.chargen import extras, face, rig, spec
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, add3, norm3, scale3, sub3
from ambition_sprite2d_renderer.chargen.legacy_vector import VectorKit
from ambition_sprite2d_renderer.chargen.motion import Kit, pose_at
from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, solve_reachable3
from ambition_sprite2d_renderer.chargen.suit import jacket_opening
from ambition_sprite2d_renderer.chargen.svgout import Canvas, SvgFragment
from ambition_sprite2d_renderer.chargen.wear import waist_contact_surface
from ambition_sprite2d_renderer.experiments.hylbert_chargen.__main__ import character_spec, motion_library
from ambition_sprite2d_renderer.experiments.hylbert_chargen.cartoon_head import head_parts


def test_spec_and_opt_in_style():
    s=character_spec()
    assert spec.CharacterSpec.from_json(s.to_json())==s
    assert s.outfit.suit_style=='period'
    default=replace(s,outfit=replace(s.outfit,suit_style='lounge'))
    assert 'suit_style' not in __import__('json').loads(default.to_json())['outfit']
    assert spec.CharacterSpec.from_json(default.to_json())==default
    assert spec.Outfit().suit_style=='lounge'


@pytest.mark.parametrize('base',['slim_male','heavy_male','average_female'])
def test_period_opening_on_real_shell(base):
    s=replace(character_spec(),base=base)
    f=build(s); c=make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))
    shell=outer_shell(c); edge=jacket_opening(f,shell)
    assert 0.<edge(f.y_belt)<edge(f.y_belt,1.*f.k)<90.
    l=build(replace(s,outfit=replace(s.outfit,suit_style='lounge')))
    assert edge(f.y_belt)>jacket_opening(l,outer_shell(make_ctx(l,VIEWS[0],Canvas(1.,(0.,0.)))))(l.y_belt)


def test_rounded_rectangle_is_a_solid_vector_silhouette():
    k=VectorKit('hat')
    w=(255,255,255,255)
    xml=k.solid(('crown',),lambda d:k.rrect(d,-8,-17,8,-7,2.4,w),w)
    root=ET.fromstring('<g>'+xml+'</g>')
    assert root.findall('./defs/clipPath')
    assert root.find('.//image') is None
    with pytest.raises(ValueError,match='opaque unstroked'):
        k.solid(('bad',),lambda d:k.rrect(d,-8,-17,8,-7,2.4,(255,255,255,100)),w)


def test_native_views_and_face_channels():
    with extras.using(head=head_parts):
        _,views=rig.draw_views(character_spec())
    assert len(views)==5
    for dv in views:
        parts={p.name:p for p in dv.parts}
        assert parts['head'].bone=='head'
        assert 'neck_upper' in parts
        assert parts['torso__outer'].feature=='outer:jacket'
        if dv.view.key in ('front','front_3q'):
            assert parts['torso__suit_tie'].feature=='outer:jacket'
            assert parts['torso__suit_waistcoat'].feature=='outer:jacket'
            assert 'f4ce68' in str(parts['torso__suit_waistcoat'].els)
        if dv.view.key.startswith('back'):
            assert 'summer_hat' in parts
            assert not any(n.startswith('face_') for n in parts)
        else:
            for name in face.FACES:
                for n in (face.eyes_part(name),face.brows_part(name)):
                    assert parts[n].opacity==n+'_vis'
                    assert parts[n].opacity_default==int(name=='neutral')
            for name in face.TALKING:
                for vis in face.VISEMES:
                    n=face.mouth_part(name,vis)
                    assert parts[n].opacity_default==int((name,vis)==('neutral','rest'))
            assert parts['face_blink'].opacity=='face_blink_vis'
        for p in dv.parts:
            if p.bone=='head' and p.name!='neck_upper':
                for frag in p.els:
                    assert isinstance(frag,SvgFragment)
                    assert ET.fromstring('<g>'+frag.xml+'</g>').find('.//image') is None


@pytest.mark.parametrize('name',['idle','talk','think','walk'])
def test_social_pose_preserves_arm_lengths_and_waist_contact(name):
    f=build(character_spec()); k=Kit(f); rest=RestFrame(f)
    clip=motion_library(f)[name]
    shell,y=waist_contact_surface(make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.))),f.y_belt+.10*f.T)
    length=math.dist(f.joints['right_wrist'],f.joints['right_handtip'])
    contact=shell.point(-60.,y,.11*length)
    for i in range(32):
        p=pose_at(clip,i/32.,rest)
        for side,h in p.hands.items():
            shoulder=f.joints[side+'_shoulder']
            elbow,end=solve_reachable3(shoulder,add3(shoulder,h.at),rest.ua[side],rest.fa[side],h.pole)
            assert end[1]>shoulder[1]
            assert math.dist(shoulder,elbow)==pytest.approx(rest.ua[side])
            assert math.dist(elbow,end)==pytest.approx(rest.fa[side])
            if side=='right':
                palm=add3(end,scale3(norm3(sub3(end,elbow)),.42*length))
                assert math.dist(palm,contact)<.05*f.k
