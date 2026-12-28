"""Reusable elephant anatomy and high ceremonial dress."""
import math

import pytest

from ambition_sprite2d_renderer.chargen import extras, spec as S, species
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.elephant import ear_point, trunk_axis, tusk_axis
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, VISEMES, mouth_part
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


def test_reusable_species():
    assert S.SPECIES == species.SPECIES
    for base in ('average_male', 'slim_female', 'heavy_male'):
        s = S.generate(base, 4, {'head': {'species': 'elephant'}})
        assert s.palette.skin in species.COATS['elephant']
        assert S.validate(s) == []
        assert S.CharacterSpec.from_json(s.to_json()) == s
        assert build(s).model.ears == build(s).model.hair == 'none'


def test_spatial_anatomy():
    fig=build(S.generate('heavy_male',5,{'head':{'species':'elephant'}}))
    neutral=trunk_axis(fig, EMOTIONS['neutral'])
    for e in EMOTIONS.values():
        axis=trunk_axis(fig,e)
        assert axis[0]==neutral[0]
        assert len(axis)==len(neutral)
        assert [math.dist(a,b) for a,b in zip(axis,axis[1:])]==pytest.approx([math.dist(a,b) for a,b in zip(neutral,neutral[1:])])
    assert trunk_axis(fig,EMOTIONS['surprised'])!=neutral
    for a,b in zip(tusk_axis(fig,-1),tusk_axis(fig,1)):
        assert a==pytest.approx((-b[0],b[1],b[2]))
    for u,v in ((.1,.2),(.65,.4),(.35,.9)):
        a,b=ear_point(fig,-1,u,v),ear_point(fig,1,u,v)
        assert a==pytest.approx((-b[0],b[1],b[2]))


@pytest.fixture(scope='module')
def leader():
    s,g=townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_elephant_leader.chargen.yaml')
    with extras.using(*gear_parts(g['gear'])):
        fig,drawn=draw_views(s)
    return s,g,fig,drawn


def test_leader_views_and_face_channels(leader):
    s,g,fig,drawn=leader
    assert S.validate(s)==[]
    assert g['character_id']=='npc_authority_elephant_leader'
    assert 'authority_elephant_leader' in townsfolk.TARGETS
    assert [dv.view.key for dv in drawn]==[v.key for v in VIEWS]
    for dv in drawn:
        parts={p.name:p for p in dv.parts}
        for name in ('head','elephant_ear_left','elephant_ear_right','authority_state_cap'):
            assert parts[name].bone=='head'
            assert parts[name].els
        if dv.view.c>=-.01:
            for e in EMOTIONS:
                for v in VISEMES:
                    name=mouth_part(e,v)
                    assert parts[name].opacity==name+'_vis'
        if dv.view.key=='back':
            assert not any(p.name.startswith('face_mouth') for p in dv.parts)
            assert not any(p.name.startswith('elephant_tusk') for p in dv.parts)


def test_regalia_uses_articulated_rig(leader,tmp_path):
    s,g,fig,drawn=leader
    for dv in drawn:
        parts={p.name:p for p in dv.parts}
        raw=view_document(s,fig,dv,tmp_path/'elephant.svg',tmp_path)
        bindings={p['name']:p for p in raw['parts']}
        assert parts['state_mantle'].bone=='torso'
        for side in ('near','far'):
            for seg in ('u','l'):
                bone=f'{side}_arm_{seg}'
                name=bone+'_state_regalia'
                assert parts[name].bone==bone
                assert bindings[name]['depth_group']==bone
        from ambition_sprite2d_renderer.chargen.drape import PANEL_BONES
        for bone in PANEL_BONES:
            name = bone+'__outer'
            assert parts[name].bone == bone
            assert parts[name].attachment[0] == 'pelvis'
            assert 'depth_group' not in bindings[name]
        assert not any('_skirt__outer' in name or '_outer_drape' in name for name in parts)
        front_z = parts['outer_drape_front__outer'].z
        back_z = parts['outer_drape_back__outer'].z
        assert (front_z > back_z) == (dv.view.c >= 0.)

