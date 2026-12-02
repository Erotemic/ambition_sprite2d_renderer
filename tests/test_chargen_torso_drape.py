"""Drape relief, material construction and garment clearance contracts."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top, outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.torso_drape import relief, top_folds


def resolved(base='average_male', **outfit):
    fig = build(generate(base,13,{'outfit': {'outer':'none','accessories':[],
                                            'top':'shirt','tucked':False,**outfit}}))
    ctx = make_ctx(fig,VIEWS[0],Canvas(1,(0,0)))
    profile,shell = fitted_top(ctx)
    hem = min(float(ctx.plan['top_hem']),fig.y_crotch)
    gathered = bool(ctx.plan['tucked'] or (fig.spec.outfit.top=='tunic' and 'belt' in fig.spec.outfit.accessories))
    return fig,ctx,profile,shell,top_folds(fig,profile,hem,gathered)


@pytest.mark.parametrize('top', ['tshirt','shirt','blouse','sweater','tunic'])
@pytest.mark.parametrize('tucked', [False,True])
def test_fold_fields_are_bounded_and_taper_before_garment_edges(top,tucked):
    fig,ctx,p,shell,folds = resolved(top=top,tucked=tucked,top_fit='baggy',top_bagginess=.8)
    assert folds
    bump = relief(folds)
    for fold in folds:
        assert fold.top >= fig.y_chest
        assert fold.bottom < min(ctx.plan['top_hem'],fig.y_crotch)
        assert fold.section(fold.top)[1:] == (0.,0.)
        assert fold.section(fold.bottom)[1:] == (0.,0.)
        y=(fold.top+fold.bottom)/2
        a,w,h = fold.section(y)
        assert w>0 and h>0
        assert bump(a,y) >= h
        assert bump(a,y) == pytest.approx(bump(-a,y))
    for y in (fig.y_nb,fig.y_chest,min(ctx.plan['top_hem'],fig.y_crotch)):
        assert all(bump(a,y)==0. for a in range(-180,180,10))


def test_fit_controls_fold_strength_without_moving_bones():
    tight,_,_,_,f = resolved(top_fit='fitted')
    loose,_,_,_,g = resolved(top_fit='baggy',top_bagginess=1.)
    assert tight.joints == loose.joints
    assert max(x.height for x in g) > 2*max(x.height for x in f)
    assert max(x.contrast for x in g) > max(x.contrast for x in f)


def test_gathered_folds_converge_above_waist_and_knit_is_broader():
    fig,_,_,_,folds = resolved(top='shirt',tucked=True,top_fit='baggy')
    _,_,_,_,knit = resolved(top='sweater',tucked=True,top_fit='baggy')
    assert max(f.bottom for f in folds) < fig.y_belt
    assert abs(folds[0].a1) < abs(folds[0].a0)
    assert max(f.width for f in knit) > max(f.width for f in folds)


def test_classic_profile_keeps_existing_drape():
    fig,ctx,p,_,_ = resolved(top_fit='baggy')
    classic = build(replace(fig.spec,body=replace(fig.spec.body,neck_profile='classic')))
    assert top_folds(classic,p,ctx.plan['top_hem'],False) == ()


@pytest.mark.parametrize('base', ['slim_male','heavy_male','average_female'])
@pytest.mark.parametrize('top', ['shirt','blouse','sweater'])
def test_ridged_cloth_and_outer_layer_clearance(base,top):
    fig,ctx,_,shirt,folds = resolved(base,top=top,top_fit='baggy',top_bagginess=1.,outer='cardigan')
    coat = outer_shell(ctx)
    # Check ridge centers as well as the cross-section between ridges.
    for f in folds:
        for i in range(1,8):
            y=f.top+(f.bottom-f.top)*i/8.
            a,w,_=f.section(y)
            for alpha in (a-w,a,a+w):
                theta=math.radians(alpha)
                for inner,outer in ((fig.torso,shirt),(shirt,coat)):
                    x,_,z = inner.point(alpha,y)
                    X,_,Z = outer.point(alpha,y)
                    assert (X-x)*math.sin(theta) >= -1e-7
                    assert (Z-z)*math.cos(theta) >= -1e-7
