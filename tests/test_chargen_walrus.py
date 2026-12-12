"""Walrus species and the mayor use shared head, outfit and native rig paths."""
from pathlib import Path

import pytest

from ambition_sprite2d_renderer.chargen import spec as S
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx, outfit_plan
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, with_viseme
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.headdraw import _mouth
from ambition_sprite2d_renderer.chargen.rig import draw_views
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.walrus import foot_points
from ambition_sprite2d_renderer.targets.characters.townsfolk import (
    SPECS, TARGETS, _resident_rig_options, inspection, load,
)

RECIPE = SPECS / 'magic_walrus_mayor.chargen.yaml'


def test_mayor_recipe_and_view_layers():
    spec, game = load(RECIPE)
    assert spec.name == 'Mayor Huckleberry'
    assert S.validate(spec) == []
    assert spec.head.species == 'walrus'
    assert 'magic_walrus_mayor' in TARGETS
    info = inspection(RECIPE)
    assert info['selected'] and info['visual_family'] == 'pinniped'
    with _resident_rig_options(game):
        fig, views = draw_views(spec)
    for dv in views:
        parts = {p.name: p for p in dv.parts}
        assert {'head', 'torso', 'pelvis', 'hat_top_hat', 'near_foot', 'far_foot'} <= parts.keys()
        assert all(not p.feature.startswith(('legwear:', 'footwear:')) for p in dv.parts if p.feature)
        assert 'berry_calyx' not in parts
        if dv.view.c > .35:
            assert parts['belly_berry_calyx'].bone == 'pelvis'
            assert parts['belly_berry_calyx'].z > parts['pelvis'].z
        else:
            assert 'belly_berry_calyx' not in parts
        if dv.view.c > .1:
            assert 'mayoral_chain' in parts
            assert parts['mayoral_chain'].z > parts['torso__outer'].z
            assert any(n.startswith('walrus_tusk_') for n in parts)
        if dv.view.c < -.7:
            assert not any(n.startswith(('walrus_tusk_', 'walrus_pad_', 'walrus_nose')) for n in parts)
    assert outfit_plan(fig)['outer_hem'] < fig.y_hipw
    for side in ('left', 'right'):
        sole, top, collar = foot_points(fig, side)
        assert all(p[1] == pytest.approx(fig.sole_y) for p in sole)
        assert all(p[1] <= fig.sole_y for p in top + collar)


def test_walrus_visemes_share_the_fixed_tusks():
    spec, _ = load(RECIPE)
    fig = build(spec)
    for view in VIEWS[:3]:
        ctx = make_ctx(fig, view, Canvas(2.5, (160., 580.)))
        closed, open_ = ctx.new(), ctx.new()
        _mouth(ctx, closed, with_viseme(EMOTIONS['neutral'], 'rest'))
        _mouth(ctx, open_, with_viseme(EMOTIONS['neutral'], 'a'))
        assert closed.els and open_.els and closed.els != open_.els


@pytest.mark.parametrize('family', ['standard', 'crew', 'pinniped'])
def test_walrus_species_is_not_specific_to_the_mayor(family):
    spec = S.generate('average_male', 7, {'family': family, 'head': {'species': 'walrus'},
                                         'outfit': {'hat': 'none'}})
    _, drawn = draw_views(spec)
    assert all(any(p.name == 'head' for p in dv.parts) for dv in drawn)


def test_walrus_calyx_is_optional_and_preserves_species_identity():
    spec = S.generate('average_male', 7, {'family': 'pinniped', 'head': {'species': 'walrus', 'berry_calyx': 0.}})
    _, drawn = draw_views(spec)
    assert all(not any(p.name in ('berry_calyx', 'belly_berry_calyx') for p in dv.parts) for dv in drawn)


def test_pinniped_rest_flippers_join_the_trunk_and_keep_segment_lengths():
    import math
    from ambition_sprite2d_renderer.chargen.family import family_of

    spec, _ = load(RECIPE)
    fig = build(spec)
    p = family_of(spec).body
    for side, sign in [('left', 1.), ('right', -1.)]:
        shoulder, elbow, wrist, tip = (fig.joints[f'{side}_{name}']
                                      for name in ('shoulder', 'elbow', 'wrist', 'handtip'))
        angle = sign * (70. + .5 * spec.body.rest_arm_splay)
        surface = fig.torso.point(angle, shoulder[1])
        assert math.dist(shoulder, surface) == pytest.approx(.29 * fig.arm_r[0])
        assert shoulder[1] > fig.y_sh
        assert shoulder[1] < elbow[1] < wrist[1] < tip[1]
        assert math.dist(shoulder, elbow) == pytest.approx(.172 * fig.H * spec.body.arms * p.arms)
        assert math.dist(elbow, wrist) == pytest.approx(.150 * fig.H * spec.body.arms * p.arms)
        assert math.dist(wrist, tip) == pytest.approx(.104 * fig.H * p.hand_length)
        assert tip[2] > elbow[2]


def test_head_calyx_remains_available_without_the_belly_calyx():
    spec, game = load(RECIPE)
    spec.body.berry_calyx = 0.
    spec.head.berry_calyx = 1.
    spec.outfit.hat = 'none'
    with _resident_rig_options(game):
        _, drawn = draw_views(spec)
    for dv in drawn:
        parts = {p.name: p for p in dv.parts}
        assert parts['berry_calyx'].bone == 'head'
        assert 'hat_top_hat' not in parts
        assert 'belly_berry_calyx' not in parts
