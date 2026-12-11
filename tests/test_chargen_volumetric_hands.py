"""Geometry witnesses for CharGen's rounded palms and finger pads."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import hand
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import _hand_frame
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, cross3, norm3, polygon_area
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.handgen.model import HandGeometry, SPECS


def span(points, axis):
    values = [p[axis] for p in points]
    return max(values) - min(values)


def test_palm_volume_is_thick_and_tapers_at_the_wrist():
    spec = hand.padded_hand_spec(SPECS['default'], empty=True)
    rings = list(hand.palm_rings(spec))
    assert len(rings) >= 6
    assert span(rings[3], 2) > 1.6 * SPECS['default'].palm_depth
    assert span(rings[3], 1) > span(rings[1], 1) * 1.5
    assert span(rings[3], 2) > span(rings[-1], 2) * 3
    assert [r[0][0] for r in rings] == sorted(r[0][0] for r in rings)
    mirrored = hand.palm_volume(spec.mirrored())
    for a, b in zip(hand.palm_volume(spec), mirrored):
        assert b == pytest.approx((a[0], -a[1], a[2]))
    # The fingers, rather than an extended flat palm, form the closed crown.
    assert max(p[0] for p in hand.palm_volume(spec, closed=True)) <= 1.01*spec.palm_length


@pytest.mark.parametrize('view', VIEWS, ids=lambda v:v.key)
def test_ellipsoid_projection_uses_all_three_axes(view):
    c = (4., 2., -1.)
    axes = ((1.,0.,0.), (0.,1.,0.), (0.,0.,1.))
    radii = (2.,3.,5.)
    outline = hand.ellipsoid_outline(c, axes, radii, view.project)
    center = view.project(c)
    for i in range(2):
        # For a linear projection the support of the ellipse in a screen
        # direction is the norm of the projected scaled basis components.
        support = math.sqrt(sum((view.project(a)[i]*r)**2 for a,r in zip(axes,radii)))
        assert min(p[i] for p in outline) == pytest.approx(center[i]-support)
        assert max(p[i] for p in outline) == pytest.approx(center[i]+support)
    assert abs(polygon_area(outline)) > 1.


def test_end_on_pad_does_not_collapse_to_a_line():
    spec=hand.padded_hand_spec(SPECS['default'],empty=False)
    digit=HandGeometry(spec,hand.SHAPES['fist']).digits['middle']
    # A full curl's first phalanx points down the palm-normal axis, so a
    # palm-facing projection sees its end cap rather than its length.
    p=hand.rounded_phalanx(digit,0,lambda q:(q[0],q[1]))
    assert span(p,0) > .7*digit.widths[0]
    assert span(p,1) >= .95*digit.widths[0]
    assert abs(polygon_area(p)) > .4*digit.widths[0]**2


def test_open_gesture_has_actual_finger_separation():
    spec=hand.padded_hand_spec(SPECS['default'],empty=True)
    geo=HandGeometry(spec,hand.SHAPES['open'])
    names=('index','middle','ring','little')
    for a,b in zip(names,names[1:]):
        da,db=geo.digits[a],geo.digits[b]
        assert abs(da.joints[-1][1]-db.joints[-1][1]) > (da.widths[-1]+db.widths[-1])*.5


def test_oblique_open_hand_preserves_wrist_chirality_and_anatomical_roll():
    f=build(generate('slim_male',13))
    changed=0
    for side,sign in [('right',1.),('left',-1.)]:
        frame=_hand_frame(f,side)
        for view in (*VIEWS,*(replace(v,mirrored=True) for v in VIEWS)):
            flat=hand.orient_open_frame(view,frame,side,natural=True)
            w,u,v,n,L=hand.orient_open_frame(view,frame,side,natural=True,show_volume=True)
            assert (w,u,L)==(frame[0],frame[1],frame[4])
            assert hand._dot(v,frame[2]) >= -1e-8
            assert hand._dot(cross3(u,v),n)==pytest.approx(sign)
            assert hand._dot(u,v)==pytest.approx(0.,abs=1e-9)
            assert hand._dot(u,n)==pytest.approx(0.,abs=1e-9)
            assert hand._dot(v,flat[2]) >= math.cos(math.radians(23.))
            changed += hand._dot(v,flat[2]) < .995
    assert changed


def test_cel_light_is_on_projected_palm_not_a_floating_patch():
    from ambition_sprite2d_renderer.chargen.geometry import hull, clip_convex
    spec=hand.padded_hand_spec(SPECS['default'],empty=True)
    rings=list(hand.palm_rings(spec))
    project=lambda p:(p[0],p[1])
    camera=(0.,0.,1.)
    lit=hand.palm_light_points(rings,project,norm3((-.3,.6,1.)),camera,threshold=.18)
    shape=hull(project(p) for ring in rings for p in ring)
    patch=hull(lit)
    assert abs(polygon_area(patch))>0
    assert abs(polygon_area(clip_convex(patch,shape)))==pytest.approx(abs(polygon_area(patch)),rel=1e-6)
