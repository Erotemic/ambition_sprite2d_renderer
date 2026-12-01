"""Smooth-family facial accessories and lock construction keep rig contracts."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import Expression
from ambition_sprite2d_renderer.chargen.facial_details import beard_form, spectacles, _front_z
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.hairdesign import curtain_lock, coverage, surface
from ambition_sprite2d_renderer.chargen.headdraw import (
    facial_hair_parts, glasses_parts, hair_parts, hair_thickness,
    _eye_geometry, _eye_point,
)
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def spec(**hair):
    return generate('average_male', 13, {'hair': {'style':'short', **hair},
                     'outfit': {'hat':'none', 'accessories':[], 'wardrobe':[]}})


def context(fig, view):
    return make_ctx(fig,view,Canvas(2.5,(160,580)))


def finite(parts):
    return all(p.els and all('nan' not in e.d.lower() and 'inf' not in e.d.lower()
                              for e in p.els) for p in parts)


@pytest.mark.parametrize('kind',('stubble','mustache','goatee','full_beard','chops'))
def test_beard_parts_are_head_attached_and_preserve_legacy_feature_names(kind):
    fig=build(spec(facial=kind,beard_length=.7))
    bare=build(replace(fig.spec,hair=replace(fig.spec.hair,facial='none')))
    assert fig.joints==bare.joints
    assert fig.head.keys==bare.head.keys
    for view in VIEWS:
        parts=facial_hair_parts(context(fig,view))
        assert finite(parts)
        if view.key in ('front','front_3q','side'):
            assert len(parts)==1
        assert all(p.name=='face_beard' and p.bone=='head'
                   and p.feature=='facial_hair:'+kind and p.z<54.6 for p in parts)


@pytest.mark.parametrize('base',('slim_male','average_male','broad_male','heavy_male'))
def test_length_extends_beard_not_face_and_retains_a_mouth_opening(base):
    s=generate(base,13,{'hair':{'facial':'full_beard','beard_length':0.}})
    a=build(s); b=build(replace(s,hair=replace(s.hair,beard_length=1.)))
    short,long=(beard_form(f,'full_beard') for f in (a,b))
    assert long.loft.bottom-short.loft.bottom==pytest.approx(.64*a.hh)
    for f in (.49,.70,.80):
        for angle in (-70.,-25.,0.,25.,70.):
            assert short.loft.point(angle,a.fy(f))==pytest.approx(long.loft.point(angle,b.fy(f)))
    assert long.coverage(0.,b.fy(b.face['mouth_f']))<0.
    assert long.coverage(0.,b.fy(1.15))>0.
    for form in (short,long):
        assert all(a.y<b.y for a,b in zip(form.loft.keys,form.loft.keys[1:]))
        assert all(math.isfinite(x) for _,p in form.loft.ring(form.loft.bottom) for x in p)


@pytest.mark.parametrize('base',('slim_male','average_female','broad_male','heavy_female'))
def test_spectacles_are_symmetric_fitted_and_temples_attach(base):
    s=generate(base,13,{'outfit':{'accessories':['glasses'],'hat':'none','wardrobe':[]}})
    f=build(s)
    eyes={sgn:_eye_geometry(f,sgn,Expression()) for sgn in (-1.,1.)}
    a,b=spectacles(f,eyes,_eye_point)
    for p,q in zip(a.rim,b.rim):
        assert p==pytest.approx((-q[0],q[1],q[2]))
    for frame in (a,b):
        assert frame.arm[0]==frame.outer
        assert abs(frame.arm[-1][0])>abs(frame.inner[0])
        for x,y,z in frame.rim:
            # Approximate face ring sampling; a frame must not sink deeply
            # into the forehead or orbit at the footprint boundary.
            assert z>=_front_z(f,x,y)-.013*f.hh
    for view in VIEWS:
        parts=glasses_parts(context(f,view))
        assert finite(parts)
        assert all(p.feature=='acc:glasses' and p.bone=='head' for p in parts)
        for p in parts:
            if p.name=='face_glasses_arms':
                assert 50.<p.z<52.
                assert p.backing_for=='face_glasses'
        if view.key=='front': assert any(p.name=='face_glasses' for p in parts)
        if view.key=='back': assert not parts


@pytest.mark.parametrize('cut',('bob','long'))
def test_curtain_geometry_and_tones_share_symmetric_flow(cut):
    for volume in (0.,1.):
        f=build(spec(style=cut,volume=volume))
        lf=surface(f,cut,hair_thickness(f,cut),1.)
        assert lf.bumps
        m=coverage(f,cut,1.)
        for frac in (.18,.36,.62,.81):
            for angle in (18.,45.,72.,108.,156.):
                p,q=lf.point(angle,f.fy(frac)),lf.point(-angle,f.fy(frac))
                assert p==pytest.approx((-q[0],q[1],q[2]))
                assert m(angle,f.fy(frac))==pytest.approx(m(-angle,f.fy(frac)))
                assert curtain_lock(angle,frac,cut)==curtain_lock(-angle,frac,cut)
        for view in (VIEW_BY_KEY['front_3q'],VIEW_BY_KEY['side'],VIEW_BY_KEY['back_3q']):
            parts=hair_parts(context(f,view),cut,'hair:'+cut)
            assert finite(parts)
            assert all(p.feature=='hair:'+cut for p in parts)
            assert any(p.name=='hair' for p in parts)
