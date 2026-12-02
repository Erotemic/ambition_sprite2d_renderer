"""Waist, leg and knee geometry for the articulated lower-body construction."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.limbs import thigh_profile, calf_profile
from ambition_sprite2d_renderer.chargen.draw import body_parts, zmap_for
from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
from ambition_sprite2d_renderer.chargen.svgout import Canvas
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.chargen.wear import _trouser_seat, legwear_parts


@pytest.mark.parametrize('base', ['average_male','average_female','slim_female','broad_male','heavy_male'])
@pytest.mark.parametrize('definition', [0., 1.5])
def test_common_knee_and_cloth_clearance(base, definition):
    fig = build(generate(base,13,{'body':{'limb_definition':definition}}))
    for side in ('right','left'):
        thigh,calf = thigh_profile(fig,side),calf_profile(fig,side)
        assert thigh.a == fig.joints[f'{side}_hip']
        assert thigh.b == calf.a == fig.joints[f'{side}_knee']
        assert calf.b == fig.joints[f'{side}_ankle']
        assert thigh.radii(0.) == pytest.approx((fig.leg_r[0],fig.thigh_depth))
        assert calf.radii(1.) == pytest.approx((fig.leg_r[3],)*2)
        for fit in ('skin','regular','baggy'):
            if fit == 'skin':
                upper,lower = thigh,calf
            elif fit == 'regular':
                upper = replace(thigh.shell(.85,.95),cloth='trousers')
                lower = replace(calf.shell(.95,1.15),cloth='trousers')
            else:
                upper = replace(thigh.shell(1.6,2.6),cloth='trousers',trouser_fullness=.75*fig.k)
                lower = replace(calf.shell(2.6,.85),cloth='trousers',trouser_fullness=.5*fig.k,gather_at=.42)
            for view in VIEWS:
                knee = view.project(thigh.b)
                r = upper.projected_radius(view,1.)
                assert lower.projected_radius(view,0.) == pytest.approx(r)
                # A full circular hinge is common to both parts, so the
                # individual bones can rotate without opening a wedge.
                for q in upper.outline(view).end_cap+lower.outline(view).start_cap:
                    assert math.dist(q,knee) == pytest.approx(r)
                if fit != 'skin':
                    for i in range(21):
                        t = i/20
                        for bare,cloth in ((thigh,upper),(calf,lower)):
                            assert cloth.center(view,t) == bare.center(view,t)
                            assert cloth.projected_radius(view,t) > bare.projected_radius(view,t)
            # Both pieces of a cut meet on the same section, even at a cuff.
            for view in VIEWS:
                a = lower.outline(view,0.,.42,round_b=False)
                b = lower.outline(view,.42,1.,round_a=False)
                assert a.end_cap == b.start_cap[::-1]


@pytest.mark.parametrize('base',['average_female','heavy_male','broad_male'])
def test_baggy_seat_keeps_the_waist_and_expands_at_the_hip(base):
    spec=generate(base,13,{'outfit':{'bottom':'trousers','fit':'regular'}})
    regular=build(spec)
    loose=build(replace(spec,outfit=replace(spec.outfit,fit='baggy')))
    assert regular.joints == loose.joints
    a,b=_trouser_seat(regular),_trouser_seat(loose)
    assert a.section(regular.y_belt) == b.section(loose.y_belt)
    assert b.section(loose.y_hipw).rx > a.section(regular.y_hipw).rx
    for i in range(21):
        y=regular.y_belt+(regular.y_crotch-regular.y_belt)*i/20
        for key in ('rx','rzf','rzb'):
            assert getattr(b.section(y),key)>=getattr(a.section(y),key)


@pytest.mark.parametrize('bottom',['trousers','shorts','skirt'])
def test_underwear_silhouette_is_behind_the_thighs(bottom):
    spec=generate('average_female',13,{'outfit':{'bottom':bottom}})
    fig=build(spec)
    for view in (VIEW_BY_KEY['front'],VIEW_BY_KEY['side']):
        ctx=make_ctx(fig,view,Canvas(1.,(0.,0.)))
        zmap=zmap_for(view,ctx.plan['tucked'])
        parts={p.name:p for p in body_parts(ctx,zmap)+legwear_parts(ctx,zmap)}
        back,fill=parts['pelvis_backing'],parts['pelvis']
        assert back.backing_for == fill.name
        assert back.bone == fill.bone == 'pelvis'
        for depth in ('near','far'):
            assert back.z < parts[f'{depth}_leg_u'].z < fill.z
        # Keep the original part-based clothing bindings.
        if bottom in ('trousers','shorts'):
            for depth in ('near','far'):
                assert parts[f'{depth}_leg_u__legwear'].bone == f'{depth}_leg_u'
