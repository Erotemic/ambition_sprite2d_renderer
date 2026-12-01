"""Shared shoulder silhouette and garment-neckline contracts."""
from dataclasses import replace
from itertools import product
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top
from ambition_sprite2d_renderer.chargen.geometry import View, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.limbs import arm_profile
from ambition_sprite2d_renderer.chargen.spec import BASES, generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import neckline, neckline_height, _collar_leaf


FRONT = View('ortho', 0., 'Front without pitch', pitch=0.)


def _shoulder_notch(fig, loft, profile):
    """Largest upward reversal in the front union's shoulder contour.

    Sample the torso and actual arm-cap outline in the same coordinates.
    A large reversal means a dip between the trunk and a raised deltoid.
    """
    outline = profile.outline(FRONT)
    polygon = outline.polygon
    edges = tuple(zip(polygon, polygon[1:] + polygon[:1]))
    xmax = max(x for x, _ in outline.start_cap)
    ys = [loft.top + (fig.y_chest-loft.top)*i/160 for i in range(161)]
    widths = [loft.section(y).rx for y in ys]
    xmin = widths[0]
    highest_so_far = -math.inf
    reversal = 0.
    for i in range(121):
        x = xmin+(xmax-xmin)*i/120
        hits = [y for y, w in zip(ys, widths) if w >= x]
        hits += [ya+(yb-ya)*(x-xa)/(xb-xa)
                 for (xa, ya), (xb, yb) in edges
                 if xa != xb and min(xa, xb) <= x <= max(xa, xb)]
        assert hits, (fig.spec.base, x)
        y = min(hits)
        highest_so_far = max(highest_so_far, y)
        reversal = max(reversal, highest_so_far-y)
    return reversal/fig.k


@pytest.mark.parametrize('base', sorted(BASES))
def test_shoulder_platform_blends_into_arm_even_at_parameter_limits(base):
    # Include the extreme shoulders, short/long necks and trapezius fullness.
    # Test both the bare skin and a loose shirt, whose larger sleeve cap
    # used to make the discontinuity especially pronounced.
    for neck, shoulders, traps in product((.8, 1.2), (.8, 1.25), (0., 1.5)):
        spec = generate(base, 13, {
            'body': {'neck': neck, 'shoulders': shoulders, 'trapezius': traps},
            'outfit': {'top': 'shirt', 'top_fit': 'baggy'},
        })
        fig = build(spec)
        arm = arm_profile(fig, 'left', True)
        ctx = make_ctx(fig, FRONT, Canvas(1, (0, 0)))
        profile, shirt = fitted_top(ctx)
        sleeve = arm.shell(profile.sleeve_add, profile.sleeve_add)
        assert _shoulder_notch(fig, fig.torso, arm) < .30
        assert _shoulder_notch(fig, shirt, sleeve) < .30


@pytest.mark.parametrize('base', sorted(BASES))
def test_neckline_is_a_fitted_symmetric_curve(base):
    fig = build(generate(base, 13))
    kinds = ('crew', 'v', 'scoop', 'collar')
    for kind in kinds:
        cut = neckline(fig, kind)
        for a in range(0, 181, 5):
            y = neckline_height(fig, kind, a)
            assert fig.torso.top <= y < fig.y_chest
            assert y == pytest.approx(neckline_height(fig, kind, -a))
            assert cut(a, y) == pytest.approx(0.)
            assert cut(a, y-.1) < 0. < cut(a, y+.1)
        assert neckline_height(fig, kind, 180.) < neckline_height(fig, kind, 90.)
        assert neckline_height(fig, kind, 90.) < neckline_height(fig, kind, 0.)
    depths = [neckline_height(fig, k, 0.) for k in ('crew', 'collar', 'scoop', 'v')]
    assert depths == sorted(depths)
    assert neckline_height(fig, 'scoop', 55.) > neckline_height(fig, 'v', 55.)


def test_folded_collar_leaves_stay_on_the_shirt():
    fig = build(generate('average_male', 13))
    cut = neckline(fig, 'collar')
    for a in range(-180, 181, 3):
        start = neckline_height(fig, 'collar', a)
        assert _collar_leaf(fig, a, start-.1) < 0.
        for i in range(1, 41):
            y = start+i*.15*fig.k
            if _collar_leaf(fig, a, y) > 0.:
                assert cut(a, y) > 0.
                assert 7. < abs(a) < 92.
    y = neckline_height(fig, 'collar', 22.)+4.*fig.k
    assert _collar_leaf(fig, 22., y) > 0.
    assert _collar_leaf(fig, -22., y) > 0.
    assert _collar_leaf(fig, 0., y) < 0.


def test_classic_neckline_preserves_legacy_cut():
    spec = generate('average_male', 13)
    fig = build(replace(spec, body=replace(spec.body, neck_profile='classic')))
    assert neckline_height(fig, 'collar', 0.) == pytest.approx(fig.y_nb+.4)
    assert neckline_height(fig, 'crew', 180.) == pytest.approx(fig.y_nb+.4)
    assert neckline_height(fig, 'v', 0.) == pytest.approx(fig.y_nb+.4+.2*fig.T)
