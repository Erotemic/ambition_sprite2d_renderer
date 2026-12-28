"""Reusable cephalopod anatomy and standard chargen publication contracts."""
import math

import pytest

from ambition_sprite2d_renderer.chargen import extras, spec as S, species
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.cephalopod import arm_axes
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, VISEMES, mouth_part, eyes_part, with_viseme
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


def test_species_is_reusable():
    assert S.SPECIES == species.SPECIES
    for base in ('average_male', 'slim_female', 'heavy_male'):
        s=S.generate(base, 4, {'head': {'species': 'cephalopod'}})
        assert S.validate(s)==[]
        assert s.palette.skin in species.COATS['cephalopod']
        assert S.CharacterSpec.from_json(s.to_json())==s
        fig=build(s)
        assert fig.model.ears==fig.model.hair=='none'


def test_oral_arms_keep_their_roots_and_link_lengths():
    fig=build(S.generate('average_male', 4, {'head': {'species': 'cephalopod'}}))
    neutral=list(arm_axes(fig,EMOTIONS['neutral']))
    assert len(neutral)==8
    for e in EMOTIONS.values():
        for vis in VISEMES:
            axes=list(arm_axes(fig,with_viseme(e,vis)))
            for (pair,sign,axis),(p,s,rest) in zip(axes,neutral):
                assert (pair,sign)==(p,s)
                assert axis[0]==rest[0]
                assert len(axis)==len(rest)
                assert [math.dist(a,b) for a,b in zip(axis,axis[1:])]==pytest.approx([math.dist(a,b) for a,b in zip(rest,rest[1:])])
                assert all(math.isfinite(c) for point in axis for c in point)
            for left,right in zip(axes[::2],axes[1::2]):
                for a,b in zip(left[2],right[2]):
                    assert a==pytest.approx((-b[0],b[1],b[2]))
    assert list(arm_axes(fig,EMOTIONS['surprised']))!=neutral


@pytest.fixture(scope='module')
def leader():
    s,g=townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_cephalopod_leader.chargen.yaml')
    with extras.using(*gear_parts(g['gear'])):
        fig,drawn=draw_views(s)
    return s,g,fig,drawn


def test_expression_channels_and_rig_parts(leader,tmp_path):
    s,g,fig,drawn=leader
    assert S.validate(s)==[]
    assert [dv.view.key for dv in drawn]==[v.key for v in VIEWS]
    for dv in drawn:
        parts={p.name:p for p in dv.parts}
        assert len(parts)==len(dv.parts)
        assert parts['head'].bone=='head'
        raw=view_document(s,fig,dv,tmp_path/'cephalopod.svg',tmp_path)
        bindings={p['name']:p for p in raw['parts']}
        if dv.view.c>=-.01:
            for e in EMOTIONS:
                assert parts[eyes_part(e)].opacity==eyes_part(e)+'_vis'
                for v in VISEMES:
                    key=mouth_part(e,v)
                    assert parts[key].opacity==key+'_vis'
                    assert bindings[key]['bone']=='head'
                    if key+'_far' in parts:
                        assert parts[key+'_far'].opacity==parts[key].opacity
                        assert parts[key+'_far'].z<parts['head'].z<parts[key].z
        if dv.view.key=='back':
            # Rearward parts still exist, but are occluded by the torso/head.
            mouth = [p for p in dv.parts if p.name.startswith('face_mouth')]
            assert mouth and max(p.z for p in mouth) < parts['torso'].z
            assert not any(p.name.startswith('face_eyes') for p in dv.parts)
        for side in ('near','far'):
            for seg in ('u','l'):
                bone=f'{side}_arm_{seg}'
                assert bindings[bone+'_state_regalia']['depth_group']==bone
                assert bindings[bone+'_council_braid']['depth_group']==bone
        for bone in ('outer_drape_front','outer_drape_back'):
            assert parts[bone+'__outer'].attachment[0]=='pelvis'
