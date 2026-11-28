"""Shared anterior-volume geometry and garment contracts (no art snapshots)."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.bust import BustVolume
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top, outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def spec_for(bust=.55, **body):
    return generate('average_female',13,{'body':{'bust_profile':'natural',
                    'bust':bust,'belly':0.,**body},'outfit':{'top':'tshirt',
                    'top_fit':'fitted','outer':'none','tucked':True}})


def test_bust_knobs_roundtrip_and_defaults():
    a=spec_for(bust_height=.38,bust_width=1.2,bust_lift=-.6)
    b=CharacterSpec.from_json(a.to_json())
    assert b.body.bust_height==.38 and b.body.bust_width==1.2 and b.body.bust_lift==-.6
    classic=generate('average_female',13)
    assert 'bust_height' not in classic.to_dict()['body']
    assert 'bust_width' not in classic.to_dict()['body']
    assert 'bust_lift' not in classic.to_dict()['body']
    legacy=CharacterSpec.from_dict({'base':'average_female','seed':13,'body':{'bust_profile':'natural','bust_sag':.6}})
    assert legacy.body.bust_lift==pytest.approx(-.6)


@pytest.mark.parametrize('base', ['slim_female','average_female','broad_female','heavy_female'])
def test_chest_is_forward_relief_not_ribcage_scaling(base):
    spec=generate(base,13,{'body':{'bust_profile':'natural','bust':0.}})
    a=build(spec)
    b=build(replace(spec,body=replace(spec.body,bust=.9)))
    assert a.joints==b.joints
    assert a.torso.keys==b.torso.keys
    for j in range(25):
        y=a.y_sh+a.T*j/24
        for alpha in range(0,360,15):
            x,Y,z=a.torso.point(alpha,y)
            X,YY,Z=b.torso.point(alpha,y)
            assert (X,YY)==pytest.approx((x,Y),abs=1e-10)
            assert Z>=z-1e-10
            if 90<=alpha<=270: assert Z==pytest.approx(z)
    assert b.torso.shell(.5).forward_bumps==b.torso.forward_bumps
    assert not b.torso.shell(.5,bumps=False).forward_bumps


def test_bust_size_increases_depth_at_same_height_in_turned_views():
    figures=[build(spec_for(b)) for b in (0,.25,.55,.85,1.)]
    y=figures[0].y_sh+.30*figures[0].T
    for view in VIEWS[1:3]:
        values=[max(view.project(p)[0] for _,p in fig.torso.ring(y,144)) for fig in figures]
        assert all(b>a for a,b in zip(values,values[1:])),values
    for fig in figures[1:]:
        volume=fig.torso.forward_bumps[0]
        assert isinstance(volume,BustVolume)
        assert volume.envelope(volume.apex)==pytest.approx(volume.depth)
        assert volume(90.,volume.apex)==0.
        for angle in range(0,180,5):
            assert volume(angle,y)==pytest.approx(volume(-angle,y))


def test_bust_height_and_width_are_separate_controls():
    a=build(spec_for(bust_height=.28,bust_width=.8)).torso.forward_bumps[0]
    b=build(spec_for(bust_height=.39,bust_width=1.2)).torso.forward_bumps[0]
    assert a.apex<b.apex
    assert a.depth==b.depth
    assert a(55.,a.apex)<b(55.,b.apex)


@pytest.mark.parametrize('base', ['slim_female','heavy_female'])
@pytest.mark.parametrize('fit', ['fitted','regular','baggy'])
@pytest.mark.parametrize('height,width',[(.25,.8),(.39,1.2)])
def test_anterior_garment_clearance(base,fit,height,width):
    spec=generate(base,13,{'body':{'bust_profile':'natural','bust':1.,'bust_height':height,'bust_width':width},
                 'outfit':{'top':'shirt','top_fit':fit,'outer':'coat','outer_cut':'workwear','tucked':True}})
    fig=build(spec);ctx=make_ctx(fig,VIEWS[1],Canvas(1,(0,0)))
    shirt=fitted_top(ctx)[1];coat=outer_shell(ctx)
    for i in range(31):
        y=fig.torso.top+(fig.torso.bottom-fig.torso.top)*i/30
        for a in range(0,360,10):
            sa,ca=math.sin(math.radians(a)),math.cos(math.radians(a))
            for inner,outer in ((fig.torso,shirt),(shirt,coat)):
                x,_,z=inner.point(a,y);X,_,Z=outer.point(a,y)
                assert (X-x)*sa>=-1e-8,(base,fit,y,a)
                assert (Z-z)*ca>=-1e-8,(base,fit,y,a)


def test_lift_changes_apex_and_vertical_support_not_depth_or_joints():
    low=build(spec_for(bust_lift=0.))
    high=build(spec_for(bust_lift=-1.))
    a,b=low.torso.forward_bumps[0],high.torso.forward_bumps[0]
    assert low.joints==high.joints and low.torso.keys==high.torso.keys
    assert b.apex-a.apex==pytest.approx(.05*low.T)
    assert a.depth==b.depth and a.width==b.width
    assert b.upper_extent>a.upper_extent and b.lower_span<a.lower_span
    for volume in (a,b):
        assert volume.upper_extent>0 and volume.lower_span>0


@pytest.mark.parametrize('base', ['slim_female','average_female','broad_female','heavy_female'])
def test_upper_chest_has_no_shoulder_level_forward_peak(base):
    # This is a shared geometric contract, not a pixel snapshot: the
    # clavicle-to-rib-cage slope should not create a second apex.
    for amount in (0.,.44,.55,1.):
        spec=generate(base,13,{'body':{'bust_profile':'natural','bust':amount,'belly':0.},
                       'outfit':{'top':'tshirt','top_fit':'fitted','outer':'none','tucked':True}})
        fig=build(spec)
        shirt=fitted_top(make_ctx(fig,VIEWS[2],Canvas(1,(0,0))))[1]
        for loft in (fig.torso,shirt):
            ys=[fig.torso.top+(fig.y_chest-fig.torso.top)*i/40 for i in range(41)]
            depth=[max(p[2] for _,p in loft.ring(y,72)) for y in ys]
            assert all(b>=a-1e-8 for a,b in zip(depth,depth[1:])),(base,amount,depth)
        assert fig.torso.section(fig.torso.top)==fig.neck.section(fig.torso.top)


def test_natural_shoulder_is_independent_of_bust_and_has_no_legacy_forward_offset():
    spec=spec_for(bust=.55)
    natural=build(spec)
    classic=build(replace(spec,body=replace(spec.body,bust_profile='classic')))
    for side in ('left','right'):
        a=natural.joints[side+'_shoulder']; b=classic.joints[side+'_shoulder']
        assert abs(a[0])<abs(b[0]) and a[1]<b[1] and a[2]<b[2]
        for distal in ('elbow','wrist','handtip'):
            assert math.dist(a,natural.joints[side+'_'+distal])==pytest.approx(math.dist(b,classic.joints[side+'_'+distal]))
    assert natural.joints['waist']==classic.joints['waist']
    assert natural.joints['neck']==classic.joints['neck']


@pytest.mark.parametrize('fit',['fitted','regular','baggy'])
def test_settled_bust_garments_clear_anatomy(fit):
    spec=generate('average_female',13,{'body':{'bust_profile':'natural','bust':1.,'bust_height':.39,'bust_lift':-1.},
                       'outfit':{'top':'shirt','top_fit':fit,'outer':'coat','outer_cut':'workwear','tucked':True}})
    fig=build(spec);ctx=make_ctx(fig,VIEWS[1],Canvas(1,(0,0)))
    shirt=fitted_top(ctx)[1];coat=outer_shell(ctx)
    for i in range(31):
        y=fig.torso.top+(fig.torso.bottom-fig.torso.top)*i/30
        for a in range(0,360,10):
            sa,ca=math.sin(math.radians(a)),math.cos(math.radians(a))
            for inside,outside in ((fig.torso,shirt),(shirt,coat)):
                x,_,z=inside.point(a,y);X,_,Z=outside.point(a,y)
                assert (X-x)*sa>=-1e-8 and (Z-z)*ca>=-1e-8
