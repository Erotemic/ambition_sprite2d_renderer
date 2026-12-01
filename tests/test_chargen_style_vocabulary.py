"""Authored facial hair and eyewear options preserve existing rig contracts."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import spec as S
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.face import Expression
from ambition_sprite2d_renderer.chargen.facial_details import beard_form, spectacles, _front_z
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.headdraw import facial_hair_parts, glasses_parts, _eye_geometry, _eye_point
from ambition_sprite2d_renderer.chargen.rig import draw_views
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def sample(base='average_male', **hair):
    return S.generate(base,13,{'hair':{'style':'short','facial':'none',**hair},
                          'outfit':{'hat':'none','accessories':[],'wardrobe':[]}})


def context(fig,view):
    return make_ctx(fig,view,Canvas(2.5,(160,580)))


def finite(parts):
    return all(p.els and all('nan' not in e.d.lower() and 'inf' not in e.d.lower()
                              for e in p.els) for p in parts)


@pytest.mark.parametrize('kind',S.FACIAL_HAIR_VARIANTS)
def test_facial_hair_variants_are_explicit_head_parts(kind):
    original=sample()
    s=replace(original,hair=replace(original.hair,facial=kind,beard_length=.5))
    assert S.validate(s)==[]
    assert S.CharacterSpec.from_json(s.to_json())==s
    fig,bare=build(s),build(original)
    assert fig.joints==bare.joints
    assert fig.skull.keys==bare.skull.keys
    assert fig.head.keys==bare.head.keys
    form=beard_form(fig,kind)
    assert all(a.y<b.y for a,b in zip(form.loft.keys,form.loft.keys[1:]))
    mf=fig.face['mouth_f']
    for frac in (.65,mf,.88,.96):
        for angle in (5.,15.,25.,40.,65.,90.):
            assert form.mustache(angle,fig.fy(frac))==pytest.approx(form.mustache(-angle,fig.fy(frac)))
            assert form.coverage(angle,fig.fy(frac))==pytest.approx(form.coverage(-angle,fig.fy(frac)))
    for view in VIEWS:
        parts=facial_hair_parts(context(fig,view))
        assert finite(parts)
        if view.key in ('front','front_3q','side'):
            assert len(parts)==1
        assert all(p.feature=='facial_hair:'+kind and p.bone=='head' and p.z<54.6 for p in parts)


@pytest.mark.parametrize('kind',('boxed_beard','van_dyke'))
def test_new_beard_length_does_not_change_skull_and_clears_mouth(kind):
    for base in ('slim_male','broad_male','heavy_male'):
        s=sample(base,facial=kind,beard_length=0.)
        a,b=build(s),build(replace(s,hair=replace(s.hair,beard_length=1.)))
        short,long=beard_form(a,kind),beard_form(b,kind)
        assert short.loft.bottom<long.loft.bottom
        assert a.head.keys==b.head.keys
        assert a.joints==b.joints
        assert long.coverage(0.,b.fy(b.face['mouth_f']))<0.
        assert all(math.isfinite(x) for _,p in long.loft.ring(long.loft.bottom) for x in p)


@pytest.mark.parametrize('kind',S.EYEWEAR_VARIANTS)
def test_eyewear_fit_and_view_visibility(kind):
    for base in ('slim_male','average_female','broad_male','heavy_female'):
        s=sample(base)
        s=replace(s,outfit=replace(s.outfit,accessories=[kind]))
        assert S.validate(s)==[]
        assert S.CharacterSpec.from_json(s.to_json())==s
        f=build(s)
        eyes={sign:_eye_geometry(f,sign,Expression()) for sign in (-1.,1.)}
        a,b=spectacles(f,eyes,_eye_point,kind)
        for p,q in zip(a.rim,b.rim):
            assert p==pytest.approx((-q[0],q[1],q[2]))
        for frame in (a,b):
            assert frame.inner in frame.rim and frame.outer in frame.rim
            assert frame.arm[0]==frame.outer
            assert abs(frame.arm[-1][0])>abs(frame.inner[0])
            for x,y,z in frame.rim:
                assert z>=_front_z(f,x,y)+.010*f.hh
        for key in ('front','front_3q','side','back_3q','back'):
            parts=glasses_parts(context(f,VIEW_BY_KEY[key]))
            assert finite(parts)
            assert all(p.feature=='acc:'+kind and p.bone=='head' for p in parts)
            if key=='front': assert any(p.name=='face_glasses' for p in parts)
            if key=='back': assert not parts


def test_eyewear_styles_produce_distinct_head_space_perimeters():
    f=build(sample())
    eyes={sign:_eye_geometry(f,sign,Expression()) for sign in (-1.,1.)}
    rims=[spectacles(f,eyes,_eye_point,k)[0].rim for k in S.EYEWEAR]
    assert len(set(rims))==len(S.EYEWEAR)


def test_eyewear_wardrobe_alternates_use_independent_feature_keys():
    s=sample()
    s=replace(s,outfit=replace(s.outfit,accessories=['glasses'],wardrobe=['acc:sunglasses','acc:round_glasses']))
    assert S.validate(s)==[]
    _,drawn=draw_views(s,[VIEW_BY_KEY['front_3q']])
    parts=drawn[0].parts
    assert len({p.name for p in parts})==len(parts)
    for k in ('sunglasses','round_glasses'):
        alt=[p for p in parts if p.name.endswith('@'+k)]
        assert any(p.name=='face_glasses@'+k for p in alt)
        assert all(p.feature=='acc:'+k for p in alt)
        for p in alt:
            if p.name.startswith('face_glasses_arms'):
                assert p.backing_for=='face_glasses@'+k
    invalid=replace(s,outfit=replace(s.outfit,accessories=['glasses','sunglasses']))
    assert any('choose only one eyewear' in e for e in S.validate(invalid))


def test_random_generation_does_not_select_new_variants():
    for base in S.BASES:
        for seed in range(12):
            s=S.generate(base,seed)
            assert s.hair.facial not in S.FACIAL_HAIR_VARIANTS
            assert not (set(s.outfit.accessories)&set(S.EYEWEAR_VARIANTS))


def test_nonhuman_legacy_glasses_are_not_replaced():
    s=sample()
    s=replace(s,head=replace(s.head,species='dog'),outfit=replace(s.outfit,accessories=['glasses']))
    f=build(s)
    assert glasses_parts(context(f,VIEW_BY_KEY['front']))
    for kind in S.EYEWEAR_VARIANTS:
        f=build(replace(s,outfit=replace(s.outfit,accessories=[kind])))
        assert not glasses_parts(context(f,VIEW_BY_KEY['front']))
