"""Neil's opt-in native art, surface decoration and articulated gestures."""
from dataclasses import replace
import math
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.chargen import extras, face, rig, spec
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top, outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, add3, norm3, scale3, sub3
from ambition_sprite2d_renderer.chargen.motion import Kit, pose_at
from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, solve_reachable3
from ambition_sprite2d_renderer.chargen.suit import celestial_motif, jacket_opening
from ambition_sprite2d_renderer.chargen.svgout import Canvas, SvgFragment
from ambition_sprite2d_renderer.chargen.wear import neckline_height, waist_contact_surface
from ambition_sprite2d_renderer.experiments.neil_chargen.__main__ import character_spec, motion_library
from ambition_sprite2d_renderer.experiments.neil_chargen.cartoon_head import head_parts


def test_spec_roundtrip_and_opt_in():
    s=character_spec()
    assert spec.CharacterSpec.from_json(s.to_json())==s
    assert s.outfit.suit_style=='open_collar'
    assert s.outfit.waistcoat_motif=='celestial'
    default=replace(s,outfit=replace(s.outfit,suit_style='lounge',waistcoat_motif='none'))
    assert 'waistcoat_motif' not in __import__('json').loads(default.to_json())['outfit']
    assert spec.CharacterSpec.from_json(default.to_json())==default
    assert spec.Outfit().waistcoat_motif=='none'


@pytest.mark.parametrize('base',['slim_male','heavy_male','average_female'])
def test_open_collar_style(base):
    s=replace(character_spec(),base=base)
    f=build(s)
    regular=build(replace(s,outfit=replace(s.outfit,suit_style='lounge')))
    assert neckline_height(f,'collar',0.)>neckline_height(regular,'collar',0.)
    assert neckline_height(f,'collar',90.)==pytest.approx(neckline_height(regular,'collar',90.))
    edge=jacket_opening(f,outer_shell(make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))))
    assert 0.<edge(f.y_belt)<edge(f.y_belt,f.k)<90.


def test_crescent_chirality_and_surface_projection():
    f=build(character_spec())
    class Record:
        def __init__(self): self.marks=[]
        def flat(self, polys, colour): self.marks.extend((poly,colour) for poly in polys)
    centers=[]
    for mirror in (False,True):
        ctx=make_ctx(f,replace(VIEWS[0],mirrored=mirror),Canvas(1.,(0.,0.)))
        shell=fitted_top(ctx)[1].shell(.23*f.k)
        p=Record()
        celestial_motif(ctx,p,shell,lambda a,y:1.,f.y_chest,f.y_belt)
        moon=[poly for poly,c in p.marks if c=='#ecf0fa']
        assert len(moon)==1
        centers.append(sum(x for x,y in moon[0])/len(moon[0]))
        assert len([poly for poly,c in p.marks if c=='#fcd66e'])>=6
    assert centers[0]<0.<centers[1]
    assert centers[0]==pytest.approx(-centers[1])
    ctx=make_ctx(f,VIEWS[-1],Canvas(1.,(0.,0.)))
    p=Record(); celestial_motif(ctx,p,fitted_top(ctx)[1],lambda a,y:1.,f.y_chest,f.y_belt)
    assert not p.marks


def test_native_views_and_face_channels():
    with extras.using(head=head_parts):
        _,views=rig.draw_views(character_spec())
    assert len(views)==5
    for dv in views:
        parts={p.name:p for p in dv.parts}
        assert parts['head'].bone=='head'
        assert 'neck_upper' in parts
        assert parts['torso__outer'].feature=='outer:jacket'
        assert 'torso__suit_tie' not in parts
        if dv.view.key=='front':
            art=str(parts['torso__suit_waistcoat'].els)
            assert '#fcd66e' in art and '#ecf0fa' in art
        if dv.view.key.startswith('back'):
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


@pytest.mark.parametrize('name',['idle','think','talk','walk'])
def test_social_pose_keeps_arm_lengths_and_rest_contact(name):
    f=build(character_spec()); rest=RestFrame(f); clip=motion_library(f)[name]
    shell,y=waist_contact_surface(make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.))),f.y_belt+.035*f.T)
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
            if side=='right' and name in ('idle','think'):
                palm=add3(end,scale3(norm3(sub3(end,elbow)),.42*length))
                assert math.dist(palm,contact)<.05*f.k
