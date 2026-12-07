"""New helmets preserve real wardrobe tracks and fit shared scalp geometry."""
import pytest

from ambition_sprite2d_renderer.chargen import helmetdesign, headwear, spec as S
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import _with_slot
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.headdraw import hat_parts
from ambition_sprite2d_renderer.chargen.svgout import Canvas


@pytest.mark.parametrize('kind', helmetdesign.VARIANTS)
@pytest.mark.parametrize('base,cuts', [
    ('average_female', ('pixie','side_part')),
    ('broad_male', ('bald','curly')),
    ('heavy_female', ('bald','afro')),
])
def test_variant_covers_fitted_scalp(kind,base,cuts):
    s=S.generate(base,17,{'hair':{'style':cuts[0],'volume':1.},
        'outfit':{'hat':'none','wardrobe':['hair:'+c for c in cuts[1:]]+['hat:'+kind]}})
    assert not S.validate(s)
    alt=_with_slot(s,'hat',kind)
    assert alt.outfit.wardrobe==['hair:'+c for c in cuts[1:]]
    assert S.CharacterSpec.from_json(alt.to_json())==alt
    fig=build(alt)
    shell=helmetdesign.crown(fig,kind,cuts)
    assert shell.top<fig.skull.top
    assert all(a.y<b.y for a,b in zip(shell.keys,shell.keys[1:]))
    if kind not in ('great_helm',helmetdesign.GA_CLOSED):
        assert helmetdesign.hem(fig,kind,0.)<fig.face['brow_f']
    else:
        assert min(helmetdesign.hem(fig,kind,a) for a in range(-180,180,5))>1.
    for lf,cover in headwear.fitting_surfaces(fig,cuts):
        end=min(lf.bottom,shell.bottom)
        for i in range(45):
            y=lf.top+(end-lf.top)*i/44.
            k=shell.section(y)
            for a,p in lf.ring(y):
                if (cover is not None and cover(a,y)<0.) or (y-fig.crown)/fig.hh>helmetdesign.hem(fig,kind,a):
                    continue
                # Check the base superellipse. Relief only expands it.
                rz=k.rzf if p[2]>=k.cz else k.rzb
                radial=(abs(p[0]-k.cl)/k.rx)**k.sq+(abs(p[2]-k.cz)/rz)**k.sq
                assert radial<=1.035, (kind,base,radial,a,y)


@pytest.mark.parametrize('kind', helmetdesign.VARIANTS)
def test_variant_is_one_head_bound_wardrobe_feature_in_all_views(kind):
    s=S.generate('average_male',13,{'hair':{'style':'short'},'outfit':{'hat':kind}})
    fig=build(s)
    for view in VIEWS:
        parts=hat_parts(make_ctx(fig,view,Canvas(2.5,(160,580))),kind,'#9ca9b3','hat:'+kind)
        assert len(parts)==1
        p=parts[0]
        assert (p.name,p.bone,p.feature)==('hat_'+kind,'head','hat:'+kind)
        assert p.els and all('nan' not in el.d.lower() and 'inf' not in el.d.lower() for el in p.els)


@pytest.mark.parametrize('kind', helmetdesign.VARIANTS)
def test_variant_nonhuman_fallback_keeps_the_feature_name(kind):
    s=S.generate('average_male',3,{'head':{'species':'alligator'},'outfit':{'hat':kind}})
    fig=build(s)
    assert not headwear.supports(fig,(s.hair.style,))
    for view in VIEWS:
        parts=hat_parts(make_ctx(fig,view,Canvas(2.5,(160,580))),kind,'#9ca9b3','hat:'+kind)
        assert len(parts)==1 and parts[0].name=='hat_'+kind and parts[0].feature=='hat:'+kind


def test_helmets_are_not_random_civilian_hats():
    for seed in range(100):
        assert S.generate('average_male',seed).outfit.hat not in helmetdesign.VARIANTS


def test_helmet_profiles_have_distinct_physical_shapes():
    fig=build(S.generate('average_male',13,{'hair':{'style':'bald'}}))
    assert helmetdesign.hem(fig,'sallet',180)>headwear.hem(fig,'helmet',180)
    assert helmetdesign.hem(fig,'authority_helmet',90)>headwear.hem(fig,'helmet',90)
    assert helmetdesign.hem(fig,'hard_hat',180)<helmetdesign.hem(fig,'sallet',180)
    closed=helmetdesign.crown(fig,'great_helm',('bald',))
    assert closed.bottom>fig.chin
    assert closed.section(fig.fy(.5)).sq>3.
    # The full plate must also enclose the protruding nose and chin.
    for i in range(41):
        y=fig.fy(.20+.80*i/40.)
        k=closed.section(y)
        for _,p in fig.head.ring(y):
            rz=k.rzf if p[2]>=k.cz else k.rzb
            assert (abs(p[0])/k.rx)**k.sq+(abs(p[2]-k.cz)/rz)**k.sq<=1.


