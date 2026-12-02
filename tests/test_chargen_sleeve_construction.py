"""Coverage and shared elbow contracts for fitted cloth sleeves."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.limbs import arm_profile
from ambition_sprite2d_renderer.chargen.spec import BASES, generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import (
    _rolled_reach, _sleeve_fabric, _sleeve_profile, _collar_leaf,
    neckline_height,
)


@pytest.mark.parametrize('base', sorted(BASES))
def test_cloth_covers_skin_and_shares_elbow(base):
    for fit in ('fitted', 'regular', 'relaxed', 'baggy'):
        fig = build(generate(base, 13, {'outfit': {'top': 'shirt', 'top_fit': fit,
                                              'top_bagginess': 1., 'outer': 'none'}}))
        ctx = make_ctx(fig, VIEWS[0], Canvas(1, (0, 0)))
        cloth, _ = fitted_top(ctx)
        for side in ('left', 'right'):
            upper, lower = (arm_profile(fig, side, x) for x in (True, False))
            for fabric in ('jersey', 'woven', 'knit', 'tailored', 'canvas', 'draped'):
                u, l = (_sleeve_profile(p, fig, cloth.sleeve_add,
                                        cloth.sleeve_wide, fabric)
                        for p in (upper, lower))
                assert u.b == l.a == upper.b
                for view in VIEWS:
                    assert u.center(view, 1.) == l.center(view, 0.)
                    assert u.projected_radius(view, 1.) == pytest.approx(l.projected_radius(view, 0.))
                    for skin, sleeve in ((upper, u), (lower, l)):
                        for i in range(11):
                            f = i/10
                            assert sleeve.center(view,f) == skin.center(view,f)
                            assert sleeve.projected_radius(view,f) >= skin.projected_radius(view,f)
                        full = sleeve.outline(view)
                        cut = sleeve.outline(view,0.,.5,round_b=False)
                        assert cut.negative[0] == full.negative[0]
                        assert cut.start_cap == full.start_cap
                    skin_cap = upper.outline(view).start_cap
                    cloth_cap = u.outline(view).start_cap
                    center = upper.center(view,0.)
                    assert math.dist(cloth_cap[6],center) >= math.dist(skin_cap[6],center)
                reach = _rolled_reach(fig,side,.62,cloth.sleeve_add,cloth.sleeve_wide)
                ua, fa = math.dist(u.a,u.b),math.dist(l.a,l.b)
                assert .62 <= reach <= .84
                assert reach*(ua+fa)-ua >= u.radii(1.)[0]+2.80*fig.k


@pytest.mark.parametrize('top,fabric', [('tshirt','jersey'),('shirt','woven'),
                         ('blouse','woven'),('sweater','knit'),('tunic','draped')])
def test_material_is_derived_from_authored_garment(top,fabric):
    fig = build(generate('average_male',4,{'outfit':{'top':top}}))
    assert _sleeve_fabric(fig,'top') == fabric
    classic = build(replace(fig.spec,body=replace(fig.spec.body,neck_profile='classic')))
    assert _sleeve_fabric(classic,'top') == ''


def test_shirt_and_blouse_have_distinct_collars():
    spec = generate('average_female',13,{'outfit':{'top':'shirt','neckline':'collar'}})
    shirt = build(spec)
    blouse = build(replace(spec,outfit=replace(spec.outfit,top='blouse')))
    y = neckline_height(shirt,'collar',21.)+5.2*shirt.k
    assert _collar_leaf(shirt,21.,y) > 0.
    assert _collar_leaf(blouse,21.,y) < 0.
    assert shirt.joints == blouse.joints


def test_outer_sleeves_cover_top_at_shared_cross_sections():
    for base in BASES:
        for top in ('shirt','sweater','tshirt'):
            fig = build(generate(base,13,{'outfit':{'top':top,'top_fit':'baggy',
                                               'top_bagginess':1.,'outer':'jacket'}}))
            ctx = make_ctx(fig,VIEWS[0],Canvas(1,(0,0)))
            p,_ = fitted_top(ctx)
            for upper in (False,True):
                a = arm_profile(fig,'right',upper)
                shirt = _sleeve_profile(a,fig,p.sleeve_add,p.sleeve_wide,_sleeve_fabric(fig,'top'))
                jacket = _sleeve_profile(a,fig,p.sleeve_add+.65*fig.k,
                                          p.sleeve_wide+.30*fig.k,'tailored')
                for i in range(21):
                    for s,j in zip(shirt.radii(i/20),jacket.radii(i/20)):
                        assert j >= s
