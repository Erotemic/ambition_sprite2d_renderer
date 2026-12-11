"""Native Galwah and the reusable waist-hung frock coat."""
from dataclasses import replace
import math
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.chargen import extras, face, rig, spec
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drape import PANEL_BONES, sewn_open_coat, formal_coat_release
from ambition_sprite2d_renderer.chargen.draw import view_joints
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, add3
from ambition_sprite2d_renderer.chargen.legacy_vector import VectorKit
from ambition_sprite2d_renderer.chargen.motion import pose_at, _solve_frames
from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, ViewSolver, solve_reachable3
from ambition_sprite2d_renderer.chargen.svgout import Canvas, SvgFragment
from ambition_sprite2d_renderer.chargen.suit import frock_opening
from ambition_sprite2d_renderer.experiments.galwah_chargen.__main__ import character_spec, motion_library
from ambition_sprite2d_renderer.experiments.galwah_chargen.cartoon_head import head_parts
from ambition_sprite2d_renderer.targets.characters import galwah as legacy


def test_spec_roundtrip_and_identity():
    s=character_spec()
    assert spec.CharacterSpec.from_json(s.to_json()) == s
    assert sewn_open_coat(s.outfit)
    assert s.outfit.outer_color == '#2e4e46'
    assert s.outfit.trim_color == '#e2d4b0'
    assert not sewn_open_coat(replace(s.outfit,outer_finish='plain'))
    assert not sewn_open_coat(replace(s.outfit,outer_drape='legged'))


@pytest.mark.parametrize('base', ['slim_male','heavy_male','average_female'])
def test_frock_opening_on_waist_hung_shell(base):
    s=replace(character_spec(),base=base)
    f=build(s);ctx=make_ctx(f,VIEWS[0],Canvas(1.,(0.,0.)))
    from ambition_sprite2d_renderer.chargen.garment import outer_shell
    shell=outer_shell(ctx); lower=formal_coat_release(ctx)
    assert lower.section(f.y_belt) == shell.section(f.y_belt)
    edge=frock_opening(f,shell); lower_edge=frock_opening(f,lower)
    assert edge(f.y_belt)==pytest.approx(lower_edge(f.y_belt))
    for y in (f.y_chest,f.y_under,f.y_belt):
        assert 0 < edge(y) < edge(y,1.*f.k) < 90.


@pytest.fixture(scope='module')
def drawings():
    s=character_spec()
    with extras.using(head=head_parts):
        return rig.draw_views(s)


def test_native_parts_and_face_channels(drawings):
    f,views=drawings
    for dv in views:
        parts={p.name:p for p in dv.parts}
        assert parts['head'].bone=='head'
        assert parts['head'].els
        assert parts['head_hair'].bone=='head'
        assert parts['head_hair'].z>parts['head'].z
        assert 'neck_upper' in parts
        assert parts['torso__outer'].feature=='outer:coat'
        assert all(any(p.bone==b and p.feature=='outer:coat' for p in dv.parts) for b in PANEL_BONES)
        assert not any(p.name.endswith('__outer') and '_skirt' in p.name for p in dv.parts)
        if dv.view.key in ('front','front_3q'):
            assert parts['torso__suit_waistcoat'].feature=='outer:coat'
            assert parts['torso__suit_tie'].feature=='outer:coat'
        if dv.view.key.startswith('back'):
            assert not any(p.name.startswith('face_') for p in dv.parts)
            continue
        for name in face.FACES:
            for feature in (face.eyes_part(name),face.brows_part(name)):
                assert parts[feature].opacity==feature+'_vis'
                assert parts[feature].opacity_default==int(name=='neutral')
        for name in face.TALKING:
            for vis in face.VISEMES:
                k=face.mouth_part(name,vis)
                assert parts[k].opacity_default==int((name,vis)==('neutral','rest'))
        assert parts['face_blink'].opacity=='face_blink_vis'
        for p in dv.parts:
            if p.bone=='head' and p.name!='neck_upper':
                for frag in p.els:
                    assert isinstance(frag,SvgFragment)
                    assert not ET.fromstring('<g>'+frag.xml+'</g>').findall('.//image')


@pytest.mark.parametrize('view,painters',[(VIEWS[0],legacy.front_painters),(VIEWS[1],legacy.head_painters)])
def test_refined_head_and_original_expression_painters(view,painters):
    f=build(character_spec()); ctx=make_ctx(f,view,Canvas(1.,(0.,0.)))
    parts={p.name:p for p in head_parts(ctx,[],view_joints(f,view))}
    head,eyes,brows,mouth=painters(VectorKit(f'galwah-{view.key}-legacy'))
    # The concept-art pass intentionally refines both silhouettes; retain
    # the original eyes, brows and mouth painters byte-for-byte.
    assert parts['head'].els[0].xml!=head()
    assert parts[face.eyes_part('neutral')].els[0].xml==eyes('open')
    assert parts[face.brows_part('neutral')].els[0].xml==brows(-1)
    assert parts[face.mouth_part('neutral','rest')].els[0].xml==mouth('flat')


@pytest.mark.parametrize('name',['idle','talk','think'])
def test_quiet_and_social_arms_remain_below_shoulders(name):
    f=build(character_spec());rest=RestFrame(f); clip=motion_library(f)[name]
    for i in range(64):
        p=pose_at(clip,i/64,rest)
        assert p.extra['geometric_arm_depth']==1.
        for side,h in p.hands.items():
            shoulder=f.joints[side+'_shoulder']
            elbow,wrist=solve_reachable3(shoulder,add3(shoulder,h.at),rest.ua[side],rest.fa[side],h.pole)
            assert all(math.isfinite(x) for x in (*elbow,*wrist))
            assert wrist[1]>shoulder[1]
            assert math.dist(elbow,shoulder)==pytest.approx(rest.ua[side])
            assert math.dist(wrist,elbow)==pytest.approx(rest.fa[side])


def test_standard_fk_preserves_sewn_panel_channels(drawings,tmp_path):
    f,views=drawings;dv=views[2]
    raw=rig.view_document(f.spec,f,dv,tmp_path/'galwah.svg',tmp_path)
    solver=ViewSolver(f,dv.view,raw,rig.PX_PER_CM)
    frames=_solve_frames(motion_library(f)['walk'],solver)
    for p in frames:
        for bone in PANEL_BONES:
            for channel in ('x','y','scale_y'):
                assert math.isfinite(p[f'bone.{bone}.{channel}'])


@pytest.mark.parametrize('view', VIEWS, ids=lambda v:v.key)
def test_bald_head_is_independent_of_hair(view):
    from ambition_sprite2d_renderer.experiments.galwah_chargen import cartoon_head as h
    f=build(character_spec()); ctx=make_ctx(f,view,Canvas(1.,(0.,0.)))
    parts={p.name:p for p in head_parts(ctx,[],view_joints(f,view))}
    k=VectorKit(f'galwah-{view.key}-legacy')
    if view.key.startswith('back'):
        bald=h.rear_head(k,view.key)
    else:
        painter={'front':h.front_painters,'front_3q':h.oblique_painters,'side':h.side_painters}[view.key]
        bald=painter(k)[0]()
    hair=h.hair_art(k,view.key)
    # The skull is complete before any hair geometry is evaluated. Both
    # use ordinary editable vector art, independently bound to the head.
    assert parts['head'].els[0].xml==bald
    assert parts['head_hair'].els[0].xml==hair
    assert parts['head_hair'].els[0].transform==parts['head'].els[0].transform
    assert '#'+''.join(f'{v:02x}' for v in legacy.HAIR[:3]) not in bald
