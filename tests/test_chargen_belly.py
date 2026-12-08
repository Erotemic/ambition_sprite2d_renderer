"""Abdominal fullness is a continuous body profile, shared by garments."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top, outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.wear import skirt_loft


@pytest.mark.parametrize('base,species', [('average_male','human'),
    ('average_female','human'), ('heavy_male','elephant'), ('heavy_male','bear')])
def test_fullness_expands_the_whole_abdomen(base, species):
    spec = generate(base, 12, {'head': {'species':species}, 'body': {'bust':0.}})
    figs = [build(replace(spec, body=replace(spec.body, belly=b))) for b in (0., .25, .5, .75, 1.)]
    # Check actual surface positions, rather than just authored coefficients.
    for f0, f1 in zip(figs, figs[1:]):
        for frac in (.42,.62,.78,.9):
            y = f0.y_sh + frac*f0.T
            for alpha, axis, sign in ((0.,2,1.), (90.,0,1.), (180.,2,-1.), (270.,0,-1.)):
                assert sign*(f1.torso.point(alpha,y)[axis]-f0.torso.point(alpha,y)[axis]) > 0.
        assert not f1.torso.bumps and not f1.torso.forward_bumps
        assert f1.H == f0.H
        for side in ('left','right'):
            for a,b in (('shoulder','elbow'), ('elbow','wrist'), ('hip','knee'), ('knee','ankle')):
                assert math.dist(f1.joints[f'{side}_{a}'],f1.joints[f'{side}_{b}']) == pytest.approx(math.dist(f0.joints[f'{side}_{a}'],f0.joints[f'{side}_{b}']))
            assert abs(f1.joints[f'{side}_elbow'][0]) > abs(f0.joints[f'{side}_elbow'][0])
    slim,full=figs[0],figs[-1]
    y=full.y_waist
    assert full.torso.point(90.,y)[0]-slim.torso.point(90.,y)[0] >= 4.*full.k
    assert full.torso.point(0.,y)[2]-slim.torso.point(0.,y)[2] >= 6.*full.k
    assert slim.torso.point(180.,y)[2]-full.torso.point(180.,y)[2] >= 4.*full.k


@pytest.mark.parametrize('base', ['average_male','heavy_male','average_female'])
@pytest.mark.parametrize('amount', [.5,1.])
def test_fullness_keeps_shirt_coat_and_lower_panel_fitted(base, amount):
    spec=generate(base, 12, {'body':{'belly':amount,'bust':0.}, 'outfit': {
        'top':'shirt','top_fit':'regular','outer':'coat','outer_length':'ankle',
        'tucked':True,'outer_open':False}})
    fig=build(spec)
    ctx=make_ctx(fig,VIEWS[2],Canvas(1.,(0.,0.)))
    _,shirt=fitted_top(ctx)
    coat=outer_shell(ctx)
    t=.55*fig.k
    skirt=skirt_loft(fig,fig.y_belt,ctx.plan['outer_hem'],t,1.2,base=coat)
    for i in range(17):
        y=fig.y_under+(fig.y_hipw-fig.y_under)*i/16
        for a in range(0,360,15):
            theta=math.radians(a)
            for inner,outer in ((fig.torso,shirt),(shirt,coat)):
                x,_,z=inner.point(a,y); X,_,Z=outer.point(a,y)
                assert (X-x)*math.sin(theta)>=-1e-7
                assert (Z-z)*math.cos(theta)>=-1e-7
    if amount==1.:
        for i in range(5):
            y=fig.y_belt+.06*fig.T*i/4
            a,b=coat.section(y),skirt.section(y)
            for name in ('rx','rzf','rzb'):
                assert getattr(b,name)==pytest.approx(getattr(a,name)+t)
            assert (a.cl,a.cz,a.sq)==pytest.approx((b.cl,b.cz,b.sq))
    # The drape releases into the hanging section without a step at its join.
    for y in (fig.y_belt+.06*fig.T,fig.y_hipw,fig.y_crotch):
        for a in (0.,90.,180.):
            assert math.dist(skirt.point(a,y-1e-5),skirt.point(a,y+1e-5))<1e-3