@pytest.mark.parametrize('family', ('standard','crew'))
def test_open_face_helmet_pixels_keep_the_eyes_visible(family):
    """Reuse bare drawn views to check actual feature layering, not just hem y."""
    from dataclasses import replace
    import io
    import numpy as np
    from PIL import Image
    from ambition_sprite2d_renderer.authoring.svg_parts import _svg_to_png_bytes
    from ambition_sprite2d_renderer.chargen.face import eyes_part
    from ambition_sprite2d_renderer.chargen.family import family_of
    from ambition_sprite2d_renderer.chargen.rig import CELL_W, GROUND, UNIT, character_svg, draw_views
    from ambition_sprite2d_renderer.chargen.svgout import using
    # The default family is called 'standard' in the test, but the schema
    # resolves the default itself, so don't override the family for that case.
    overrides={'hair':{'style':'bald','facial':'none'},'outfit':{'hat':'none','accessories':[],'wardrobe':[]}}
    if family=='crew':overrides['family']='crew'
    s=S.generate('slim_female',3,overrides)
    def px(sp,fig,dv,state=None):
        xml=character_svg(sp,[dv.view],joints=False,drawn=(fig,[dv]),state=state)
        return np.asarray(Image.open(io.BytesIO(_svg_to_png_bytes(xml,25.4*3.0/UNIT))).convert('RGBA'),dtype=np.int16)
    def changed(a,b):return np.abs(a-b).sum(axis=2)>60
    for view in VIEWS[:3]:
        fig,drawn=draw_views(s,[view]);dv=drawn[0]
        bare=px(s,fig,dv)
        eye_off=px(s,fig,dv,{eyes_part('neutral')+'_vis':0})
        eye=changed(bare,eye_off)&(bare[...,3]==255)&(eye_off[...,3]==255)
        assert eye.sum()>=10
        ctx=make_ctx(fig,view,Canvas(UNIT,(CELL_W/2,GROUND)))
        for kind in helmetdesign.VARIANTS:
            sp=replace(s,outfit=replace(s.outfit,hat=kind))
            with using(family_of(sp).style):
                parts=hat_parts(ctx,kind,'#8b9ba4','hat:'+kind)
            with_hat=replace(dv,parts=sorted(dv.parts+parts,key=lambda p:p.z))
            img=px(sp,fig,with_hat)
            ratio=(eye&changed(bare,img)).sum()/eye.sum()
            if kind in ('great_helm',helmetdesign.GA_CLOSED):
                # The slit may have a similar dark color to the eye. Check
                # that toggling the eyes makes no visible change instead.
                hidden=px(sp,fig,with_hat,{eyes_part('neutral')+'_vis':0})
                assert not changed(img,hidden).any(),(family,view.key,kind)
            elif kind in ('authority_enforcement_helmet','authority_ops_helmet'):
                # A tinted shield intentionally changes eye pixels. The eyes
                # must remain distinguishable through the glass.
                hidden=px(sp,fig,with_hat,{eyes_part('neutral')+'_vis':0})
                assert (eye&changed(img,hidden)).sum() >= .25*eye.sum(),(family,view.key,kind)
            else:
                assert ratio<=.05,(family,view.key,kind,ratio)


@pytest.mark.parametrize('slug,kind', (
    ('valley_knight','sallet'),('frontier_crane_driver','hard_hat'),
    ('eureka_pryce','hard_hat'),('math_kleinbottle','hard_hat'),
))
def test_authored_helmet_assignments(slug,kind):
    from ambition_sprite2d_renderer.targets.characters import townsfolk
    s=townsfolk.load(townsfolk.SPECS/(slug+'.chargen.yaml'))[0]
    assert s.outfit.hat==kind and not S.validate(s)
    fig=build(s)
    for view in VIEWS:
        parts=hat_parts(make_ctx(fig,view,Canvas(2.5,(160,580))),kind,s.outfit.hat_color,'hat:'+kind)
        assert parts and parts[0].feature=='hat:'+kind
