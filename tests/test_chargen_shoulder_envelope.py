"""Regression coverage for the resting shoulder and upper chest envelope."""
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY, loft_region, ring_runs
from ambition_sprite2d_renderer.chargen.limbs import arm_profile
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import _sleeve_profile


@pytest.fixture(params=['average_male', 'broad_male', 'heavy_male',
                        'average_female', 'slim_female'])
def figure(request):
    body = {'bust_profile': 'natural', 'bust': .55} if 'female' in request.param else {}
    return build(generate(request.param, 13, {
        'family': 'cast', 'body': body,
        'outfit': {'top': 'tshirt', 'top_fit': 'fitted', 'outer': 'none'},
    }))


def _shoulder_hollow(fig, loft, profile, view):
    """Maximum local dip below a chord of the combined top silhouette."""
    outline = profile.outline(view)
    sign = math.copysign(1., view.project(profile.a)[0])
    polys = [*loft_region(view, loft, loft.top, fig.y_chest, step=.20, solid=True),
             outline.polygon]
    edges = [((sign*a, b), (sign*c, d)) for poly in polys
             for (a, b), (c, d) in zip(poly, poly[1:]+poly[:1])]
    radius = profile.projected_radius(view, 0.)
    start = sign*profile.center(view, 0.)[0]-.5*radius
    end = max(sign*x for x, _ in outline.start_cap)-.05*radius

    def top(x):
        return min(b+(d-b)*(x-a)/(c-a) for (a, b), (c, d) in edges
                   if a != c and min(a, c) <= x <= max(a, c))

    values = [top(start+(end-start)*i/60) for i in range(61)]
    return max(values[i]-(values[i-12]+values[i+12])*.5
               for i in range(12, 49))/fig.k


@pytest.mark.parametrize('view_key', ['front', 'front_3q'])
def test_resting_shoulder_envelope(figure, view_key):
    view = VIEW_BY_KEY[view_key]
    top, shirt = fitted_top(make_ctx(figure, view, Canvas(1., (0., 0.))))
    for side in ('left', 'right'):
        arm = arm_profile(figure, side, True)
        sleeve = _sleeve_profile(arm, figure, top.sleeve_add, top.sleeve_wide, 'jersey')
        # A proximal root that pinches before the biceps can give a thin,
        # sinuous shoulder even if a screen-space cap closes the gap.
        for profile in (arm, sleeve):
            assert profile.a == figure.joints[side + '_shoulder']
            assert profile.b == figure.joints[side + '_elbow']
            assert profile.radii(0.)[1] >= .90*profile.radii(.20)[1]
        # A short sleeve must keep the same shoulder as a long sleeve.
        assert sleeve.outline(view, 0., .46, round_b=False).start_cap == sleeve.outline(view).start_cap
        assert _shoulder_hollow(figure, figure.torso, arm, view) < .4
        assert _shoulder_hollow(figure, shirt, sleeve, view) < .4


def test_upper_chest_projected_support(figure):
    view = VIEW_BY_KEY['front_3q']
    _, shirt = fitted_top(make_ctx(figure, view, Canvas(1., (0., 0.))))
    start = figure.y_sh + 2*figure.k
    end = figure.y_chest
    for loft in (figure.torso, shirt):
        values = [ring_runs(view, loft, start+(end-start)*i/60)[0].right[0]
                  for i in range(61)]
        # Do not require a straight chest or remove the bust. Only bound
        # the local inward dip between the girdle and the rib cage.
        assert max((values[i-12]+values[i+12])*.5-values[i]
                   for i in range(12, 49)) < .15*figure.k


@pytest.mark.parametrize('base', ['average_male','average_female'])
@pytest.mark.parametrize('view', VIEWS[:3], ids=lambda v: v.key)
def test_limb_shadow_tapers_at_elbow(base,view):
    fig = build(generate(base,13))
    for side in ('right','left'):
        for upper in (True,False):
            outline = arm_profile(fig,side,upper).outline(view)
            poly = outline.band(.19, root_fade=0. if upper else .22,
                                tip_fade=.16 if upper else 0.)
            n = len(outline.fractions)
            widths = [math.dist(a,b) for a,b in zip(poly[:n],poly[n:][::-1])]
            assert widths[-1 if upper else 0] == pytest.approx(0.)
            assert widths[-2 if upper else 1] < widths[n//2]
            assert widths[n//2] > 0.
