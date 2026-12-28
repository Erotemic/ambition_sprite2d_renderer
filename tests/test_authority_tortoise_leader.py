"""Tortoise anatomy must be independent of the Gate Authority wardrobe."""
import math

import pytest

from ambition_sprite2d_renderer.chargen import extras, spec as S, species
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, VISEMES, eyes_part, mouth_part
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.chargen.tortoise import Carapace, scutes, elder_posture
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


def test_tortoise_is_a_reusable_species():
    assert S.SPECIES == species.SPECIES
    for base in ('average_male', 'slim_female', 'heavy_male'):
        s = S.generate(base, 4, {'head': {'species': 'tortoise'}})
        assert S.validate(s) == []
        assert s.palette.skin in species.COATS['tortoise']
        assert S.CharacterSpec.from_json(s.to_json()) == s
        fig = build(s)
        assert fig.model.ears == fig.model.hair == 'none'
        shell = Carapace.fit(fig)
        assert shell.rx > 0 and shell.ry > 0 and shell.rz > 0
        assert shell.point(0., 0.)[2] < fig.torso.point(180., fig.y_waist)[2]
        for v in (-.9, -.4, 0., .5, .9):
            a, b = shell.point(-50., v), shell.point(50., v)
            assert a == pytest.approx((-b[0], b[1], b[2]))


def test_carapace_geometry_and_visibility():
    f = build(S.generate('heavy_male', 4, {'head': {'species': 'tortoise'}}))
    shell = Carapace.fit(f)
    assert shell.facing_limit(VIEW_BY_KEY['front']) == pytest.approx(-90.)
    assert shell.facing_limit(VIEW_BY_KEY['side']) == pytest.approx(0.)
    assert shell.facing_limit(VIEW_BY_KEY['back']) == pytest.approx(90.)
    for band, _, cell in scutes():
        assert len(cell) >= 4
        for a, v in cell:
            x, y, z = p = shell.point(a, v)
            assert all(math.isfinite(c) for c in p)
            assert (x/shell.rx)**2 + ((y-shell.cy)/shell.ry)**2 + ((z-shell.z0)/shell.rz)**2 == pytest.approx(1.)
    assert len([cell for band, _, cell in scutes() if band == 0]) == 5


@pytest.fixture(scope='module')
def leader():
    s, g = townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_tortoise_leader.chargen.yaml')
    with extras.using(*gear_parts(g['gear'])):
        fig, drawn = draw_views(s)
    return s, g, fig, drawn


def test_shell_and_face_rig_bindings(leader, tmp_path):
    s, g, fig, drawn = leader
    assert S.validate(s) == []
    assert [dv.view.key for dv in drawn] == [v.key for v in VIEWS]
    for dv in drawn:
        parts = {p.name: p for p in dv.parts}
        raw = view_document(s, fig, dv, tmp_path/'body.svg', tmp_path)
        bindings = {p['name']: p for p in raw['parts']}
        shell = bindings['tortoise_carapace']
        assert shell['bone'] == 'torso'
        assert not shell.get('depth_group')
        if dv.view.c < -.25:
            assert shell['z'] > parts['torso__outer'].z
        else:
            assert shell['z'] < parts['torso'].z
        assert parts['head'].bone == 'head'
        assert 'state_collar' not in parts
        assert 'near_arm_u_state_regalia' not in parts
        if dv.view.key in ('front', 'front_3q', 'side'):
            assert parts['elder_woven_facing'].bone == 'torso'
        elif 'elder_woven_facing' in parts:
            assert parts['elder_woven_facing'].bone == 'torso'
        if dv.view.c >= -.01:
            for emotion in EMOTIONS:
                assert parts[eyes_part(emotion)].opacity == eyes_part(emotion)+'_vis'
                for vis in VISEMES:
                    key = mouth_part(emotion, vis)
                    assert parts[key].opacity == key+'_vis'
                    assert bindings[key]['bone'] == 'head'
            assert parts['face_blink'].opacity == 'face_blink_vis'
        elif dv.view.key == 'back':
            assert not any(p.name.startswith('face_eyes') for p in dv.parts)
        for depth in ('near','far'):
            for seg in ('u','l'):
                bone = f'{depth}_arm_{seg}'
                assert bindings[bone+'_elder_braid']['depth_group'] == bone
        for bone in ('outer_drape_front','outer_drape_back'):
            assert parts[bone+'__outer'].attachment[0] == 'pelvis'


def test_shell_exists_without_ceremonial_gear():
    s = S.generate('average_male', 4, {'head': {'species': 'tortoise'}})
    _, drawn = draw_views(s, [VIEW_BY_KEY['back']])
    assert any(p.name == 'tortoise_carapace' and p.bone == 'torso' for p in drawn[0].parts)
    assert not any(p.name.startswith('state_') for p in drawn[0].parts)


def test_aged_neck_socket_and_upright_posture():
    from ambition_sprite2d_renderer.chargen.motion import build_library
    young = build(S.generate('heavy_male', 4, {'head': {'species': 'tortoise'}, 'body': {'age': .2}}))
    old = build(S.generate('heavy_male', 4, {'head': {'species': 'tortoise'}, 'body': {'age': 1.}}))
    assert old.neck_top.cz/old.hh > young.neck_top.cz/young.hh
    assert old.joints['neck'] == (0., old.neck_top.y, old.neck_top.cz)
    for fig in (young, old):
        head = fig.skull.section(fig.neck_top.y)
        neck = fig.neck_top
        assert neck.rx < head.rx
        assert neck.cz + neck.rzf < head.cz + head.rzf
        assert neck.cz - neck.rzb > head.cz - head.rzb
    lib = build_library(young)
    aged = elder_posture(old, lib)
    assert elder_posture(young, lib)['idle'] is lib['idle']
    for name in ('idle', 'walk', 'talk'):
        assert aged[name].frames == lib[name].frames
        assert aged[name].contacts == lib[name].contacts
        for (t, before), (u, after) in zip(lib[name].keys, aged[name].keys):
            assert t == u and before.feet == after.feet and before.root == after.root
            assert after.lean == pytest.approx(before.lean + 8.)
            assert after.head[0] == pytest.approx(before.head[0] - 5.2)
    assert aged['jump'] is lib['jump']
    assert aged['attack_side'] is lib['attack_side']
