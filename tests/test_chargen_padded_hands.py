"""The padded hand is an art fit, not a change to the grip skeleton."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen import hand
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import draw_hand, grip_point
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.family import family_of
from ambition_sprite2d_renderer.chargen.geometry import VIEWS
from ambition_sprite2d_renderer.chargen.limbs import arm_profile
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.svgout import Canvas, using
from ambition_sprite2d_renderer.handgen.model import SPECS


@pytest.mark.parametrize('empty', [False, True])
@pytest.mark.parametrize('graceful', [False, True])
def test_padding_preserves_overall_hand_length_and_held_skeleton(empty, graceful):
    old = SPECS['default']
    new = hand.padded_hand_spec(old, empty=empty, graceful=graceful)
    length = lambda s: s.palm_length + sum(s.finger('middle').bones)
    assert length(new) == pytest.approx(length(old))
    assert new.palm_depth > old.palm_depth
    assert new.thumb_width > old.thumb_width
    assert all(b.width > a.width for a,b in zip(old.fingers,new.fingers))
    if empty:
        assert new.palm_length > old.palm_length and new.fan < old.fan
    else:
        assert new.palm_length == old.palm_length
        assert all(a.bones == b.bones for a,b in zip(old.fingers,new.fingers))
        assert new.thumb_bones == old.thumb_bones and new.fan == old.fan


@pytest.mark.parametrize('base,family,gloves', [
    ('slim_male','crew_tailored','none'),
    ('slim_female','crew_tailored','full'),
    ('heavy_male','crew','none'),
    ('average_female','standard','fingerless'),
])
def test_empty_hand_heels_center_on_forearm(monkeypatch, base, family, gloves):
    spec = generate(base,13,{'family':family,'outfit':{'gloves':gloves},
                             'body':{'rest_hand_style':'graceful','open_hand_roll':'natural'}})
    fig = build(spec)
    original = hand.fit_empty_palm
    bridge = hand.wrist_bridge
    calls = []
    def inspect_fit(ctx, side, palm, knuckles):
        fit,path,heel,radius = original(ctx,side,palm,knuckles)
        profile = arm_profile(fig,side,False)
        assert fit.wrist == pytest.approx(profile.center(ctx.view,1.))
        assert fit.grip_station > fit.heel_station > 0.
        assert radius >= .90*profile.projected_radius(ctx.view,1.)-1e-8
        assert tuple((a+b)*.5 for a,b in zip(path[0],path[-1])) == pytest.approx(heel)
        assert math.dist(path[0],path[-1]) == pytest.approx(2*radius)
        # The mapping is the identity at and beyond the knuckle station.
        p = tuple(a + fit.grip_station*b + 2*c for a,b,c in zip(fit.wrist,fit.axis,fit.normal))
        assert fit.point(p) == pytest.approx(p)
        calls.append((ctx,side,path,heel,radius))
        return fit,path,heel,radius
    def inspect_bridge(ctx,side,heel,axis,radius,*,gloved):
        result = bridge(ctx,side,heel,axis,radius,gloved=gloved)
        _,_,path,expected,r = calls[-1]
        assert heel == pytest.approx(expected) and radius == pytest.approx(r)
        for a,b in zip(sorted((result.left[-1],result.right[-1])),sorted((path[0],path[-1]))):
            assert a == pytest.approx(b)
        p=arm_profile(fig,side,False)
        assert tuple((a+b)*.5 for a,b in zip(result.left[0],result.right[0])) == pytest.approx(p.center(ctx.view,.94 if gloved else 1.))
        return result
    monkeypatch.setattr(hand,'fit_empty_palm',inspect_fit)
    monkeypatch.setattr(hand,'wrist_bridge',inspect_bridge)
    with using(family_of(spec).style):
        for view in (*VIEWS,*(replace(v,mirrored=True) for v in VIEWS)):
            ctx = make_ctx(fig,view,Canvas(1.,(0.,0.)))
            for side in ('left','right'):
                g = grip_point(fig,side)
                for shape in ('relaxed','open','point'):
                    assert draw_hand(ctx,side,shape)
                    assert grip_point(fig,side) == g
    assert len(calls)==60


def test_lit_pad_clip_stays_inside_its_input():
    poly=[(-1.,-2.),(1.,-2.),(1.,2.),(-1.,2.)]
    lit=hand._clip_plane(poly,(0.,0.),(1.,0.),-.5)
    assert len(lit)==4
    assert min(p[0] for p in lit)==pytest.approx(-.5)
    assert max(p[0] for p in lit)==pytest.approx(1.)
    assert min(p[1] for p in lit)==pytest.approx(-2.)
    assert max(p[1] for p in lit)==pytest.approx(2.)
