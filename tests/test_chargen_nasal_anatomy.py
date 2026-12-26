"""Nasal relief, vestibules and projected entrances share the same anatomy."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import View, polygon_area
from ambition_sprite2d_renderer.chargen.headdraw import (
    _nasal_form, _nasal_region, _smooth_nose, _smooth_face_planes,
)
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


KINDS = ('straight', 'button', 'long', 'hooked', 'broad', 'upturned')


def context(fig, yaw):
    return make_ctx(fig, View('nasal_test', yaw, 'Nasal test'), Canvas(2.5, (160, 580)))


def opening_area(ctx, form, sign):
    _, f0, _, ry = form.opening
    polys = _nasal_region(ctx, lambda a, f: .86**2-form.aperture_distance(a, f, sign),
                          f0-ry*1.8-.006, f0+ry*1.8+.006)
    return sum(polygon_area(p) for p in polys)


@pytest.mark.parametrize('kind', KINDS)
def test_nose_relief_is_local_continuous_and_bilateral(kind):
    fig = build(generate('average_female', 13, {'face': {'nose': kind}}))
    form = _nasal_form(fig)
    assert form.root < fig.face['brow_f'] < form.tip < form.base
    assert form.relief(0., form.root) == 0.
    assert form.relief(0., form.base) == 0.
    for boundary in (form.root, form.tip, form.base):
        delta = .00001
        left = form.relief(0., boundary-delta)
        right = form.relief(0., boundary+delta)
        assert abs(left-right) < .0001
    for i in range(31):
        f = form.root+(form.base-form.root)*i/30.
        for a in (0.,5.,9.,13.,25.,45.,90.,180.):
            d = form.relief(a,f)
            assert math.isfinite(d)
            assert d == pytest.approx(form.relief(-a,f))
            if a >= 45.:
                assert d == 0.
            assert fig.head.forward_bumps[0](a,fig.fy(f))/fig.hh == pytest.approx(d, abs=1e-8)
    a0,f0,rx,ry = form.opening
    assert 0. < rx < a0 and ry > 0.
    assert form.aperture_distance(a0,f0,1.) == pytest.approx(0.)
    assert form.aperture_distance(-a0,f0,-1.) == pytest.approx(0.)
    assert form.aperture_distance(0.,f0,1.) > 1.
    assert form.aperture_distance(0.,f0,-1.) > 1.


@pytest.mark.parametrize('kind', KINDS)
def test_paired_nostrils_project_and_occlude(kind):
    fig = build(generate('average_female', 13, {'face': {'nose': kind}}))
    form = _nasal_form(fig)
    front = context(fig,0.)
    a,b = (opening_area(front,form,sign) for sign in (-1.,1.))
    assert a > 0. and b > 0.
    assert a == pytest.approx(b,rel=.12)
    for yaw in (45.,90.,135.,180.):
        ctx = context(fig,yaw)
        near,far = (opening_area(ctx,form,sign) for sign in (-1.,1.))
        if yaw == 45.:
            assert near > 0.
            assert far < near
        elif yaw == 90.:
            assert far == 0.
        else:
            assert near == far == 0.
        paint = ctx.new()
        _smooth_face_planes(ctx,paint)
        _smooth_nose(ctx,paint)
        if yaw >= 135.:
            assert not paint.els
        else:
            assert paint.els
            assert all('nan' not in e.d.lower() and 'inf' not in e.d.lower() for e in paint.els)


def test_nose_shape_and_size_controls_keep_the_rest_of_the_head_fixed():
    spec = generate('average_male', 17)
    figs = [build(replace(spec, face=replace(spec.face,nose=kind))) for kind in KINDS]
    assert len({tuple(round(f.head.point(0.,f.fy(y))[2],5) for y in (.43,.53,.61,.66,.70))
                for f in figs}) == len(KINDS)
    for fig in figs:
        assert fig.joints == figs[0].joints
        assert fig.skull.keys == figs[0].skull.keys
        for a in (90.,180.):
            for y in (.38,.5,.6,.7):
                assert fig.head.point(a,fig.fy(y)) == figs[0].head.point(a,fig.fy(y))
    small = build(replace(spec,face=replace(spec.face,nose='straight',nose_size=.7)))
    large = build(replace(spec,face=replace(spec.face,nose='straight',nose_size=1.3)))
    a,b = _nasal_form(small),_nasal_form(large)
    assert b.projection > a.projection
    assert b.opening[2] > a.opening[2]


def test_every_nose_kind_shapes_the_calibrated_face():
    """The fitted face reads ``face.nose``: no two kinds give one profile."""
    from ambition_sprite2d_renderer.chargen.calibrated_face import NOSE_KINDS
    from ambition_sprite2d_renderer.chargen.spec import NOSES

    assert set(NOSE_KINDS) == set(NOSES)
    profiles = {}
    for kind in NOSES:
        fig = build(generate("average_male", 7, {"face": {
            "construction": "smooth", "surface_model": "calibrated_v2", "nose": kind}}))
        tip = fig.face["nose_tip_f"]
        profiles[kind] = [fig.head.nasal_relief(0., tip + d) for d in (-.12, -.08, -.04, 0.)]
    kinds = list(profiles)
    for i, a in enumerate(kinds):
        for b in kinds[i + 1:]:
            assert max(abs(x - y) for x, y in zip(profiles[a], profiles[b])) > .002, (a, b)
