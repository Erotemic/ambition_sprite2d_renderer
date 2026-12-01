"""Regression checks for the procedural human hair mass and depth layers."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import hairdesign
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.headdraw import hair_parts, hair_thickness
from ambition_sprite2d_renderer.chargen.rig import one_sided
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def spec(cut, **hair):
    return generate('average_female', 17, {'hair': {'style': cut, **hair},
                    'outfit': {'hat': 'none', 'accessories': [], 'wardrobe': []}})


@pytest.mark.parametrize('cut', sorted(hairdesign.CUTS))
def test_hair_surface_and_tracks_across_all_five_views(cut):
    fig = build(spec(cut))
    for volume in (0., 1.):
        f = build(replace(fig.spec, hair=replace(fig.spec.hair, volume=volume)))
        loft = hairdesign.surface(f, cut, hair_thickness(f, cut), 1.)
        assert all(a.y < b.y for a, b in zip(loft.keys, loft.keys[1:]))
        assert all(min(k.rx,k.rzf,k.rzb) >= 0 for k in loft.keys)
        for i in range(20):
            y = loft.top + (loft.bottom-loft.top)*i/19
            assert all(math.isfinite(x) for _,p in loft.ring(y) for x in p)
    for view in VIEWS:
        ctx = make_ctx(fig, view, Canvas(2.5, (160,580)))
        parts = hair_parts(ctx, cut, 'hair:'+cut)
        assert any(p.name == 'hair' for p in parts), (cut,view.key)
        assert len({p.name for p in parts}) == len(parts)
        assert all(p.feature == 'hair:'+cut and p.bone == 'head' for p in parts)
        assert all(p.els and all('nan' not in el.d.lower() and 'inf' not in el.d.lower()
                                 for el in p.els) for p in parts)


@pytest.mark.parametrize('cut', sorted(hairdesign.ASYMMETRIC))
def test_handed_hair_geometry_and_wardrobe_request_real_left_rows(cut):
    s = spec(cut)
    fig = build(s)
    assert one_sided(s)
    assert one_sided(replace(s, hair=replace(s.hair, style='bald'),
                             outfit=replace(s.outfit, wardrobe=['hair:'+cut])))
    t = hair_thickness(fig,cut)
    a = hairdesign.surface(fig,cut,t,1.)
    b = hairdesign.surface(fig,cut,t,-1.)
    m = hairdesign.coverage(fig,cut,1.)
    n = hairdesign.coverage(fig,cut,-1.)
    for y in (fig.fy(.10),fig.fy(.30),fig.fy(.50)):
        for angle in (-120,-40,-20,0,20,40,120):
            p,q=a.point(angle,y),b.point(-angle,y)
            assert p == pytest.approx((-q[0],q[1],q[2]))
            assert m(angle,y) == pytest.approx(n(-angle,y))
    assert hairdesign.hairline(fig,cut,-25) != hairdesign.hairline(fig,cut,25)


@pytest.mark.parametrize('cut', ('bob','long'))
def test_far_curtain_is_behind_the_face_and_removed_with_replaced_hair(cut):
    fig = build(spec(cut))
    ctx = make_ctx(fig,VIEW_BY_KEY['front_3q'],Canvas(2.5,(160,580)))
    parts = {p.name:p for p in hair_parts(ctx,cut,'hair:'+cut)}
    assert parts['hair_far'].z < 50. < parts['hair'].z
    assert parts['hair_far'].backing_for == 'hair'


def test_legacy_families_and_nonhuman_heads_do_not_use_new_cuts():
    s = spec('pixie')
    for legacy in ('classic','anatomical'):
        f = build(replace(s,face=replace(s.face,construction=legacy)))
        assert not hairdesign.supported(f,'pixie')
    animal = build(replace(s,head=replace(s.head,species='dog')))
    assert not hairdesign.supported(animal,'pixie')
    fig=build(spec('bald'))
    assert not hair_parts(make_ctx(fig,VIEW_BY_KEY['front'],Canvas(2.5,(160,580))), 'bald','hair:bald')
