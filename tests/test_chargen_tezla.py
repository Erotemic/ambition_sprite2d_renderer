"""Tezla's custom clothes and head use the shared character rig."""
from copy import deepcopy

from ambition_sprite2d_renderer.chargen import overlay
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views
from dataclasses import replace
import pytest
from ambition_sprite2d_renderer.targets.characters.townsfolk import SPECS, load, publication_rows


def test_tezla_overlay_contract():
    spec, game = load(SPECS / 'science_nikobolt.chargen.yaml')
    assert spec.body.height_cm == 188
    assert game['character_id'] == 'npc_science_nikobolt'
    assert game['rows'] == 'full'
    assert {'idle', 'talk', 'walk', 'attack_side', 'item_hold'} <= set(publication_rows(game))
    art = overlay.load(spec.overlay)
    assert set(art.cells) == {v.key for v in VIEWS} | {'front~mirrored', 'front_3q~mirrored', 'side~mirrored'}
    for groups in art.cells.values():
        assert not {'near_hand', 'far_hand', 'near_hand_open', 'far_hand_open'} & {g.part for g in groups}
        assert not any(g.part.startswith(('face_eyes__', 'face_brows__', 'face_mouth__')) for g in groups)


@pytest.mark.parametrize("view", [VIEWS[0], VIEWS[1], VIEWS[2], VIEWS[3], VIEWS[4],
                                  replace(VIEWS[1], mirrored=True)],
                         ids=lambda view: view.key + ("_mirror" if view.mirrored else ""))
def test_tezla_overlay_parts_follow_existing_bones(view):
    spec, _ = load(SPECS / "science_nikobolt.chargen.yaml")
    plain = deepcopy(spec)
    plain.overlay = ''
    _, drawn = draw_views(spec, (view,))
    _, base = draw_views(plain, (view,))
    for dv, original in zip(drawn, base):
        parts = {p.name: p for p in dv.parts}
        reference = {p.name: p for p in original.parts}
        assert dv.joints == original.joints
        for side in ('near', 'far'):
            for name in (side + '_hand', side + '_hand_open'):
                assert parts[name].els == reference[name].els
                assert parts[name].bone == reference[name].bone
            for name in (side + '_arm_l__outer', side + '_leg_l__legwear', side + '_foot__footwear'):
                assert parts[name + '__overlay'].bone == parts[name].bone
                assert parts[name + '__overlay'].z >= parts[name].z
        if dv.view.key in ('front', 'front_3q', 'side'):
            for name in ('face_eyes__neutral', 'face_eyes__happy', 'face_mouth__neutral__rest', 'face_mouth__neutral__a'):
                assert name in parts
                assert parts[name].bone == 'head'
                assert parts[name].els == reference[name].els
