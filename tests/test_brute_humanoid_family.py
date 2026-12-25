"""Geometry, cache identity and attachment contracts of the brute family."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.targets.characters._brute_humanoid import BruteArt, Body, Horn
from ambition_sprite2d_renderer.targets.characters._brute_presets import (
    ONI, ONI_BLUE, ONI_GREEN, CYCLOPS, TROLL, PRESETS, BLUE, ARCHETYPES, sample_appearance, sample_archetype,
)
from ambition_sprite2d_renderer.authoring.part_hierarchy import hierarchy_order


def test_seeded_individual_is_reproducible_and_keeps_species():
    for base in PRESETS:
        def sample(seed):
            return sample_appearance(base, seed, name='individual', display='Individual')
        a,b=sample(42),sample(43)
        assert a==sample(42) and a!=b
        assert a.species==base.species and a.equipment==base.equipment
        assert a.face.eyes==base.face.eyes
        for slot in ('left_horn','right_horn','center_horn'):
            assert (getattr(a.face,slot) is None)==(getattr(base.face,slot) is None)


def test_invalid_appearance_rejected():
    with pytest.raises(ValueError):
        Body(arm_length=0.)
    with pytest.raises(ValueError):
        Horn(length=-1.)


def test_anatomical_horn_slots_survive_turnaround():
    art=BruteArt(ONI_GREEN)
    assert art.horn_layout('front',False)==('right','left')
    for view,near_index in [('side',1),('quarter',0)]:
        assert art.horn_layout(view,False)[near_index]=='right'
        assert art.horn_layout(view,True)[near_index]=='left'
    assert art.spec.face.right_horn.length>art.spec.face.left_horn.length


@pytest.mark.parametrize('spec',[ONI_GREEN,TROLL,CYCLOPS])
def test_articulated_lengths_and_weapon_attachment(spec):
    art=BruteArt(spec)
    for view,opposite,anim,t in [('side',False,'walk',.13),('side',True,'attack_side',.1),('quarter',False,'idle',0.)]:
        c,_=art.pose_scene(view,anim,t,opposite)
        tracks={d.name:d for d in c.ops}
        assert len(tracks)==len(c.ops)
        hierarchy_order(art.parents,tracks)
        for side in ('left','right'):
            for limb,tip,lengths in [('arm','hand',art.ARMS),('leg','foot',art.LEGS)]:
                a,b,e=[tracks[side+'_'+limb+'_'+k].at for k in ('upper','lower',tip)]
                assert math.dist(a,b)/c.s==pytest.approx(lengths[0],abs=.5)
                assert math.dist(b,e)/c.s==pytest.approx(lengths[1],abs=.5)
        if spec.equipment=='none':
            assert 'kanabo' not in tracks
        else:
            assert tracks['kanabo'].parent=='right_arm_hand'
            assert math.dist(tracks['kanabo'].at,tracks['right_arm_hand'].at)/c.s<30.


def test_variant_cache_isolated_even_for_same_target_name():
    # Preview tools often edit an appearance without changing its target ID.
    # Alternating appearances must not retrieve another variant's rasters.
    a=BruteArt(ONI);b=BruteArt(replace(ONI,skin=BLUE))
    def head(art):
        c,_=art.pose_scene('front','idle',0.)
        return next(d.image for d in c.ops if d.name=='head')
    first=head(a);other=head(b);again=head(a)
    assert a._part_cache is not b._part_cache
    assert first is again
    assert first.tobytes()!=other.tobytes()


def test_species_shapes_are_composable_not_species_name_switches():
    from ambition_sprite2d_renderer.targets.characters._brute_presets import OGRE
    assert CYCLOPS.face.skull == 'giant'
    assert CYCLOPS.outfit.mantle and CYCLOPS.outfit.waist_style == 'patchwork'
    assert TROLL.body.torso_form == 'arched'
    assert TROLL.face.skull == 'craggy'
    assert TROLL.face.nose_form == 'hooked'
    assert OGRE.outfit.waist_style == 'apron'
    # Rendering dispatch is on explicit form parameters, never a species ID.
    art=BruteArt(TROLL)
    other=BruteArt(replace(TROLL,species='custom'))
    assert art.render_frame('turnaround',2,5).tobytes()==other.render_frame('turnaround',2,5).tobytes()


@pytest.mark.parametrize('carry',['raised','shoulder','low','ready','trailing'])
def test_carry_and_attack_recovery(carry):
    # Pose parameters are independent of the item and the anatomy.
    art=BruteArt(replace(CYCLOPS,carry=carry))
    def draws(anim,t,opposite):
        c,_=art.pose_scene('side',anim,t,opposite)
        return {d.name:d for d in c.ops}
    for opposite in (False,True):
        rest=draws('idle',0.,opposite)
        windup=draws('windup',0.,opposite)
        recovery=draws('attack_side',1.,opposite)
        for pose in (windup,recovery):
            # Initial windup and terminal recovery use the same grip goal
            # and club angle as idle, including the inherited body pitch.
            assert pose['kanabo'].at==pytest.approx(rest['kanabo'].at,abs=.15)
            assert pose['kanabo'].degrees==pytest.approx(rest['kanabo'].degrees,abs=.15)
        assert rest['kanabo'].parent=='right_arm_hand'



def test_overhead_swing_preserves_elbow_branch_through_grip_fit():
    from ambition_sprite2d_renderer.authoring.rig import direction_degrees, frame_phase
    art=BruteArt(ONI)
    for opposite in (False,True):
        for row,n,_ in art.BASE_ROWS:
            if row not in ('windup','attack_side'):
                continue
            for i in range(n):
                c,_=art.pose_scene('side',row,frame_phase(i,n,False),opposite)
                parts={d.name:d for d in c.ops}
                s,e,w=(parts['right_arm_'+name].at for name in ('upper','lower','hand'))
                bend=(direction_degrees(e,w)-direction_degrees(s,e)+180.)%360.-180.
                # Recorded part anchors are quantized; tolerate sub-degree
                # rounding, but never allow the reverse elbow branch.
                assert bend<=.5,(row,i,opposite,bend)

def test_left_handed_weapon_keeps_anatomical_attachment():
    art=BruteArt(replace(CYCLOPS,weapon_hand='left'))
    for view,opposite in [('side',False),('side',True),('quarter',False),('front',False)]:
        c,_=art.pose_scene(view,'idle',0.,opposite)
        tracks={d.name:d for d in c.ops}
        assert tracks['kanabo'].parent=='left_arm_hand'
        assert art.parents['kanabo']=='left_arm_hand'
        assert math.dist(tracks['kanabo'].at,tracks['left_arm_hand'].at)/c.s<30.


@pytest.mark.parametrize('species',['oni','cyclops','troll','orc'])
def test_archetype_profiles_vary_anatomy_and_preserve_identity(species):
    profiles=ARCHETYPES[species].profiles
    assert len({p.body for p in profiles})==len(profiles)
    assert all(p.species==species for p in profiles)
    assert all(p.face.eyes==(1 if species=='cyclops' else 2) for p in profiles)
    for p in profiles:
        a=sample_archetype(species,13,name='sample',display='Sample',profile=p.name)
        assert a==sample_archetype(species,13,name='sample',display='Sample',profile=p.name)
        assert a.face.eyes==p.face.eyes and a.equipment==p.equipment
        assert a.outfit==replace(p.outfit,stripe_positions=a.outfit.stripe_positions)
        assert a.body.torso_form==p.body.torso_form and a.face.skull==p.face.skull
        assert a.motion==p.motion
    samples=[sample_archetype(species,i,name='sample',display='Sample') for i in range(12)]
    selected={(a.face.skull,a.face.hair_style,a.equipment,a.carry,a.outfit.mantle,a.outfit.waist_style) for a in samples}
    assert len(selected)>1
    with pytest.raises(ValueError):
        sample_archetype(species,0,name='sample',display='Sample',profile='missing')


def test_independent_forearm_and_finger_lengths():
    base=BruteArt(TROLL)
    longer=BruteArt(replace(TROLL,body=replace(TROLL.body,forearm_length=1.25,finger_length=1.28)))
    assert longer.ARMS[0]==base.ARMS[0]
    assert longer.ARMS[1]>base.ARMS[1]
    g0,_=base.hand_geometry(False,False)
    g1,_=longer.hand_geometry(False,False)
    assert g0.spec.palm_length==g1.spec.palm_length
    assert sum(g1.spec.finger('middle').bones)>sum(g0.spec.finger('middle').bones)


def test_giant_foreground_arm_does_not_swap_handedness():
    art=BruteArt(CYCLOPS)
    for view,opposite in [('side',False),('side',True),('quarter',False),('front',False)]:
        c,_=art.pose_scene(view,'idle',0.,opposite)
        names=[d.name for d in c.ops]
        if opposite:
            assert names.index('right_arm_hand')<names.index('head')<names.index('left_arm_hand')
        else:
            assert names.index('left_arm_hand')<names.index('head')<names.index('right_arm_hand')
        assert next(d for d in c.ops if d.name=='kanabo').parent=='right_arm_hand'


def test_archetype_gaits_keep_support_and_swing_direction():
    for archetype in ARCHETYPES.values():
        for p in archetype.profiles:
            art=BruteArt(p)
            gait=art.WALK
            # Same shared contact planner for all profiles: support moves
            # rearward, swing moves forward with positive clearance.
            x0,y0=gait.foot_offset(.0)
            x1,y1=gait.foot_offset(gait.stance-.001)
            assert x0>x1 and y0==y1==0.
            mid=gait.stance+(1-gait.stance)*.5
            xm,ym=gait.foot_offset(mid)
            assert x1<xm<x0 and ym>0.



def test_short_legged_trailing_club_followthrough_clears_floor():
    from ambition_sprite2d_renderer.core.measure import transformed_visible_y_bounds
    from ambition_sprite2d_renderer.targets.characters._brute_presets import TROLL_CAVE
    art=BruteArt(TROLL_CAVE)
    for opposite in (False,True):
        for t in (.20,.42,.60):
            c,_=art.pose_scene('side','attack_side',t,opposite)
            d=next(d for d in c.ops if d.name=='kanabo')
            _,bottom=transformed_visible_y_bounds(d.image,d.pivot,d.degrees,d.scale_y)
            assert (d.at[1]+bottom)/c.s <= art.GROUND+2.


def test_family_does_not_shadow_standalone_species():
    from ambition_sprite2d_renderer.registry.discovery import load_module_targets
    from ambition_sprite2d_renderer.targets.characters import cyclops, troll
    family = load_module_targets('characters', 'brute_humanoids')
    family_ids = {t.name for t in family}
    assert family_ids == {'oni_blue', 'oni_green', 'ogre', 'orc',
                          'cyclops_brute', 'troll_brute'}
    for module in (cyclops, troll):
        original = load_module_targets('characters', module.TARGET_NAME)
        assert [t.name for t in original] == [module.TARGET_NAME]
        assert module.TARGET_NAME not in family_ids
        assert any(row[0] == 'slam' for row in module.ROWS)
        assert any(row[0] == 'sit_idle' for row in module.ROWS)


def test_muscle_forms_change_only_art_not_joint_positions():
    # Changing a form is not a rig migration. The wrist, elbow, knee and
    # grip positions must survive; optional shoulder caps may disappear.
    art=BruteArt(TROLL)
    simple=BruteArt(replace(TROLL,body=replace(TROLL.body,limb_form='smooth')))
    for view,opposite in [('front',False),('side',True)]:
        frames=[]
        for a in (art,simple):
            c,_=a.pose_scene(view,'idle',0.,opposite)
            frames.append({d.name:d for d in c.ops})
        a,b=frames
        for side in ('left','right'):
            for limb,end in [('arm','hand'),('leg','foot')]:
                for k in ('upper','lower',end):
                    name=side+'_'+limb+'_'+k
                    assert a[name].at==b[name].at
        assert a['right_arm_upper'].image.tobytes()!=b['right_arm_upper'].image.tobytes()


def test_relaxed_hand_curl_preserves_weapon_grip():
    art=BruteArt(CYCLOPS)
    flat=BruteArt(replace(CYCLOPS,motion=replace(CYCLOPS.motion,relaxed_curl=0.)))
    h0,r0=art.hand_geometry(False,True)
    h1,r1=flat.hand_geometry(False,True)
    assert h0.pose==h1.pose and tuple(r0)==tuple(r1)
    a,_=art.hand_geometry(False,False)
    b,_=flat.hand_geometry(False,False)
    assert a.pose.curls!=b.pose.curls


@pytest.mark.parametrize('opposite',[False,True])
def test_near_hand_shows_its_back_and_far_hand_its_palm(monkeypatch,opposite):
    from ambition_sprite2d_renderer.targets.characters import _brute_humanoid as family
    seen=[]
    real=family.HG.paint_hand
    def record(geo,camera,*args,**kw):
        seen.append((geo.spec.handedness,camera.palm_faces_us()))
        return real(geo,camera,*args,**kw)
    monkeypatch.setattr(family.HG,'paint_hand',record)
    BruteArt(ONI_GREEN).pose_scene('side','idle',0.,opposite)
    # The far arm draws first. The model's left hand is a right hand on screen.
    assert seen==[('right',True),('left',False)]
