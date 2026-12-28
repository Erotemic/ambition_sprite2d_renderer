"""High Registrar's dress and optional folio use the shared articulated rig."""
from dataclasses import replace
from itertools import product

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import ordered_parts
from ambition_sprite2d_renderer.chargen import extras
from ambition_sprite2d_renderer.chargen.draw import grip_point
from ambition_sprite2d_renderer.chargen.face import expression_palette
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, one_sided, view_document
from ambition_sprite2d_renderer.chargen.spec import validate
from ambition_sprite2d_renderer.targets.characters import townsfolk
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import gear_parts
from ambition_sprite2d_renderer.targets.characters._authority_leadership import (
    _folio_geometry, _FOLIO_X, _FOLIO_Y, _FOLIO_D,
)


@pytest.fixture(scope='module')
def registrar():
    spec, game = townsfolk.load(townsfolk.SPECS.parent/'lineage_variants/gate_administration/authority_high_registrar.chargen.yaml')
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
        group = f'{depth}_grip'
        hand = f'{depth}_hand'
        assert bindings[book.name]['depth_group'] == bindings[hand]['depth_group'] == group
        # Animated group depth must not reverse the local book/hand order.
        for z in (-100.,100.):
            names = [p['name'] for p in ordered_parts(raw['parts'], {f'depth_group.{group}.z': z})]
            assert names.index(book.name) < names.index(hand)
            assert (names.index(hand) < names.index('torso')) == (z < 0.)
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


def test_folio_cover_clears_wrist_in_both_facings(registrar):
    _, _, fig, _ = registrar
    for view in [*VIEWS, *(replace(v, mirrored=True) for v in VIEWS)]:
        side, _, point = _folio_geometry(fig, view)
        assert point(_FOLIO_X[0]+3., _FOLIO_Y[0]+1.5, 0.) == pytest.approx(grip_point(fig,side))
        wrist_y = view.project(fig.joints[f'{side}_wrist'])[1]
        # All cover vertices must be distal to the wrist in the authored
        # view. This is why changing z alone cannot repair the old grasp.
        cover_top = min(view.project(point(*corner))[1]
                        for corner in product(_FOLIO_X, _FOLIO_Y, _FOLIO_D))
        assert cover_top > wrist_y + .5*fig.k, (view.key,view.mirrored)
