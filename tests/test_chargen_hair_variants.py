"""Authored hair vocabulary: independent geometry and replaceable tracks."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import hairdesign as H, spec as S, applies
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import _with_slot
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.headdraw import hair_parts, hair_thickness
from ambition_sprite2d_renderer.chargen.rig import one_sided
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def sample(cut, volume=.65, length=.5):
    return S.generate('average_female', 13, {
        'body': {'age': .30}, 'hair': {'style': cut, 'volume': volume, 'length': length},
        'outfit': {'hat': 'none', 'accessories': [], 'wardrobe': []}})


@pytest.mark.parametrize('cut', S.HAIR_STYLE_VARIANTS)
def test_new_styles_are_explicit_choices_and_keep_anatomy(cut):
    s = sample(cut)
    assert S.validate(s) == []
    assert S.CharacterSpec.from_json(s.to_json()) == s
    base = replace(s, hair=replace(s.hair, style='bald'))
    f, bare = build(s), build(base)
    assert f.joints == bare.joints
    assert f.skull.keys == bare.skull.keys
    assert f.head.keys == bare.head.keys
    # These choices must remain selectable wardrobe parts, not baked heads.
    wardrobe = replace(base, outfit=replace(base.outfit, wardrobe=['hair:'+cut]))
    assert S.validate(wardrobe) == []
    alt = _with_slot(wardrobe, 'hair', cut)
    assert alt.hair.style == cut and not alt.outfit.wardrobe
    assert cut in applies.REQUIRES['hair.volume'][1]
    for v in VIEWS:
        ctx = make_ctx(f, v, Canvas(2.5, (160, 580)))
        parts = hair_parts(ctx, cut, 'hair:'+cut)
        assert len({p.name for p in parts}) == len(parts)
        assert all(p.bone == 'head' and p.feature == 'hair:'+cut for p in parts)
        assert any(p.name == 'hair' for p in parts)
        if cut == 'twin_braids':
            tails = [p for p in parts if p.name.startswith('hair_braid_')]
            assert len(tails) == 2 and all(p.backing_for == 'hair' for p in tails)
            assert all(p.z < 50. for p in tails)
        assert all(p.els and all('nan' not in el.d.lower() and 'inf' not in el.d.lower()
                                 for el in p.els) for p in parts)


@pytest.mark.parametrize('volume', (0., 1.))
def test_twin_braid_roots_and_length_are_independent(volume):
    short, long = (build(sample('twin_braids', volume, length)) for length in (0., 1.))
    a, b = (H.twin_braids(f, hair_thickness(f, 'twin_braids')) for f in (short, long))
    assert 'twin_braids' in applies.REQUIRES['hair.length'][1]
    for x, y in zip(a, b):
        assert x.bands[0] == y.bands[0]
        assert x.loft.keys[:4] == y.loft.keys[:4]
        assert y.loft.bottom - x.loft.bottom == pytest.approx(1.16*long.hh)
        assert y.weave is not None
        assert all(k.rx >= 0 for k in y.loft.keys)
        assert all(k.y < l.y for k,l in zip(y.loft.keys,y.loft.keys[1:]))
    # The same weave is mirrored, not two unrelated decorative curves.
    for f in (.1,.3,.5,.7,.9):
        y = b[0].loft.top+f*(b[0].loft.bottom-b[0].loft.top)
        for angle in range(-180,180,30):
            p,q = b[0].loft.point(angle,y), b[1].loft.point(-angle,y)
            assert p == pytest.approx((-q[0],q[1],q[2]))
        if y > long.y_sh+.13*long.hh:
            sec = long.torso.section(y)
            assert min(p[2] for _,p in b[0].loft.ring(y)) > sec.cz+sec.rzf


@pytest.mark.parametrize('cut', ('curly', 'afro'))
def test_curl_geometry_is_seeded_bounded_and_symmetric(cut):
    f = build(sample(cut))
    t = hair_thickness(f, cut)
    lf = H.surface(f, cut, t, 1.)
    top = (lf.top-f.crown)/f.hh
    sites = H.curl_sites(f.spec.seed,cut,top)
    assert sites == H.curl_sites(f.spec.seed,cut,top)
    assert sites != H.curl_sites(f.spec.seed+1,cut,top)
    field = H.curl_field(f,cut,top)
    heights = []
    for i in range(20):
        frac = top+(0.75-top)*i/19.
        for a in range(0,180,6):
            p,q = lf.point(a,f.fy(frac)),lf.point(-a,f.fy(frac))
            assert p == pytest.approx((-q[0],q[1],q[2]))
            h,x,v,gap = field(a,frac)
            assert all(math.isfinite(z) for z in (h,x,v,gap))
            assert 0. <= gap <= h <= 1.3
            heights.append(h)
    assert max(heights)-min(heights)>.5


def test_undercut_wardrobe_requests_handed_views():
    s=sample('undercut')
    assert one_sided(s)
    assert one_sided(replace(s,hair=replace(s.hair,style='bald'),
                             outfit=replace(s.outfit,wardrobe=['hair:undercut'])))


@pytest.mark.parametrize('kind', ('beanie', 'helmet'))
def test_headwear_encloses_tall_and_handed_wardrobe_hair(kind):
    from ambition_sprite2d_renderer.chargen import headwear

    cuts = ('pompadour', 'undercut', 'afro')
    fig = build(sample('pompadour', volume=1.))
    hat = headwear.crown(fig, kind, cuts)
    for cut in cuts:
        for lateral in ((1., -1.) if cut in H.ASYMMETRIC else (1.,)):
            lf = H.surface(fig, cut, hair_thickness(fig, cut), lateral)
            cover = H.coverage(fig, cut, lateral)
            assert hat.top < lf.top
            for i in range(1, 32):
                y = lf.top+(min(lf.bottom,fig.fy(.57))-lf.top)*i/31.
                sec = hat.section(y)
                for a,p in lf.ring(y):
                    if cover(a,y)<0. or y>fig.fy(headwear.hem(fig,kind,a)):
                        continue
                    rz=sec.rzf if p[2]>=sec.cz else sec.rzb
                    assert math.hypot(p[0]/sec.rx,(p[2]-sec.cz)/rz)<=1.015
