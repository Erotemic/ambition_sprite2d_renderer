"""Regression tests for the smooth human face's projected feature geometry."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, VISEMES, Expression, with_viseme
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY, hull, polygon_area
from ambition_sprite2d_renderer.chargen.headdraw import (
    _smooth_human_ear, _smooth_mouth_landmarks, _smooth_mouth, _eye_geometry,
    _eye_shapes, _draw_eye, head_parts, face_parts,
)
from ambition_sprite2d_renderer.chargen.spec import generate, MOUTHS, EYE_SHAPES
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def figure(**face):
    return build(generate('average_female', 13, {'face': face}))


def test_ear_flare_size_and_symmetry():
    base = figure(ears=1., ear_angle=0.)
    flared = figure(ears=1., ear_angle=1.)
    big = figure(ears=1.2, ear_angle=0.)
    def width(fig):
        return max(p[0] for p in _smooth_human_ear(fig, 1.)['outer'])
    def height(fig):
        ys = [p[1] for p in _smooth_human_ear(fig, 1.)['outer']]
        return max(ys)-min(ys)
    assert width(flared)>width(base)
    assert height(big)/height(base)==pytest.approx(1.2)
    ear = _smooth_human_ear(base, 1.)
    other = _smooth_human_ear(base, -1.)
    for name, pts in ear.items():
        for p,q in zip(pts,other[name]):
            assert p == pytest.approx((-q[0],q[1],q[2]))
    side = VIEW_BY_KEY['side']
    poly = [side.project(p) for p in ear['outer']]
    # The notch and attached lobe must not be erased by a convex hull.
    assert polygon_area(poly)<polygon_area(hull(poly))


def test_resting_mouth_parameters_and_closed_corners():
    seams = {}
    for name in MOUTHS:
        fig = figure(mouth=name)
        up,lo = _smooth_mouth_landmarks(fig,Expression())
        assert up==lo
        seams[name]=tuple(up)
    assert len(set(seams.values()))==len(MOUTHS)
    assert seams['smile'][0][1]<seams['frown'][0][1]
    assert seams['smirk'][0][1]!=seams['smirk'][-1][1]
    fig=figure()
    for expression in EMOTIONS.values():
        for viseme in VISEMES:
            e=with_viseme(expression,viseme)
            up,lo=_smooth_mouth_landmarks(fig,e)
            assert up[0]==lo[0] and up[-1]==lo[-1]
            assert all(a==b and y<=z for (a,y),(b,z) in zip(up,lo))
    up,lo=_smooth_mouth_landmarks(fig,with_viseme(Expression(),'o'))
    assert lo[len(lo)//2][1]-up[len(up)//2][1]>0
    narrow=figure(mouth_width=.8)
    wide=figure(mouth_width=1.2)
    assert _smooth_mouth_landmarks(wide,Expression())[0][-1][0]>_smooth_mouth_landmarks(narrow,Expression())[0][-1][0]


@pytest.mark.parametrize('shape', EYE_SHAPES)
def test_eye_shapes_are_visible_in_front_and_occluded_in_back(shape):
    fig=figure(eye_shape=shape)
    for key,view in VIEW_BY_KEY.items():
        ctx=make_ctx(fig,view,Canvas(2.5,(160,580)))
        for sign in (-1.,1.):
            g=_eye_geometry(fig,sign,Expression())
            sh=_eye_shapes(ctx,g)
            paint=ctx.new()
            _draw_eye(ctx,paint,g,Expression())
            assert bool(paint.els)==bool(sh)
            if key=='front':
                assert sh and polygon_area(sh['shape'])>0
            if key=='back':
                assert sh is None
            if sh:
                assert all(math.isfinite(v) for p in sh['shape'] for v in p)


def test_smoothed_face_paints_all_speech_shapes_in_front_and_profile():
    fig=figure()
    for key in ('front','front_3q','side','back'):
        ctx=make_ctx(fig,VIEW_BY_KEY[key],Canvas(2.5,(160,580)))
        assert any(p.name=='head' for p in head_parts(ctx))
        for emotion in EMOTIONS.values():
            for viseme in VISEMES:
                pt=ctx.new()
                _smooth_mouth(ctx,pt,with_viseme(emotion,viseme))
                assert bool(pt.els)==(key!='back')
        parts={p.name for p in face_parts(ctx)}
        if key=='front':
            assert {'face_eyes__neutral','face_brows__neutral','face_blink'} <= parts
            assert all(f'face_mouth__neutral__{vis}' in parts for vis in VISEMES)
        if key=='back':
            assert not any(p.startswith('face_mouth__') for p in parts)


@pytest.mark.parametrize('size,spacing', [(0.75,0.85), (1.2,0.85), (0.75,1.15), (1.2,1.15)])
def test_eye_size_and_spacing_do_not_cross_bridge(size, spacing):
    fig=figure(eye_size=size, eye_spacing=spacing)
    for sign in (-1.,1.):
        g=_eye_geometry(fig,sign,Expression())
        assert sign*g['inner'][0]>0.
        assert sign*g['outer'][0]>sign*g['inner'][0]
        assert g['eh']>0.
        ctx=make_ctx(fig,VIEW_BY_KEY['front'],Canvas(2.5,(160,580)))
        assert _eye_shapes(ctx,g)


def test_brow_orbit_and_lip_relief_are_facial_not_cranial():
    fig=figure(relief=0.)
    relief=fig.head.bumps[-1]
    hh=fig.hh
    eye=fig.face['eye_alpha']
    orbit=relief(eye,fig.fy(fig.face['eye_f']))
    brow=relief(eye,fig.fy(fig.face['brow_f']))
    cheek=relief(43.,fig.fy(fig.face['eye_f']+.107))
    assert orbit < brow
    assert cheek > orbit
    assert abs(relief(180.,fig.fy(.48))) < .001*hh
    assert relief(0.,fig.fy(fig.face['mouth_f']+.028)) < .025*hh


def test_smooth_eye_aperture_retains_shape_and_expression_variation():
    fig=figure(eye_shape='almond')
    g=_eye_geometry(fig,1.,Expression())
    surprised=_eye_geometry(fig,1.,EMOTIONS['surprised'])
    happy=_eye_geometry(fig,1.,EMOTIONS['happy'])
    assert surprised['top'][1]<g['top'][1]
    assert happy['bottom'][1]<g['bottom'][1]
    # The shared eye layout stays asymmetric when looking left or right.
    left=_eye_geometry(fig,1.,Expression(gaze=(-1.,0.)))
    right=_eye_geometry(fig,1.,Expression(gaze=(1.,0.)))
    assert left['center'][0]<right['center'][0]
