"""Geometry and rig contracts for optional natural chest / canvas workwear."""
import math
from dataclasses import replace

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.garment import fitted_top, outer_shell
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.spec import CharacterSpec, generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas


def test_optional_cut_and_bust_profile_roundtrip():
    old = generate('average_female', 4)
    assert 'bust_profile' not in old.to_dict()['body']
    assert 'outer_cut' not in old.to_dict()['outfit']
    spec = generate('average_female', 4, {'body': {'bust_profile': 'natural'},
                    'outfit': {'outer': 'coat', 'outer_cut': 'workwear'}})
    new = CharacterSpec.from_json(spec.to_json())
    assert new.body.bust_profile == 'natural'
    assert new.outfit.outer_cut == 'workwear'


@pytest.mark.parametrize('base,bust', [('average_male', .8), ('average_male', 0.)])
def test_natural_bust_is_inactive_on_a_male_build(base,bust):
    spec = generate(base, 13, {'body': {'bust': bust}})
    a = build(spec)
    b = build(replace(spec,body=replace(spec.body,bust_profile='natural')))
    assert a.joints == b.joints
    for j in range(12):
        y = a.torso.top+(a.torso.bottom-a.torso.top)*j/11
        assert a.torso.ring(y) == b.torso.ring(y)


def test_natural_bust_changes_front_not_skeleton_or_back():
    spec=generate('average_female', 13, {'body': {'bust': .75, 'belly': 0.}})
    # Compare two sizes on the same shoulder construction.
    spec.body.bust_profile = 'natural'
    a=build(replace(spec,body=replace(spec.body,bust=0.)))
    b=build(spec)
    assert a.joints == b.joints
    y = a.y_sh+.30*a.T
    depth=lambda fig: max(p[2] for _,p in fig.torso.ring(y))
    assert depth(b)>depth(a)+.65*b.k
    assert b.torso.point(180,y) == pytest.approx(a.torso.point(180,y),abs=.001)
    assert b.torso.point(90,y) == pytest.approx(a.torso.point(90,y),abs=.02)


@pytest.mark.parametrize('fit', ['fitted','regular','baggy'])
@pytest.mark.parametrize('bust', [.2,1.])
def test_workwear_clearance(fit,bust):
    spec=generate('average_female', 13, {'body': {'bust': bust,'bust_profile':'natural','belly':.6},
             'outfit': {'outer':'coat','outer_cut':'workwear','top':'shirt','top_fit':fit,'tucked':True}})
    fig=build(spec); ctx=make_ctx(fig,VIEWS[1],Canvas(1,(0,0)))
    shirt=fitted_top(ctx)[1];coat=outer_shell(ctx)
    for i in range(31):
        y=fig.torso.top+(fig.torso.bottom-fig.torso.top)*i/30
        for a in range(0,360,10):
            sa,ca=math.sin(math.radians(a)),math.cos(math.radians(a))
            for inside,outside in ((fig.torso,shirt),(shirt,coat)):
                x,_,z=inside.point(a,y); xx,_,zz=outside.point(a,y)
                assert (xx-x)*sa>=-1e-8, (fit,bust,a,y)
                assert (zz-z)*ca>=-1e-8, (fit,bust,a,y)
