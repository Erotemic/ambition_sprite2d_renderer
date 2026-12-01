"""The beanie and helmet share an enclosing fit, but have distinct hems."""
import math
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.chargen import headwear, hairdesign
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import _with_slot
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.headdraw import hair_thickness, hat_parts
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


@pytest.mark.parametrize('kind', ('beanie', 'helmet'))
@pytest.mark.parametrize('base,cuts', (
    ('average_female', ('side_part', 'pixie', 'short')),
    ('broad_male', ('buzz', 'curly')),
    ('heavy_female', ('bald', 'afro')),
))
def test_crown_encloses_head_and_wardrobe_hair(kind, base, cuts):
    s = generate(base, 17, {'hair': {'style': cuts[0], 'volume': 1.},
                            'outfit': {'hat': 'none', 'wardrobe': [
                                *('hair:'+cut for cut in cuts[1:]), 'hat:'+kind]}})
    alt = _with_slot(s, 'hat', kind)
    assert alt.outfit.wardrobe == ['hair:'+cut for cut in cuts[1:]]
    fig = build(alt)
    lf = headwear.crown(fig, kind, cuts)
    assert lf.top < fig.skull.top
    assert all(a.y < b.y for a,b in zip(lf.keys,lf.keys[1:]))
    assert headwear.hem(fig,kind,0.) < fig.face['brow_f']
    surfaces = list(headwear.fitting_surfaces(fig,cuts))
    for cut in cuts:
        if cut in hairdesign.ASYMMETRIC:
            surfaces.append((hairdesign.surface(fig,cut,hair_thickness(fig,cut),-1.),
                             hairdesign.coverage(fig,cut,-1.)))
    for src, cover in surfaces:
        assert lf.top < src.top
        # Sample between crown fitting levels, not just its keys.
        for i in range(43):
            y = src.top + (min(src.bottom,fig.fy(.59))-src.top)*i/42.
            sec = lf.section(y)
            for a,p in src.ring(y):
                if ((cover is not None and cover(a,y)<0.) or
                        (y-fig.crown)/fig.hh > headwear.hem(fig,kind,a)):
                    continue
                rz = sec.rzf if p[2]>=sec.cz else sec.rzb
                assert math.hypot(p[0]/sec.rx,(p[2]-sec.cz)/rz) <= 1.01
    for view in VIEWS:
        parts=hat_parts(make_ctx(fig,view,Canvas(2.5,(160,580))),kind,'#48716b','hat:'+kind)
        assert len(parts)==1
        part=parts[0]
        assert (part.name,part.bone,part.feature)==('hat_'+kind,'head','hat:'+kind)
        assert all('nan' not in el.d.lower() and 'inf' not in el.d.lower() for el in part.els)


def test_headwear_materials_have_distinct_construction():
    fig=build(generate('average_male',13,{'hair':{'style':'bald'}}))
    beanie=headwear.crown(fig,'beanie',('bald',))
    helmet=headwear.crown(fig,'helmet',('bald',))
    assert beanie.top < helmet.top
    assert headwear.hem(fig,'beanie',90.) > headwear.hem(fig,'helmet',90.)
    assert headwear.hem(fig,'helmet',180.) > headwear.hem(fig,'helmet',90.)
    # Both hems are symmetric: the same garment can be worn with a handed cut.
    for kind in ('beanie','helmet'):
        for a in range(0,181,5):
            assert headwear.hem(fig,kind,a)==pytest.approx(headwear.hem(fig,kind,-a))
