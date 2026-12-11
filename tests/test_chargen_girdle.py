"""Native Girdle and reusable tailored-suit authoring contracts."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import hairdesign, spec
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, add3
from ambition_sprite2d_renderer.chargen.rig import draw_views
from ambition_sprite2d_renderer.chargen.suit import jacket_opening
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.experiments.girdle_chargen.__main__ import character_spec, motion_library


def test_optional_authoring_fields_roundtrip_and_default_serialization():
    g=character_spec()
    assert spec.CharacterSpec.from_json(g.to_json()) == g
    default=spec.CharacterSpec().to_dict()
    assert 'hairline_recession' not in default['hair']
    assert 'eyewear_color' not in default['outfit']
    assert 'eyewear_weight' not in default['outfit']
    assert spec.validate(replace(g,hair=replace(g.hair,hairline_recession=.3)))
    assert spec.validate(replace(g,outfit=replace(g.outfit,eyewear_weight=3.)))


def test_hairline_recession_changes_only_front_and_preserves_rig():
    s=character_spec(); g=build(s)
    old=build(replace(s,hair=replace(s.hair,hairline_recession=0.)))
    assert old.joints == g.joints
    for a in (-20.,0.,20.):
        assert hairdesign.hairline(g,'slicked_back',a)<hairdesign.hairline(old,'slicked_back',a)
    for a in (-180.,-90.,90.,180.):
        assert hairdesign.hairline(g,'slicked_back',a)==hairdesign.hairline(old,'slicked_back',a)


@pytest.mark.parametrize('base,waist', [('slim_male',.86),('heavy_male',1.3),('average_female',1.05)])
def test_suit_closure_and_inset_on_different_body_shapes(base,waist):
    s=character_spec(); g=build(replace(s,base=base,body=replace(s.body,waist=waist)))
    ctx=make_ctx(g,VIEWS[0],Canvas(1.,(0.,0.)))
    shell=outer_shell(ctx); edge=jacket_opening(g,shell)
    assert edge(g.y_chest)>edge(g.y_belt)+3.
    assert edge(g.y_crotch)>edge(g.y_belt)
    for y in (g.y_chest,g.y_belt,g.y_crotch):
        x=shell.point(edge(y),y)[0]
        inset=.5*g.k
        assert shell.point(edge(y,inset),y)[0]-x==pytest.approx(inset,abs=.01*g.k)


def test_waistcoat_and_tie_use_same_wardrobe_feature():
    _,drawn=draw_views(character_spec(),VIEWS[:2])
    for d in drawn:
        parts={p.name:p for p in d.parts}
        for key in ('torso__suit_tie','torso__suit_waistcoat','torso__outer'):
            assert parts[key].feature=='outer:jacket'
            assert parts[key].bone=='torso'
            assert parts[key].els
        assert parts['torso__suit_tie'].z < parts['torso__suit_waistcoat'].z < parts['torso__outer'].z
        assert not any(p.name.startswith('outer_') and p.bone.startswith('leg') for p in d.parts)


def test_idle_and_walk_maintain_posterior_hand_targets():
    g=build(character_spec()); clips=motion_library(g)
    idle=clips['idle']; assert idle.keys[0][1].hands==idle.keys[-1][1].hands
    for name in ('idle','walk','talk'):
        for _,p in clips[name].keys:
            assert p.extra['geometric_arm_depth']==1.
            for side,hand in p.hands.items():
                assert math.isfinite(math.dist(hand.at,(0.,0.,0.)))
                if name=='walk' or side=='left':
                    shoulder=g.joints[side+'_shoulder']
                    assert add3(shoulder,hand.at)[2]<shoulder[2]


@pytest.mark.parametrize('view', VIEWS, ids=lambda v:v.key)
def test_authored_head_uses_native_face_channels_and_neck_mount(view):
    import xml.etree.ElementTree as ET
    from ambition_sprite2d_renderer.chargen import face
    from ambition_sprite2d_renderer.chargen.draw import view_joints
    from ambition_sprite2d_renderer.chargen.drawkit import Part
    from ambition_sprite2d_renderer.chargen.svgout import SvgFragment
    from ambition_sprite2d_renderer.experiments.girdle_chargen.cartoon_head import head_parts
    f=build(character_spec()); ctx=make_ctx(f,view,Canvas(1.,(0.,0.)))
    neck=Part('neck_upper','head',30,[],'Neck')
    unwanted=Part('old_head','head',50,[],'Default head')
    parts={p.name:p for p in head_parts(ctx,[neck,unwanted],view_joints(f,view))}
    assert parts['neck_upper'] is neck and 'old_head' not in parts
    assert parts['head'].bone=='head'
    seen=set();transforms=set()
    for p in parts.values():
        for frag in p.els:
            assert isinstance(frag,SvgFragment)
            transforms.add(frag.transform)
            root=ET.fromstring('<g>'+frag.xml+'</g>')
            assert not root.findall('.//image')
            ids={e.get('id') for e in root.iter() if e.get('id')}
            assert not seen.intersection(ids);seen.update(ids)
    assert len(transforms)==1
    if view.key.startswith('back'):
        assert not any(k.startswith('face_') for k in parts)
    else:
        for name in face.FACES:
            for fn in (face.eyes_part,face.brows_part):
                k=fn(name);assert parts[k].opacity==k+'_vis'
                assert parts[k].opacity_default==int(name=='neutral')
        for name in face.TALKING:
            for vis in face.VISEMES:
                k=face.mouth_part(name,vis);assert parts[k].opacity==k+'_vis'
                assert parts[k].opacity_default==int((name,vis)==('neutral','rest'))
        assert parts['face_blink'].z < parts['glasses'].z
        assert parts[face.brows_part('neutral')].els != parts[face.brows_part('look_up')].els
        assert parts[face.mouth_part('neutral','rest')].els != parts[face.mouth_part('neutral','a')].els


def test_talk_emphasis_preserves_requested_emotions():
    from ambition_sprite2d_renderer.chargen.face import brows_part, mouth_part
    lib=motion_library(build(character_spec()))
    talk=[p.face for _,p in lib['talk'].keys]
    assert any(p.get(brows_part('look_up')+'_vis')==1. for p in talk)
    assert any(p.get(brows_part('determined')+'_vis')==1. for p in talk)
    assert any(p.get(mouth_part('neutral','a')+'_vis')==1. for p in talk)
    assert all(p.face.get(brows_part('angry')+'_vis')==1. for _,p in lib['talk_angry'].keys)


def test_forward_head_reuses_legacy_painter_and_neutral_marks():
    from ambition_sprite2d_renderer.chargen import face
    from ambition_sprite2d_renderer.chargen.draw import view_joints
    from ambition_sprite2d_renderer.chargen.legacy_vector import VectorKit
    from ambition_sprite2d_renderer.experiments.girdle_chargen.cartoon_head import head_parts
    from ambition_sprite2d_renderer.targets.characters import girdle as legacy
    g=build(character_spec()); view=VIEWS[1]
    ctx=make_ctx(g,view,Canvas(1.,(0.,0.)))
    parts={p.name:p for p in head_parts(ctx,[],view_joints(g,view))}
    kit=VectorKit('girdle-front_3q-legacy')
    eyes,brows,mouth=legacy.face_painters(kit)
    # Compare to the source recipe, not a golden pixel snapshot or a second
    # independently tuned set of Girdle coordinates.
    assert parts['head'].els[0].xml==legacy._head(kit)
    assert parts['glasses'].els[0].xml==legacy._glasses(kit)
    assert parts[face.eyes_part('neutral')].els[0].xml==eyes('open')
    assert parts[face.brows_part('neutral')].els[0].xml==brows(0)
    assert parts[face.mouth_part('neutral','rest')].els[0].xml==mouth('flat')


@pytest.mark.parametrize('name', ['idle','idle_side','idle_back','think'])
def test_quiet_clips_keep_clasp_clear_of_head_throughout_interpolation(name):
    """Guard against the previously intersecting hand-to-face reach.

    Check the entire interpolated cycle, including the original 11/32,
    13/32 and 17/32 review frames, not only the authored keys.
    """
    from ambition_sprite2d_renderer.chargen.motion import pose_at
    from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, solve_reachable3
    from ambition_sprite2d_renderer.chargen.geometry import norm3, sub3, scale3
    f=build(character_spec()); rest=RestFrame(f); lib=motion_library(f)
    clip=lib[name]; quiet=lib['idle'].keys[0][1].hands
    for i in range(128):
        p=pose_at(clip,i/128,rest)
        for side,hand in p.hands.items():
            assert hand.at == pytest.approx(quiet[side].at)
            assert norm3(hand.pole) == pytest.approx(norm3(quiet[side].pole))
            assert hand.wrist == pytest.approx(quiet[side].wrist)
            shoulder=f.joints[side+'_shoulder']
            elbow,wrist=solve_reachable3(shoulder,add3(shoulder,hand.at),
                    rest.ua[side],rest.fa[side],hand.pole)
            length=math.dist(f.joints[side+'_wrist'],f.joints[side+'_handtip'])
            tip=add3(wrist,scale3(norm3(sub3(wrist,elbow)),length))
            assert min(elbow[1],wrist[1],tip[1])>shoulder[1]
            assert math.dist(elbow,shoulder)==pytest.approx(rest.ua[side])
            assert math.dist(wrist,elbow)==pytest.approx(rest.fa[side])
    assert any(p.face!=clip.keys[0][1].face for _,p in clip.keys)


def test_peak_talk_rear_view_has_distal_arm_drop():
    """At the flagged talk 6/16 pose the wrist no longer turns inward/up."""
    from ambition_sprite2d_renderer.chargen.motion import pose_at
    from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, solve_reachable3
    f=build(character_spec()); rest=RestFrame(f)
    clip=motion_library(f)['talk']; shoulder=f.joints['right_shoulder']
    pose=pose_at(clip,5/16,rest); hand=pose.hands['right']
    e,w=solve_reachable3(shoulder,add3(shoulder,hand.at),
                         rest.ua['right'],rest.fa['right'],hand.pole)
    a,b=VIEWS[-1].project(e),VIEWS[-1].project(w)
    assert b[1]-a[1]>.05*f.hh
    assert abs(b[0]-a[0])<.05*f.hh
