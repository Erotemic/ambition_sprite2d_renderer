"""Rear-view occlusion applies to the shared arms, clothes and held items."""
from dataclasses import replace
import copy

import pytest

from ambition_sprite2d_renderer.chargen import extras
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import draw_view, zmap_for
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, VIEWS
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.targets.characters._townsfolk_gear import calculator


@pytest.mark.parametrize('tucked', [False, True])
def test_rear_axial_depth_and_oblique_conventions(tucked):
    for view in VIEWS:
        z = zmap_for(view, tucked)
        for depth in ('near', 'far'):
            lower, upper, hand = (z[f'{depth}_arm_{part}'] for part in ('l', 'u', 'hand'))
            assert lower < upper < hand
            if view.key == 'back':
                assert max(z['near_leg_foot'], z['far_leg_foot']) < lower
                assert hand < min(z['pelvis'], z['torso'])
            elif view.key == 'front':
                assert z['torso'] < lower
            else:
                assert (lower > z['torso']) == (depth == 'near')
        assert z == zmap_for(replace(view, mirrored=True), tucked)


def test_rear_arm_clothing_and_held_prop_share_occlusion(tmp_path):
    spec = generate('average_female', 4, {'outfit': {
        'top': 'shirt', 'sleeves': 'long', 'tucked': True,
        'outer': 'coat', 'outer_length': 'knee', 'accessories': ['webbing'],
        'wardrobe': ['top:sweater'],
    }})
    with extras.using(calculator):
        fig, views = draw_views(spec, [VIEW_BY_KEY['front'], VIEW_BY_KEY['back'],
                                      replace(VIEW_BY_KEY['back'], mirrored=True)])
    for dv in views:
        parts = {p.name: p for p in dv.parts}
        trunk = [parts[n].z for n in ('torso', 'torso__top', 'torso__outer', 'torso__webbing')]
        assert parts['near_arm_l'].z < parts['calculator'].z < parts['near_hand'].z
        for depth in ('near', 'far'):
            # The same ordering is applied to skin, sleeves, alternate
            # wardrobe and hand-attached artwork, without changing pivots.
            arm = [p for p in dv.parts if p.backing_for is None and (
                p.bone.startswith(f'{depth}_arm_') or p.bone == f'{depth}_grip')]
            assert arm
            if dv.view.key == 'back':
                assert max(p.z for p in arm) < min(trunk)
                assert not any(p.backing_for and p.bone.startswith(f'{depth}_arm_') for p in dv.parts)
            else:
                assert min(p.z for p in arm) > max(trunk)
                assert parts[f'{depth}_arm_u__top_backing'].z < parts['torso'].z
        # The authored ordering survives the conversion to rig part bindings.
        doc = view_document(spec, fig, dv, tmp_path/'body.svg', tmp_path)
        bindings = {p['name']: p for p in doc['parts']}
        for p in dv.parts:
            assert bindings[p.name]['bone'] == p.bone
            assert bindings[p.name]['z'] == p.z


def _arm_part_z(parts, prefix):
    return min(p.z for p in parts if p.backing_for is None and p.bone.startswith(prefix))


def test_pose_depth_sorting_can_send_a_front_arm_behind_the_trunk():
    fig = build(generate('average_male', 7))
    for name in ('right_elbow', 'right_wrist', 'right_handtip'):
        l, y, _z = fig.joints[name]
        fig.joints[name] = (l, y, -18.0)
    parts = draw_view(fig, VIEW_BY_KEY['front'], Canvas(1.0, (0.0, 0.0)))
    torso = min(p.z for p in parts if p.name == 'torso')
    assert _arm_part_z(parts, 'near_arm_') < torso


def test_pose_depth_sorting_can_pull_a_back_arm_in_front_of_the_trunk():
    fig = build(generate('average_male', 7))
    for name in ('right_elbow', 'right_wrist', 'right_handtip'):
        l, y, _z = fig.joints[name]
        fig.joints[name] = (l, y, -18.0)
    parts = draw_view(fig, VIEW_BY_KEY['back'], Canvas(1.0, (0.0, 0.0)))
    torso = max(p.z for p in parts if p.name == 'torso')
    head = max(p.z for p in parts if p.bone == 'head')
    near = [p.z for p in parts if p.backing_for is None and (p.bone.startswith('near_arm_') or p.bone == 'near_grip')]
    assert min(near) > torso
    assert min(near) > head


def test_pose_depth_sorting_keeps_same_bone_ordering():
    spec = generate('average_female', 4, {'outfit': {
        'top': 'shirt', 'sleeves': 'long', 'tucked': True,
        'outer': 'coat', 'outer_length': 'knee', 'accessories': ['webbing'],
    }})
    with extras.using(calculator):
        fig, _views = draw_views(spec, [VIEW_BY_KEY['back']])
    posed = copy.deepcopy(fig)
    for name in ('right_elbow', 'right_wrist', 'right_handtip'):
        l, y, _z = posed.joints[name]
        posed.joints[name] = (l, y, -18.0)
    with extras.using(calculator):
        parts = draw_view(posed, VIEW_BY_KEY['back'], Canvas(1.0, (0.0, 0.0)))
    z = {p.name: p.z for p in parts}
    assert z['near_arm_l'] < z['calculator'] < z['near_hand']
    assert z['near_arm_l__outer'] < z['near_hand']


@pytest.mark.parametrize('mirrored', [False, True])
def test_rear_oblique_far_arm_behind_both_thighs(mirrored):
    spec = generate('average_male', 4, {'outfit': {
        'top': 'shirt', 'sleeves': 'long', 'bottom': 'trousers',
        'tucked': True, 'outer': 'none', 'wardrobe': ['top:sweater'],
    }})
    view = replace(VIEW_BY_KEY['back_3q'], mirrored=mirrored)
    parts = draw_view(build(spec), view, Canvas(1., (0., 0.)))
    far = [p.z for p in parts if not p.backing_for and
           (p.bone.startswith('far_arm_') or p.bone == 'far_grip')]
    legs = [p.z for p in parts if not p.backing_for and '_leg_' in p.bone]
    assert max(far) < min(legs)
    assert _arm_part_z(parts, 'near_arm_') > next(p.z for p in parts if p.name == 'torso')
