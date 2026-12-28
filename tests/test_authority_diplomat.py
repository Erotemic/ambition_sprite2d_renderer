"""Diplomatic dress is reusable fitted chargen art, with articulated trim."""
from copy import deepcopy

import pytest

from ambition_sprite2d_renderer.chargen import extras
from ambition_sprite2d_renderer.chargen.face import expression_palette
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import validate
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


@pytest.fixture(scope='module')
def character():
    spec, game = townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_diplomatic_commissioner.chargen.yaml')
    with extras.using(*gear_parts(game['gear'])):
        fig, drawn = draw_views(spec)
    return spec, game, fig, drawn


def test_recipe_and_expression(character):
    spec, game, _, drawn = character
    assert not validate(spec)
    assert game['character_id'] == 'npc_authority_diplomatic_commissioner'
    assert 'authority_diplomatic_commissioner' in townsfolk.TARGETS
    assert expression_palette(spec.face.expression_profile)['neutral'].smile > .5
    assert [dv.view.key for dv in drawn] == [v.key for v in VIEWS]


def test_dress_attachment_and_depth_groups(character, tmp_path):
    spec, _, fig, drawn = character
    for dv in drawn:
        parts = {p.name: p for p in dv.parts}
        for name, bone in (('diplomatic_stole','torso'), ('diplomatic_girdle','torso'), ('woven_headband','head')):
            assert parts[name].bone == bone
            assert parts[name].els
        raw = view_document(spec, fig, dv, tmp_path/'diplomat.svg', tmp_path)
        bindings = {p['name']: p for p in raw['parts']}
        for depth in ('near','far'):
            for seg in ('u','l'):
                bone = f'{depth}_arm_{seg}'
                name = bone+'_diplomatic_trim'
                assert parts[name].bone == bone
                assert bindings[name]['depth_group'] == bone
            assert bindings[f'{depth}_skirt__outer']['depth_group'] == f'{depth}_leg_u:skirt_outer'
            assert bindings[f'{depth}_skirt__legwear']['depth_group'] == f'{depth}_leg_u:skirt_legwear'


def test_woven_finish_is_optional_and_changes_panel_art(character):
    spec, game, _, drawn = character
    assert spec.outfit.outer_finish == 'woven_delta'
    plain = deepcopy(spec)
    plain.outfit.outer_finish = 'plain'
    assert not validate(plain)
    with extras.using(*gear_parts(game['gear'])):
        _, views = draw_views(plain,VIEWS[:2])
    a = {p.name:p for p in drawn[1].parts}
    b = {p.name:p for p in views[1].parts}
    for name in ('near_skirt__outer','far_skirt__outer'):
        assert a[name].bone == b[name].bone
        assert a[name].els != b[name].els
    assert a['woven_headband'].els == b['woven_headband'].els
