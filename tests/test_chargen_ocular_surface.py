"""The embedded eye, gaze direction and visible lid share a head-space model."""
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import EMOTIONS, LOOKS, Expression
from ambition_sprite2d_renderer.chargen.geometry import View, polygon_area
from ambition_sprite2d_renderer.chargen.headdraw import (
    _draw_eye, _eye_geometry, _eye_point, _eye_shapes, _ocular_frame,
    _ocular_iris_disk, _ocular_iris_frame, _ocular_point, _visible_eye_span,
)
from ambition_sprite2d_renderer.chargen.spec import EYE_SHAPES, generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def context(fig, yaw):
    return make_ctx(fig, View('ocular_test', yaw, 'Ocular test'), Canvas(2.5, (160, 580)))


@pytest.mark.parametrize('base', ['average_female', 'broad_male'])
@pytest.mark.parametrize('size,spacing', [(.75,.85), (1.2,.85), (1.2,1.15)])
def test_ocular_cap_is_bounded_and_anchored_to_canthi(base, size, spacing):
    fig = build(generate(base, 13, {'face': {'eye_size': size, 'eye_spacing': spacing}}))
    eyes = [_eye_geometry(fig, sign, Expression()) for sign in (-1., 1.)]
    for g in eyes:
        _, _, n, half = _ocular_frame(fig, g)
        for a,y in (g['inner'],g['outer']):
            assert _ocular_point(fig,g,a,y) == _eye_point(fig,g,a,y)
        deltas = []
        for i in range(1,20):
            a = g['inner'][0] + (g['outer'][0]-g['inner'][0])*i/20
            for y in (g['y']-.3*g['eh'], g['y'], g['y']+.3*g['eh']):
                p, q = _eye_point(fig,g,a,y), _ocular_point(fig,g,a,y)
                d = math.dist(p,q)
                assert q[1] == p[1]
                assert d <= .17*half+1e-7
                assert sum((v-u)*w for u,v,w in zip(p,q,n)) == pytest.approx(d)
                deltas.append(d)
        assert max(deltas) > .001*fig.hh
    a,b = eyes
    for i in range(21):
        alpha = a['inner'][0] + (a['outer'][0]-a['inner'][0])*i/20
        p = _ocular_point(fig,a,alpha,a['y'])
        q = _ocular_point(fig,b,-alpha,b['y'])
        assert p == pytest.approx((-q[0],q[1],q[2]))


def test_iris_gaze_has_real_foreshortening_and_no_backside():
    fig = build(generate('average_female',13))
    frames = {}
    for e in (Expression(), LOOKS['look_left'], LOOKS['look_right'], LOOKS['look_up']):
        g = _eye_geometry(fig,-1.,e)
        frames[e.gaze] = _ocular_iris_frame(fig,g,e)
    neutral = frames[(0.,0.)]
    assert frames[(-1.,0.)][-1][0] < neutral[-1][0] < frames[(1.,0.)][-1][0]
    assert frames[(0.,1.)][-1][1] < neutral[-1][1]
    def area(frame,yaw):
        return polygon_area(_ocular_iris_disk(context(fig,yaw),frame,1.))
    assert 0. < area(neutral,90.) < area(neutral,45.) < area(neutral,0.)
    assert area(frames[(1.,0.)],90.) < area(neutral,90.) < area(frames[(-1.,0.)],90.)
    assert area(neutral,180.) == 0.


@pytest.mark.parametrize('shape', EYE_SHAPES)
def test_curved_lids_and_gaze_draw_through_intermediate_turns(shape):
    fig = build(generate('average_female',17, {'face': {'eye_shape': shape,
                                                        'eye_size': 1.2, 'eye_spacing': .85}}))
    # Include the half-open and grazing poses that used to expose a stray
    # far iris or a fractional-power error at the end of the crease.
    for yaw in (0.,30.,45.,55.,65.,90.,135.,180.):
        ctx = context(fig,yaw)
        for e in (Expression(), EMOTIONS['happy'], EMOTIONS['smug'],
                  EMOTIONS['surprised'], LOOKS['look_left'], LOOKS['look_right'],
                  LOOKS['look_up'], LOOKS['look_down']):
            for sign in (-1.,1.):
                g = _eye_geometry(fig,sign,e)
                sh = _eye_shapes(ctx,g)
                paint = ctx.new()
                _draw_eye(ctx,paint,g,e)
                assert bool(paint.els) == bool(sh)
                if sh:
                    assert all(math.isfinite(v) for p in sh['shape'] for v in p)
                    assert polygon_area(sh['shape']) > 0.
                if yaw == 0.:
                    assert sh is not None
                if yaw >= 90. and sign == 1.:
                    assert sh is None
                if yaw == 180.:
                    assert sh is None
    neutral = _eye_geometry(fig,1.,Expression())
    spans = [_visible_eye_span(context(fig,yaw),neutral) for yaw in (0.,45.,90.)]
    assert spans[0] == (0.,1.)
    assert 0. < spans[1][1]-spans[1][0] <= 1.
    assert spans[2] == (0.,0.)


def test_smile_lifts_lid_without_moving_canthi_or_eye_frame():
    fig = build(generate('average_male',9))
    neutral = _eye_geometry(fig,1.,Expression())
    smile = _eye_geometry(fig,1.,Expression(smile=1.))
    assert smile['bottom'][1] < neutral['bottom'][1]
    assert smile['inner'] == neutral['inner'] and smile['outer'] == neutral['outer']
    assert _ocular_frame(fig,smile) == _ocular_frame(fig,neutral)
