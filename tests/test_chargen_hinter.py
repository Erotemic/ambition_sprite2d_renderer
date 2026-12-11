"""Native Hinter, a contrasting shirt collar, and safe relaxed gestures."""
from dataclasses import replace
import json
import math
import xml.etree.ElementTree as ET

import pytest

from ambition_sprite2d_renderer.chargen import extras, face, rig, spec
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import add3
from ambition_sprite2d_renderer.chargen.motion import pose_at
from ambition_sprite2d_renderer.chargen.pose3d import RestFrame, solve_reachable3
from ambition_sprite2d_renderer.chargen.svgout import SvgFragment
from ambition_sprite2d_renderer.experiments.hinter_chargen.__main__ import character_spec, motion_library
from ambition_sprite2d_renderer.experiments.hinter_chargen.cartoon_head import head_parts


def test_contrasting_sweater_collar_spec():
    s = character_spec()
    assert spec.CharacterSpec.from_json(s.to_json()) == s
    assert s.outfit.shirt_collar_color == '#f4f2ec'
    legacy = replace(s, outfit=replace(s.outfit, shirt_collar_color=''))
    assert 'shirt_collar_color' not in json.loads(legacy.to_json())['outfit']
    assert spec.CharacterSpec.from_json(legacy.to_json()) == legacy
    assert spec.Outfit().shirt_collar_color == ''
    for outfit in (replace(s.outfit, top='shirt'), replace(s.outfit, neckline='crew')):
        assert any('requires a collared sweater' in e for e in spec.validate(replace(s, outfit=outfit)))
    assert any('shirt_collar_color' in e for e in spec.validate(replace(s, outfit=replace(s.outfit, shirt_collar_color='red'))))


def test_native_views_and_face_channels():
    s = character_spec()
    with extras.using(head=head_parts):
        _, views = rig.draw_views(s)
        _, default_views = rig.draw_views(replace(s, outfit=replace(s.outfit, shirt_collar_color='')))
    assert len(views) == 5
    for dv, default in zip(views, default_views):
        parts = {p.name:p for p in dv.parts}
        old_parts = {p.name:p for p in default.parts}
        assert parts['head'].bone == 'head'
        assert 'neck_upper' in parts
        assert parts['torso__top'].feature == 'top:sweater'
        # The only art affected by the option is the torso's collar.
        assert parts.keys() == old_parts.keys()
        assert parts['torso__top'].els != old_parts['torso__top'].els
        for name, part in parts.items():
            if name != 'torso__top':
                assert part.els == old_parts[name].els
        if dv.view.key.startswith('back'):
            assert not any(name.startswith('face_') for name in parts)
        else:
            for name in face.FACES:
                for n in (face.eyes_part(name),face.brows_part(name)):
                    assert parts[n].opacity == n+'_vis'
                    assert parts[n].opacity_default == int(name == 'neutral')
            for name in face.TALKING:
                for vis in face.VISEMES:
                    n=face.mouth_part(name,vis)
                    assert parts[n].opacity_default == int((name,vis) == ('neutral','rest'))
            assert parts['face_blink'].opacity == 'face_blink_vis'
        for p in dv.parts:
            if p.bone == 'head' and p.name != 'neck_upper':
                for frag in p.els:
                    assert isinstance(frag, SvgFragment)
                    assert ET.fromstring('<g>'+frag.xml+'</g>').find('.//image') is None


@pytest.mark.parametrize('name',['idle','think','talk','walk'])
def test_social_pose_preserves_arm_lengths_and_stays_below_face(name):
    f = build(character_spec()); rest = RestFrame(f); clip = motion_library(f)[name]
    for i in range(32):
        p = pose_at(clip,i/32.,rest)
        for side,h in p.hands.items():
            shoulder=f.joints[side+'_shoulder']
            elbow,end=solve_reachable3(shoulder,add3(shoulder,h.at),rest.ua[side],rest.fa[side],h.pole)
            assert end[1] > shoulder[1]
            assert math.dist(shoulder,elbow) == pytest.approx(rest.ua[side])
            assert math.dist(elbow,end) == pytest.approx(rest.fa[side])
