"""Shared cheek relief and cel lighting must agree across the face parts."""
from dataclasses import replace
from itertools import product
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import Loft, View, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.headdraw import (
    _head_illumination, _smooth_illumination, _smooth_skin_tone,
    _smooth_head_surface, _HEAD_SHADES, _head_light_color, face_parts,
)
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.species import _midface_height
from ambition_sprite2d_renderer.chargen.svgout import Canvas, shade


def test_cheekbone_control_changes_malar_ridge_and_hollow_not_brow():
    s = generate('average_female', 13, {'face': {'facial_length': 1.}})
    soft = build(replace(s, face=replace(s.face, cheekbones=-1.)))
    bony = build(replace(s, face=replace(s.face, cheekbones=1.)))
    a, b = soft.head.forward_bumps[-1], bony.head.forward_bumps[-1]
    assert soft.joints == bony.joints
    for alpha in (-43., 43.):
        # A stronger arch and deeper hollow beneath it, not uniform cheek
        # expansion. The forehead and nose's centreline stay independent.
        assert b(alpha,bony.fy(.56)) > a(alpha,soft.fy(.56))
        assert b(alpha,bony.fy(.69)) < a(alpha,soft.fy(.69))
    for f in (.30,.40,.50,.62,.75,.90):
        for alpha in (0.,90.,180.):
            assert b(alpha,bony.fy(f)) == pytest.approx(a(alpha,soft.fy(f)))
    for alpha in (15.,25.,40.,55.,70.):
        for f in (.40,.50,.60,.70,.80):
            assert b(alpha,bony.fy(f)) == pytest.approx(b(-alpha,bony.fy(f)))


def test_diffuse_lighting_responds_to_geometry_and_is_bounded():
    fig = build(generate('average_male', 9, {'face': {'cheekbones': 1.}}))
    flat = replace(fig, head=Loft(fig.head.keys, shape_preserving=fig.head.shape_preserving))
    view = VIEW_BY_KEY['front_3q']
    lit, bare = _head_illumination(fig,view), _head_illumination(flat,view)
    changes = []
    for f in (.01,.2,.4,.5,.56,.64,.72,.8,.99):
        y = fig.fy(f)
        for a in range(-180,181,15):
            value = lit(a,y)
            assert math.isfinite(value) and -1.01 <= value <= 1.01
            assert lit(a+360.,y) == pytest.approx(value)
            if .50 <= f <= .72 and 25 <= abs(a) <= 65:
                changes.append(abs(value-bare(a,y)))
    # Detail must still affect the light, but cheeks are intentionally
    # subordinate to the broad cartoon head form. Do not require a strong
    # sculpted contrast or a conspicuous second shadow under each cheek.
    assert .005 < max(changes) < .045
    # A screen-fixed right key lights the right side of a frontal head.
    front = _head_illumination(fig,VIEW_BY_KEY['front'])
    assert front(50.,fig.fy(.30)) > front(-50.,fig.fy(.30))


@pytest.mark.parametrize('skin', ('#ce9a78','#6c422e','#493026'))
@pytest.mark.parametrize('yaw', (0.,45.,90.,135.,180.))
def test_skin_tones_share_the_static_cel_palette(skin,yaw):
    fig = build(generate('average_female',17,{'palette':{'skin':skin}}))
    ctx = make_ctx(fig,View('test',yaw,'Test'),Canvas(2.5,(160,580)))
    illumination = _smooth_illumination(ctx)
    pt = ctx.new()
    _smooth_head_surface(ctx,pt,skin)
    assert _smooth_illumination(ctx) is illumination
    assert pt.els
    fills = {p.fill for p in pt.els}
    assert all('nan' not in p.d.lower() and 'inf' not in p.d.lower() for p in pt.els)
    assert _head_light_color(skin) in fills
    palette = {_head_light_color(skin), *(shade(skin,amount) for _,amount in _HEAD_SHADES)}
    for a in range(-85,86,17):
        for f in (.38,.46,.56,.68,.78):
            assert _smooth_skin_tone(ctx,a,fig.fy(f)) in palette


def test_blink_uses_local_skin_tone_and_preserves_the_channel():
    from ambition_sprite2d_renderer.chargen.face import Expression
    from ambition_sprite2d_renderer.chargen.headdraw import _eye_geometry
    fig = build(generate('average_female',13))
    ctx = make_ctx(fig,VIEW_BY_KEY['front'],Canvas(2.5,(160,580)))
    expected = set()
    for sign in (-1.,1.):
        g = _eye_geometry(fig,sign,Expression())
        expected.add(_smooth_skin_tone(ctx,g['alpha'],g['y']))
    blink = next(p for p in face_parts(ctx) if p.name == 'face_blink')
    assert blink.bone == 'head' and blink.opacity == 'face_blink_vis'
    assert blink.opacity_default == 0
    assert expected <= {p.fill for p in blink.els}


@pytest.mark.parametrize('base', ('average_female', 'slim_male', 'heavy_female'))
def test_cartoon_cheek_silhouette_stays_within_the_temples(base):
    # The old wide cheek ring followed by a pinched jaw produced a sharp
    # protrusion at ear height. Check the actual projected front support,
    # including relief, at the joint extremes of the identity controls.
    for bone, jaw, jw, length, width in product(
            (-1., 1.), ('pointed', 'square', 'wide'), (.85, 1.18),
            (.88, 1.12), (.86, 1.14)):
        fig = build(generate(base, 13, {'face': dict(
            cheekbones=bone, jaw=jaw, jaw_width=jw, facial_length=length,
            head_width=width)}))
        def half_width(f):
            y = fig.fy(_midface_height(f, length))
            return max(p[0] for _, p in fig.head.ring(y, 72)) / fig.hh
        temple = max(half_width(i/100.) for i in range(38,46))
        cheek = max(half_width(i/100.) for i in range(46,62))
        assert cheek-temple < .006, (base, bone, jaw, jw, length, width)
