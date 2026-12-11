"""Contracts for opt-in arm constraints, transitions and hand-axis projection."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.arm_constraints import (
    ArmGoal, ArmLimits, ArmModel, Box, InfeasibleArm, Prism, angle,
    candidates, loft_bounds, plan_arm_path, solve_arm, transition_clear,
    violations,
)
from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, add3, norm3, scale3, sub3
from ambition_sprite2d_renderer.chargen.motion import Kit, pose_at
from ambition_sprite2d_renderer.chargen.pose3d import Hand, RestFrame, solve_reachable3
from ambition_sprite2d_renderer.chargen.spec import generate
from ambition_sprite2d_renderer.experiments.girdle_chargen import cartoon_head
from ambition_sprite2d_renderer.experiments.girdle_chargen.__main__ import character_spec, motion_library
from ambition_sprite2d_renderer.experiments.girdle_chargen.arm_study import model, study_clip, study_path


def test_segment_clearance_checks_interior_and_hand_radius():
    box=Box('head',(-1.,-1.,-1.),(1.,1.,1.))
    assert box.hits((-4.,0.,0.),(4.,0.,0.),0.)
    assert not box.hits((-4.,2.,0.),(4.,2.,0.),.9)
    assert box.hits((-4.,2.,0.),(4.,2.,0.),1.)
    prism=Prism('head',tuple((tuple(float(sign if j==i else 0.) for j in range(3)),1.)
                             for i in range(3) for sign in (-1,1)))
    for r in (0.,.9,1.,2.):
        assert prism.hits((-4.,2.,0.),(4.,2.,0.),r)==box.hits((-4.,2.,0.),(4.,2.,0.),r)


def simple_model(**kwargs):
    return ArmModel((0.,0.,0.),10.,9.,4.,1.,.8,.7,2.,**kwargs)


def test_exact_distal_target_no_stretch_or_silent_clamp():
    m=simple_model()
    g=ArmGoal((0.,14.,5.),(1.,1.,0.),(0.,1.,0.),True)
    sol=solve_arm(m,g)
    assert sol.tip(m)==pytest.approx(g.point)
    assert math.dist(sol.elbow,m.shoulder)==pytest.approx(m.upper)
    assert math.dist(sol.elbow,sol.wrist)==pytest.approx(m.lower)
    assert not violations(m,sol)
    with pytest.raises(InfeasibleArm,match='outside arm reach'):
        solve_arm(m,replace(g,point=(0.,100.,0.)))
    with pytest.raises(ValueError,match='approach axis'):
        ArmGoal(g.point,g.pole,tip=True)


def test_search_avoids_preferred_colliding_elbow():
    m=simple_model()
    goal=ArmGoal((0.,14.,2.),(1.,0.,0.))
    preferred=solve_arm(m,goal)
    b=Box('obstacle',tuple(x-.65 for x in preferred.elbow),tuple(x+.65 for x in preferred.elbow))
    blocked=replace(m,torso=(b,))
    assert violations(blocked,preferred)
    fixed=solve_arm(blocked,goal)
    assert fixed.wrist==pytest.approx(preferred.wrist)
    assert math.dist(fixed.elbow,preferred.elbow)>1.
    assert not violations(blocked,fixed)


def test_feasible_endpoints_can_have_no_safe_transition():
    m=simple_model(limits=ArmLimits(upper_lift=180.,elbow_step=180.))
    goals=[ArmGoal((-5.,13.,0.),(-1.,1.,0.),(0.,1.,0.)),
           ArmGoal((5.,13.,0.),(1.,1.,0.),(0.,1.,0.))]
    # Only the hand tip collides at the middle of the wrist arc.
    m=replace(m,head=(Box('block',(-1.,16.,-1.),(1.,21.,1.)),))
    for g in goals: assert not violations(m,solve_arm(m,g))
    with pytest.raises(InfeasibleArm,match='no clear transition'):
        plan_arm_path(m,goals,subdivisions=16)


def test_projection_floor_rejects_end_on_forearm():
    m=simple_model(limits=ArmLimits(upper_lift=180.))
    goal=ArmGoal((0.,10.,9.),(0.,1.,-1.))
    s=solve_arm(m,goal)
    assert not violations(m,s)
    readable=replace(m,views=VIEWS,min_projected=(.1,.25,.1))
    assert any('foreshortened' in err for err in violations(readable,s))
    fixed=solve_arm(readable,goal)
    assert not violations(readable,fixed)
    assert fixed.wrist==pytest.approx(s.wrist)


@pytest.mark.parametrize('base',['slim_male','average_female','heavy_male'])
@pytest.mark.parametrize('side',['right','left'])
def test_model_across_builds_and_sides(base,side):
    f=build(generate(base,23,{'outfit':{'outer':'none','accessories':[]}}))
    m=ArmModel.from_figure(f,side)
    sign=-1. if side=='right' else 1.
    # Test a reachable, exterior wrist point with the same normalized intent.
    A=m.upper+m.lower
    g=ArmGoal(add3(m.shoulder,(sign*.36*A,.68*A,.38*A)),(sign*.6,.45,-.2))
    s=solve_arm(m,g)
    assert not violations(m,s)
    assert s.wrist==pytest.approx(g.point)


def test_old_girdle_glasses_reach_rejected_for_hand_not_just_wrist():
    f=build(character_spec()); m=model(f); s=m.shoulder
    # Exact R6 authoring recipe: the wrist was backed off by only 92% of
    # the nominal hand length and the endpoint lay inside the head.
    rim=add3(cartoon_head.eyewear_contact(f),(-.04*f.hh,.07*f.hh,0.))
    e,t=solve_reachable3(s,rim,m.upper,m.lower+.92*m.hand_length,(-.48,.9,1.))
    axis=norm3(sub3(t,e));w=add3(e,scale3(axis,m.lower))
    with pytest.raises(InfeasibleArm,match='hand / authored head'):
        solve_arm(m,ArmGoal(w,sub3(e,s),axis))


def test_full_study_path_and_legacy_idle_unchanged():
    f=build(character_spec()); lib=motion_library(f); rest=lib['idle'].keys[0][1]
    m,path,goals=study_path(f,rest)
    assert all(not violations(m,s) for s in path)
    assert path[-1].tip(m)==pytest.approx(goals[-1].point)
    assert all(transition_clear(m,a,b,subdivisions=64) for a,b in zip(path,path[1:]))
    clip=study_clip(f,lib['idle']);r=RestFrame(f)
    for i in range(256):
        h=pose_at(clip,i/256,r).hands['right']
        e,w=solve_reachable3(m.shoulder,add3(m.shoulder,h.at),m.upper,m.lower,h.pole)
        from ambition_sprite2d_renderer.chargen.arm_constraints import ArmSolution
        assert not violations(m,ArmSolution(e,w,h.direction,h.pole))
    assert all(p.hands==rest.hands for _,p in lib['idle'].keys)


def test_explicit_axis_only_for_empty_hand():
    with pytest.raises(ValueError): Hand((1.,2.,3.),wrist=10.,direction=(0.,1.,0.))
    with pytest.raises(ValueError): Hand((1.,2.,3.),direction=(0.,0.,0.))
