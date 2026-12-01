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


@pytest.mark.parametrize('cut', sorted(hairdesign.GATHERED))
@pytest.mark.parametrize('volume,length', ((0.,0.),(0.,1.),(1.,0.),(1.,1.)))
def test_gathered_mass_is_connected_to_scalp_and_finite(cut,volume,length):
    fig=build(spec(cut,volume=volume,length=length))
    t=hair_thickness(fig,cut)
    mass=hairdesign.gathered_mass(fig,cut,t)
    loft=mass.loft
    cap=hairdesign.surface(fig,cut,t,1.)
    assert all(a.y<b.y for a,b in zip(loft.keys,loft.keys[1:]))
    assert loft.keys[0].rx==pytest.approx(0.)
    assert loft.keys[-1].rx==pytest.approx(0.)
    for i in range(40):
        y=loft.top+(loft.bottom-loft.top)*i/39
        assert all(math.isfinite(v) for _,p in loft.ring(y) for v in p)
    y=fig.fy(.24 if cut=='bun' else .37)
    root=loft.section(y)
    rear=cap.point(180.,y)[2]
    # A point of the hair volume is inside the cap, with the other side
    # extending behind it. This avoids an accessory floating off the skull.
    assert loft.point(0.,y)[2]>rear
    assert loft.point(180.,y)[2]<rear
    for a,b in mass.bands:
        assert loft.top<a<b<loft.bottom
        assert loft.section((a+b)/2).rx>0.


@pytest.mark.parametrize('cut', sorted(hairdesign.GATHERED))
def test_gathered_hair_turns_to_the_correct_depth(cut):
    fig=build(spec(cut))
    for v in VIEWS:
        ctx=make_ctx(fig,v,Canvas(2.5,(160,580)))
        parts={p.name:p for p in hair_parts(ctx,cut,'hair:'+cut)}
        assert parts['hair_back'].bone=='head'
        assert parts['hair_back'].feature==parts['hair'].feature
        assert (parts['hair_back'].z>parts['hair'].z)==(v.c<-.2)
        assert parts['hair_back'].z<58.  # hats retain their layer


@pytest.mark.parametrize('cut', ('ponytail','braid'))
def test_tail_length_does_not_move_its_band(cut):
    a,b=(build(spec(cut,length=length)) for length in (0.,1.))
    ma,mb=(hairdesign.gathered_mass(f,cut,hair_thickness(f,cut)) for f in (a,b))
    assert ma.bands[0]==mb.bands[0]
    assert mb.loft.bottom-ma.loft.bottom==pytest.approx(a.hh)


def test_braid_envelope_uses_all_three_interweaving_strands():
    fig=build(spec('braid',length=.8,volume=.8))
    mass=hairdesign.gathered_mass(fig,'braid',hair_thickness(fig,'braid'))
    assert mass.weave is not None
    exposed=set()
    for i in range(12,85):
        y=mass.loft.top+(mass.loft.bottom-mass.loft.top)*i/100
        sec=mass.loft.section(y)
        for a,p in mass.loft.ring(y):
            radii=mass.weave(a,y)
            exposed.add(max(range(3),key=lambda j:radii[j]))
            assert math.hypot(p[0]-sec.cl,p[2]-sec.cz)==pytest.approx(max(radii),abs=1e-7)
    assert exposed=={0,1,2}


@pytest.mark.parametrize('cut', ('short','center_part'))
def test_symmetric_cuts_have_no_off_center_nape(cut):
    fig=build(spec(cut))
    lf=hairdesign.surface(fig,cut,hair_thickness(fig,cut),1.)
    assert lf.keys[0].rx==pytest.approx(0.)
    for i in range(10,90,10):
        y=fig.fy(i/100)
        for angle in (10.,45.,90.,135.):
            a,b=lf.point(angle,y),lf.point(-angle,y)
            assert a==pytest.approx((-b[0],b[1],b[2]))


@pytest.mark.parametrize('cut', sorted(hairdesign.SCULPTED))
@pytest.mark.parametrize('volume', (0., 1.))
def test_sculpted_locks_raise_the_surface_without_exposing_scalp(cut, volume):
    fig = build(spec(cut, volume=volume))
    t = hair_thickness(fig, cut)
    loft = hairdesign.surface(fig, cut, t, 1.)
    margin = hairdesign.coverage(fig, cut, 1.)
    assert loft.keys[0].rx == pytest.approx(0.)
    assert len(loft.ring(fig.fy(.15))) >= 120
    heights = []
    for i in range(2, 73, 3):
        y = fig.fy(i / 100.)
        for a in range(-180, 180, 6):
            if margin(a, y) < .02:
                continue
            p, q = loft.point(a, y), fig.skull.point(a, y)
            angle = math.radians(a)
            radial = (p[0] - q[0])*math.sin(angle) + (p[2] - q[2])*math.cos(angle)
            assert radial >= -.02
            heights.append(sum(b(a, y) for b in loft.bumps))
    assert max(heights) > .25*t
    assert min(heights) >= 0.


@pytest.mark.parametrize('volume', (0., 1.))
def test_cap_fits_raised_hair_including_wardrobe_alternates(volume):
    from ambition_sprite2d_renderer.chargen.draw import _with_slot

    s = spec('short', volume=volume)
    s = replace(s, outfit=replace(s.outfit, wardrobe=['hair:side_part', 'hair:pixie', 'hat:beanie']))
    alt = _with_slot(s, 'hat', 'beanie')
    assert alt.outfit.wardrobe == ['hair:side_part', 'hair:pixie']
    fig = build(alt)
    cuts = ('short', 'side_part', 'pixie')
    t = max(hair_thickness(fig, cut) for cut in cuts) + .45
    hat = hairdesign.fitted_cap_crown(fig, fig.skull.shell(t), cuts)
    for cut in cuts:
        for lateral in (1., -1.):
            hair = hairdesign.surface(fig, cut, hair_thickness(fig, cut), lateral)
            assert hat.top < hair.top
            for i in range(1, 36):
                y = hair.top + (fig.fy(.36) - hair.top)*i/35.
                sec = hat.section(y)
                for _, p in hair.ring(y):
                    rz = sec.rzf if p[2] >= sec.cz else sec.rzb
                    assert (abs(p[0])/sec.rx)**sec.sq + (abs(p[2]-sec.cz)/rz)**sec.sq <= 1.015
