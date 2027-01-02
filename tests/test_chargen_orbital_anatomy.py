"""Keep the smooth-human brow, orbit and eyelids on one continuous face."""
from dataclasses import replace
from itertools import product
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import Expression, EMOTIONS, LOOKS
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, polygon_area
from ambition_sprite2d_renderer.chargen.headdraw import (
    _eye_geometry, _eye_shapes, _human_lid_curve, _smooth_brow_landmarks,
    _smooth_brow_ribbons,
)
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def test_brow_weight_is_hair_not_a_second_frontal_bone():
    spec = generate('broad_male', 9)
    a = build(replace(spec, face=replace(spec.face, brow_weight=.5)))
    b = build(replace(spec, face=replace(spec.face, brow_weight=1.6)))
    for f in (.29, .35, .39, .43, .47, .51):
        assert a.head.ring(a.fy(f), 72) == b.head.ring(b.fy(f), 72)


def test_orbit_depth_retains_local_control_without_denting_the_glabella():
    spec = generate('average_female', 13)
    a = build(replace(spec, face=replace(spec.face, orbit_depth=.5)))
    b = build(replace(spec, face=replace(spec.face, orbit_depth=1.5)))
    for f in (.30, a.face['brow_f'], a.face['eye_f'], .54):
        assert a.head.point(0., a.fy(f)) == b.head.point(0., b.fy(f))
    eye = a.face['eye_alpha']
    y = a.fy(a.face['eye_f'])
    assert b.head.point(eye, y)[2] < a.head.point(eye, y)[2]


def test_profile_has_no_exaggerated_brow_notch_across_identity_bounds():
    for base, slope, depth, length, weight in product(
            ('average_female', 'broad_male'), (-1., 0., 1.), (.5, 1.5),
            (.88, 1.12), (.5, 1.6)):
        fig = build(generate(base, 9, {'face': dict(
            forehead_slope=slope, orbit_depth=depth, facial_length=length,
            brow_weight=weight)}))
        bf, ef = fig.face['brow_f'], fig.face['eye_f']
        profile = []
        for i in range(26):
            f = bf-.045+(ef+.04-bf+.045)*i/25
            profile.append(max(p[2] for _, p in fig.head.ring(fig.fy(f), 72))/fig.hh)
        # Allow a small anatomical recess; disallow the former pronounced
        # brow peak followed by an abrupt step back at eye height.
        dip = max(max(profile[:i+1])-x for i, x in enumerate(profile))
        assert dip < .006, (base, slope, depth, length, weight, dip)
        relief = fig.head.bumps[-1]
        a = fig.face['eye_alpha']
        assert (relief(a, fig.fy(bf))-relief(a, fig.fy(ef)))/fig.hh < .02


@pytest.mark.parametrize('shape', ['almond', 'round', 'narrow', 'hooded', 'upturned', 'downturned'])
def test_projected_brows_and_lids_keep_expression_and_view_contract(shape):
    fig = build(generate('average_female', 17, {'face': {'eye_shape': shape}}))
    for e in (Expression(), EMOTIONS['angry'], EMOTIONS['surprised'], LOOKS['look_left']):
        for sign in (-1., 1.):
            g = _eye_geometry(fig, sign, e)
            top, bot = _human_lid_curve(g, True), _human_lid_curve(g, False)
            assert top[0] == bot[-1] and top[-1] == bot[0]
            assert all(y <= z+1e-7 for (_, y), (_, z) in zip(top, reversed(bot)))
            marks = _smooth_brow_landmarks(fig, g, sign, e)
            for key in ('front', 'front_3q', 'side', 'back'):
                ctx = make_ctx(fig, VIEW_BY_KEY[key], Canvas(2.5, (160, 580)))
                polys = _smooth_brow_ribbons(ctx, g, marks, .026*fig.hh)
                assert all(math.isfinite(x) for poly in polys for p in poly for x in p)
                if key == 'front':
                    assert polys and sum(polygon_area(p) for p in polys) > 0
                    assert _eye_shapes(ctx, g) is not None
                if key == 'back':
                    assert not polys
                    assert _eye_shapes(ctx, g) is None
    neutral = _eye_geometry(fig, 1., Expression())
    raised = _smooth_brow_landmarks(fig, neutral, 1., EMOTIONS['surprised'])
    rest = _smooth_brow_landmarks(fig, neutral, 1., Expression())
    assert all(y1 < y0 for (_, y1), (_, y0) in zip(raised, rest))
