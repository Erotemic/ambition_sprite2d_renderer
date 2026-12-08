"""High Registrar's dress and optional folio use the shared articulated rig."""
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.chargen import extras
from ambition_sprite2d_renderer.chargen.face import expression_palette
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, one_sided, view_document
from ambition_sprite2d_renderer.chargen.spec import validate
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts


@pytest.fixture(scope='module')
def registrar():
    spec, game = townsfolk.load(townsfolk.SPECS/'authority_high_registrar.chargen.yaml')
    views = [*VIEWS, replace(VIEW_BY_KEY['side'], mirrored=True)]
    with extras.using(*gear_parts(game['gear'])):
        fig, drawn = draw_views(spec, views)
    return spec, game, fig, drawn


def test_distinct_recipe_and_expression(registrar):
    spec, game, _, drawn = registrar
    old, old_game = townsfolk.load(townsfolk.SPECS/'authority_registrar.chargen.yaml')
    assert not validate(spec)
    assert game['character_id'] == 'npc_authority_high_registrar'
    assert old_game['character_id'] == 'npc_authority_registrar'
    assert old.name != spec.name
    assert 'authority_high_registrar' in townsfolk.TARGETS
    assert expression_palette(spec.face.expression_profile)['neutral'].smile < 0
    assert one_sided(spec)
    assert [dv.view.key for dv in drawn[:5]] == [v.key for v in VIEWS]


def test_folio_attachment_and_mirror(registrar, tmp_path):
    spec, _, fig, drawn = registrar
    for dv in drawn:
        parts = {p.name:p for p in dv.parts}
        book = parts['manifest_folio']
        depth = 'far' if dv.view.mirrored else 'near'
        assert book.els
        assert book.bone == f'{depth}_grip'
        assert book.opacity == f'{depth}_hand_vis'
        assert book.opacity_default == 1
        assert book.z < parts[f'{depth}_hand'].z
        raw = view_document(spec, fig, dv, tmp_path/'registrar.svg', tmp_path)
        bindings = {p['name']:p for p in raw['parts']}
        assert bindings[book.name]['depth_group'] == f'{depth}_grip'
        for depth in ('near','far'):
            for seg in ('u','l'):
                bone=f'{depth}_arm_{seg}'
                name=bone+'_registrar_trim'
                assert parts[name].bone == bone
                assert bindings[name]['depth_group'] == bone
            assert bindings[f'{depth}_skirt__outer']['depth_group'] == f'{depth}_leg_u:skirt_outer'
        assert parts['registrar_facings'].bone == 'torso'
        assert parts['registrar_collar'].bone == 'torso'


def test_folio_is_optional_and_changes_physical_view(registrar):
    spec, game, _, drawn = registrar
    with extras.using(*gear_parts([name for name in game['gear'] if name != 'authority_manifest_folio'])):
        _, without = draw_views(spec, [VIEW_BY_KEY['side']])
    assert 'manifest_folio' not in {p.name for p in without[0].parts}
    front, back = (next(p for p in dv.parts if p.name == 'manifest_folio') for dv in (drawn[0],drawn[4]))
    assert front.els != back.els
