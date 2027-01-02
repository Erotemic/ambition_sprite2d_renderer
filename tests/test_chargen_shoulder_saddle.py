"""A continuous shoulder root, without moving the rig's arm sockets."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, View
from ambition_sprite2d_renderer.chargen.limbs import arm_profile
from ambition_sprite2d_renderer.chargen.spec import BASES, generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import _sleeve_profile


FRONT = View('ortho', 0., 'Front without pitch', pitch=0.)


def _covered(point, polygon):
    """Point in a simple polygon, including points on the sampled boundary."""
    x, y = point
    hit = False
    for (a,b), (c,d) in zip(polygon, polygon[1:]+polygon[:1]):
        dx, dy = c-a, d-b
        length = math.hypot(dx,dy)
        if length > 0.:
            cross = dx*(y-b)-dy*(x-a)
            t = ((x-a)*dx+(y-b)*dy)/(length*length)
            if abs(cross)/length < 1e-7 and -1e-7 <= t <= 1.+1e-7:
                return True
        if (b > y) != (d > y) and x < a+(c-a)*(y-b)/(d-b):
            hit = not hit
    return hit


def _shoulder_turn(fig, loft, profile):
    """Measure a local change in the upper contour's tangent angle.

    A flat ledge or a sharp cap/torso step can have zero vertical reversal,
    so the older notch test alone does not detect it. Sample the actual
    union over a finite window around the arm socket, not individual SVG
    vertices or a frozen image. Ignore the lower part of the arm.
    """
    polygon = profile.outline(FRONT).polygon
    edges = tuple(zip(polygon, polygon[1:]+polygon[:1]))
    ys = [loft.top+(fig.y_chest-loft.top)*i/240 for i in range(241)]
    widths = [loft.section(y).rx for y in ys]

    def top(x):
        hits = [ys[0]] if x <= widths[0] else []
        for a,b,ya,yb in zip(widths,widths[1:],ys,ys[1:]):
            if a < x <= b:
                hits.append(ya+(yb-ya)*(x-a)/(b-a))
                break
        hits += [ya+(yb-ya)*(x-xa)/(xb-xa)
                 for (xa,ya),(xb,yb) in edges
                 if xa != xb and min(xa,xb) <= x <= max(xa,xb)]
        return min(hits)

    x0 = profile.a[0]-.80*profile.r0
    step = 1.35*profile.r0/30
    y = [top(x0+i*step) for i in range(31)]
    angles = [math.degrees(math.atan2(y[i+3]-y[i],3*step))
              for i in range(28)]
    return max(abs(a-b) for a,b in zip(angles,angles[3:]))


@pytest.mark.parametrize('base', sorted(BASES))
def test_shoulder_contour_has_no_separate_rounded_cap_ledge(base):
    for fit in ('fitted','regular','baggy'):
        fig = build(generate(base,13,{'outfit':{'top':'shirt','top_fit':fit,'outer':'none'}}))
        arm = arm_profile(fig,'left',True)
        p,shirt = fitted_top(make_ctx(fig,FRONT,Canvas(1,(0,0))))
        sleeve = _sleeve_profile(arm,fig,p.sleeve_add,p.sleeve_wide,'woven')
        for loft,profile in ((fig.torso,arm),(shirt,sleeve)):
            assert profile.shoulder_saddle
            # The lateral root is lower than the medial root, in body space.
            a,b = sorted(profile.outline(FRONT).start_cap[::12])
            assert b[1] > a[1]
            assert _shoulder_turn(fig,loft,profile) < 48.


@pytest.mark.parametrize('base', sorted(BASES))
def test_medial_saddle_is_covered_by_sleeves_in_every_view(base):
    for fit in ('fitted','baggy'):
        fig = build(generate(base,13,{'outfit':{'top':'shirt','top_fit':fit,'outer':'jacket',
                                               'top_bagginess':1.}}))
        p,_ = fitted_top(make_ctx(fig,FRONT,Canvas(1,(0,0))))
        for side in ('left','right'):
            arm = arm_profile(fig,side,True)
            jacket = _sleeve_profile(arm,fig,p.sleeve_add+.65*fig.k,
                                      p.sleeve_wide+.30*fig.k,'tailored')
            for fabric in ('jersey','woven','knit'):
                shirt = _sleeve_profile(arm,fig,p.sleeve_add,p.sleeve_wide,fabric)
                for view in VIEWS:
                    skin,inner,outer = (q.outline(view) for q in (arm,shirt,jacket))
                    assert all(_covered(q,inner.polygon) for q in skin.start_cap)
                    assert all(_covered(q,outer.polygon) for q in inner.start_cap)
                    assert all(_covered(view.project(arm.a),q.polygon) for q in (skin,inner,outer))
                    # A sleeve shortened above the elbow retains exactly the
                    # same root: neither coverage nor shape depends on length.
                    assert shirt.outline(view,0.,.46,round_b=False).start_cap == inner.start_cap
                    for p0 in (arm,shirt,jacket):
                        assert p0.a == fig.joints[side+'_shoulder']
                        assert p0.b == fig.joints[side+'_elbow']


def test_classic_shoulders_retain_original_profile():
    spec = generate('average_male',13)
    classic = build(replace(spec,body=replace(spec.body,neck_profile='classic')))
    assert not arm_profile(classic,'left',True).shoulder_saddle
