"""Geometry and rig contracts for the common limb profiles."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.limbs import arm_profile, calf_profile
from ambition_sprite2d_renderer.chargen.rig import draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import BASES, CharacterSpec, generate


@pytest.mark.parametrize('base', sorted(BASES))
def test_profile_changes_do_not_move_joints(base):
    spec = generate(base, 11)
    neutral = build(spec)
    for definition in (0., 1.5):
        fig = build(replace(spec, body=replace(spec.body, limb_definition=definition)))
        assert fig.joints == neutral.joints
        assert fig.arm_r == neutral.arm_r and fig.leg_r == neutral.leg_r
        for side in ('left', 'right'):
            upper, lower, calf = arm_profile(fig, side, True), arm_profile(fig, side, False), calf_profile(fig, side)
            assert upper.a == fig.joints[f'{side}_shoulder']
            assert upper.b == lower.a == fig.joints[f'{side}_elbow']
            assert lower.b == fig.joints[f'{side}_wrist']
            assert calf.a == fig.joints[f'{side}_knee'] and calf.b == fig.joints[f'{side}_ankle']
            assert lower.radii(1.) == pytest.approx((fig.arm_r[2],)*2)
            assert calf.radii(1.) == pytest.approx((fig.leg_r[3],)*2)
            for p in (upper, lower, calf):
                for t in (0., .2, .4, .6, .8, 1.):
                    assert min(p.radii(t)) > 0.
                    for view in VIEWS:
                        assert p.projected_radius(view,t) > 0.


def test_axillary_web_covers_shoulder_pivot_and_fades_into_arm():
    # A rotating upper arm must continue to cover its pivot in all views.
    # This is an attachment invariant, not a snapshot of a particular drawing.
    def inside(point, polygon):
        x,y = point
        hit = False
        for (a,b),(c,d) in zip(polygon,polygon[1:]+polygon[:1]):
            if (b>y)!=(d>y) and x<a+(c-a)*(y-b)/(d-b):
                hit = not hit
        return hit

    for base in ('slim_female','broad_male','heavy_male'):
        fig = build(generate(base,13))
        for definition in (0.,1.5):
            for side in ('right','left'):
                upper = replace(arm_profile(fig,side,True),strength=definition)
                assert upper.medial_web(upper.axilla_end*.4) > 0.
                assert upper.medial_web(upper.axilla_end) == 0.
                shirt = upper.shell(.4,.6)
                assert shirt.medial_web(.15) == upper.medial_web(.15)
                for view in VIEWS:
                    for profile in (upper,shirt):
                        outline = profile.outline(view)
                        assert inside(view.project(profile.a),outline.polygon)
                        assert profile.axilla_end in outline.fractions


def test_cloth_ease_and_cut_have_a_common_section():
    fig = build(generate('average_female', 4))
    for p in (arm_profile(fig,'right',True), arm_profile(fig,'right',False), calf_profile(fig,'right')):
        shirt = p.shell(.5,.8)
        coat = shirt.shell(.7,.5)
        for view in VIEWS:
            for t in (0.,.28,.42,.56,.83,1.):
                assert shirt.center(view,t) == coat.center(view,t) == p.center(view,t)
                assert p.projected_radius(view,t) < shirt.projected_radius(view,t) < coat.projected_radius(view,t)
            # Cutting either side of the same section makes the same hem.
            a = coat.outline(view,0.,.42,round_b=False)
            b = coat.outline(view,.42,1.,round_a=False)
            assert a.end_cap == list(reversed(b.start_cap))
            assert a.negative[-1] == b.negative[0]
            assert a.positive[-1] == b.positive[0]
            assert all(math.isfinite(v) for point in a.polygon for v in point)


def test_contour_definition_is_independent_of_size():
    fig = build(generate('average_male', 4))
    forearm = arm_profile(fig,'right',False)
    calf = calf_profile(fig,'right')
    for p in (forearm,calf):
        plain = replace(p,strength=0.)
        assert p.radii(0.) == plain.radii(0.)
        assert p.radii(1.) == plain.radii(1.)
        assert p.radii(.30)[0] > plain.radii(.30)[0]
    side = VIEW_BY_KEY['side']
    assert calf.center(side,.30)[0] < replace(calf,strength=0.).center(side,.30)[0]
    spec = generate('average_female',4,{'body':{'limb_definition':.5}})
    assert CharacterSpec.from_json(spec.to_json()).body.limb_definition == .5
    assert 'limb_definition' not in generate('average_female',4).to_dict()['body']


def test_nonhuman_limbs_keep_species_geometry():
    fig = build(generate('average_male',4,{'head':{'species':'dog'}}))
    assert arm_profile(fig,'right',True) is None
    assert calf_profile(fig,'right') is None


def test_profiled_clothing_stays_on_the_existing_bones(tmp_path):
    spec = generate('average_female',4,{'outfit':{'top':'shirt','sleeves':'rolled',
        'outer':'coat','bottom':'trousers','shoes':'boots','wardrobe':['top:sweater']}})
    fig,views = draw_views(spec,[VIEW_BY_KEY['front'],VIEW_BY_KEY['side']])
    for dv in views:
        parts = {p.name:p for p in dv.parts}
        for depth in ('near','far'):
            for segment,slot in (('arm_u','top'),('arm_l','outer'),('leg_l','legwear'),('leg_l','footwear')):
                part = parts[f'{depth}_{segment}__{slot}']
                assert part.bone == f'{depth}_{segment}' and part.els
        for p in dv.parts:
            if p.backing_for:
                target = parts[p.backing_for]
                assert target.bone == p.bone and target.feature == p.feature
                if '_arm_u' in p.bone:
                    assert p.z < parts['torso'].z < target.z
        assert parts['near_arm_u_backing'].backing_for == 'near_arm_u'
        assert ('far_arm_u_backing' in parts) == (dv.view.key == 'front')
        doc = view_document(spec,fig,dv,tmp_path/'body.svg',tmp_path)
        assert {'near_arm_u','near_arm_l','near_leg_l'} <= {b['name'] for b in doc['bones']}


def test_elbow_sections_share_a_circular_hinge():
    # A common radius must survive projection and the rotation of either
    # part, for skin as well as cloth with a shared joint allowance.
    for base in ('slim_female', 'broad_male', 'heavy_male'):
        fig = build(generate(base, 13))
        for side in ('right', 'left'):
            upper, lower = arm_profile(fig, side, True), arm_profile(fig, side, False)
            for ease in (0., .8):
                a, b = upper.shell(.3, ease), lower.shell(ease, .3)
                for view in VIEWS:
                    center = view.project(a.b)
                    radius = a.projected_radius(view, 1.)
                    assert b.projected_radius(view, 0.) == pytest.approx(radius)
                    for q in a.outline(view).end_cap + b.outline(view).start_cap:
                        assert math.dist(center, q) == pytest.approx(radius)


def test_wrist_bridge_matches_forearm_and_palm_sections():
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.hand import _open_palm, wrist_bridge
    from ambition_sprite2d_renderer.chargen.svgout import Canvas

    # Cut a convex palm and check that the bridge has exactly the same
    # two endpoints as its open heel, rather than a second capped region.
    for base in ('slim_female', 'heavy_male'):
        fig = build(generate(base, 7))
        for view in VIEWS:
            ctx = make_ctx(fig, view, Canvas(1., (0., 0.)))
            for side in ('right', 'left'):
                p = arm_profile(fig, side, False)
                wx, wy = p.center(view, 1.)
                hull = [(wx-3, wy+1), (wx+3, wy+1), (wx+4, wy+9), (wx-4, wy+9)]
                palm, heel, radius = _open_palm(hull, (wx, wy+4), (0., 1.))
                bridge = wrist_bridge(ctx, side, heel, (0., 1.), radius, gloved=False)
                actual = (bridge.left[0], bridge.right[0])
                outline = p.outline(view, round_b=False)
                for a,b in zip(actual, (outline.positive[-1], outline.negative[-1])):
                    assert a == pytest.approx(b)
                for a,b in zip(sorted((bridge.left[-1], bridge.right[-1])), sorted((palm[0], palm[-1]))):
                    assert a == pytest.approx(b)
                assert all(math.isfinite(v) for q in bridge.polygon for v in q)


def test_hand_variants_keep_grip_binding_and_mirror_views(tmp_path):
    from ambition_sprite2d_renderer.chargen.draw import draw_hand, grip_point
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.svgout import Canvas, using
    from ambition_sprite2d_renderer.chargen.family import family_of
    for family, gloves in (('standard', 'none'), ('cast', 'fingerless'), ('crew', 'full'), ('void', 'none')):
        spec = generate('average_male', 13, {'family':family, 'outfit':{'gloves':gloves}})
        fig = build(spec)
        for view in (*VIEWS, *(replace(v, mirrored=True) for v in VIEWS)):
            ctx = make_ctx(fig, view, Canvas(1., (0., 0.)))
            with using(family_of(spec).style):
                for side in ('right', 'left'):
                    g = grip_point(fig, side)
                    for shape in ('grasp', 'open', 'fist', 'relaxed'):
                        assert draw_hand(ctx, side, shape)
                        assert grip_point(fig, side) == g
        fig, (dv,) = draw_views(spec, [VIEW_BY_KEY['side']])
        doc = view_document(spec, fig, dv, tmp_path/'body.svg', tmp_path)
        parts = {p['name']:p for p in doc['parts']}
        for depth in ('near','far'):
            for suffix in ('hand','hand_open'):
                assert parts[f'{depth}_{suffix}']['bone'] == f'{depth}_grip'


def test_grasp_heel_centers_on_real_forearm_without_moving_grip(monkeypatch):
    """Exercise the actual rotated palm, not a synthetic centered rectangle."""
    from ambition_sprite2d_renderer.chargen import hand
    from ambition_sprite2d_renderer.chargen.draw import draw_hand, grip_point
    from ambition_sprite2d_renderer.chargen.drawkit import make_ctx
    from ambition_sprite2d_renderer.chargen.family import family_of
    from ambition_sprite2d_renderer.chargen.svgout import Canvas, using

    real_fit = hand.fit_grasp_palm
    real_bridge = hand.wrist_bridge
    calls = []

    def inspect_fit(ctx, side, palm, grip):
        fit, path, heel, radius = real_fit(ctx, side, palm, grip)
        profile = arm_profile(ctx.fig, side, False)
        assert fit.wrist == pytest.approx(profile.center(ctx.view, 1.))
        assert grip == pytest.approx(ctx.p(grip_point(ctx.fig, side)))
        assert fit.point(grip) == pytest.approx(grip)
        assert radius >= .85*profile.projected_radius(ctx.view, 1.) - 1e-8
        assert fit.grip_station > fit.heel_station > 0.
        assert math.dist(heel, fit.wrist) == pytest.approx(fit.heel_station)
        mid = tuple((a+b)*.5 for a,b in zip(path[0],path[-1]))
        assert mid == pytest.approx(heel)
        assert math.dist(path[0],path[-1]) == pytest.approx(2*radius)
        for p in palm:
            q = fit.point(p)
            # Transverse fitting cannot fold the longitudinal coordinate.
            t = sum((a-b)*u for a,b,u in zip(p,fit.wrist,fit.axis))
            assert sum((a-b)*u for a,b,u in zip(q,fit.wrist,fit.axis)) == pytest.approx(t)
            if t >= fit.grip_station:
                assert q == pytest.approx(p)
        calls.append((ctx,side,fit,path,heel,radius))
        return fit,path,heel,radius

    def inspect_bridge(ctx, side, heel, axis, radius, *, gloved):
        bridge = real_bridge(ctx,side,heel,axis,radius,gloved=gloved)
        if calls and calls[-1][0] is ctx and calls[-1][1] == side:
            _,_,fit,path,end,r = calls[-1]
            assert heel == pytest.approx(end)
            assert axis == pytest.approx(fit.axis)
            for a,b in zip(sorted((bridge.left[-1],bridge.right[-1])),sorted((path[0],path[-1]))):
                assert a == pytest.approx(b)
            p = arm_profile(ctx.fig,side,False)
            t = .94 if gloved else 1.
            assert tuple((a+b)*.5 for a,b in zip(bridge.left[0],bridge.right[0])) == pytest.approx(p.center(ctx.view,t))
            assert all(math.isfinite(v) for q in bridge.polygon for v in q)
        return bridge

    monkeypatch.setattr(hand, 'fit_grasp_palm', inspect_fit)
    monkeypatch.setattr(hand, 'wrist_bridge', inspect_bridge)
    for base, family, gloves in (('slim_female','cast','none'),
            ('average_female','standard','fingerless'),
            ('heavy_male','crew','full'), ('broad_male','void','none')):
        spec = generate(base,13,{'family':family,'outfit':{'gloves':gloves}})
        fig = build(spec)
        with using(family_of(spec).style):
            for view in (*VIEWS, *(replace(v,mirrored=True) for v in VIEWS)):
                ctx = make_ctx(fig,view,Canvas(1.,(0.,0.)))
                for side in ('right','left'):
                    assert draw_hand(ctx,side,'grasp')
    assert len(calls) == 80
