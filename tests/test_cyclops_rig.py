"""Geometry tests for the monocular face, gait and physical club hand."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.authoring.rig import add, rotate_point, sub
from ambition_sprite2d_renderer.core.measure import transformed_visible_y_bounds
from ambition_sprite2d_renderer.targets.characters import cyclops as giant


def points(scene):
    return {draw.name: draw for draw in scene.ops}


def at(draw, scene):
    return tuple(v/scene.s for v in draw.at)


@pytest.mark.parametrize('row', ['walk', 'run'])
@pytest.mark.parametrize('opposite', [False, True])
def test_gait_contacts(row, opposite):
    previous = {}
    for i in range(128):
        scene = giant.scene(row, i, 128, opposite=opposite)
        draws = points(scene)
        for side in ('near', 'far'):
            near = (side=='near') != opposite
            phase = (i/128 + (0. if near else .5)) % 1.
            key = side+'_leg_foot'
            x,y = at(draws[key],scene)
            if phase < giant.STANCE:
                assert y == pytest.approx(giant.GROUND-15-(0. if near else 6.), abs=.35)
                if key in previous and previous[key][0] < phase:
                    assert x <= previous[key][1]+.35
                previous[key]=(phase,x)
            else:
                previous.pop(key,None)


@pytest.mark.parametrize('row', ['idle','walk','run','talk','sit_idle','windup','attack_side','slam','block','death'])
def test_joint_lengths_and_club_mount(row):
    for i in range(24):
        for opposite in (False,True):
            scene=giant.scene(row,i,24,opposite=opposite)
            d=points(scene)
            for side in ('near','far'):
                for a,b,length in [('arm_upper','arm_lower',giant.ARM_LENGTHS[0]),
                                   ('arm_lower','arm_hand',giant.ARM_LENGTHS[1]),
                                   ('leg_thigh','leg_shin',giant.LEG_LENGTHS[0]),
                                   ('leg_shin','leg_foot',giant.LEG_LENGTHS[1])]:
                    A,B=(d[side+'_'+k] for k in (a,b))
                    assert B.parent==A.name
                    assert math.dist(at(A,scene),at(B,scene))==pytest.approx(length,abs=.48)
            grip,club=d['near_arm_hand'],d['club']
            assert club.parent==grip.name
            assert rotate_point(sub(at(club,scene),at(grip,scene)),-grip.degrees)==pytest.approx(giant.GRIP_OFFSET,abs=.48)


@pytest.mark.parametrize('view,x', [('side',23.),('quarter',10.),('front',0.)])
def test_single_eye_and_jaw(view,x):
    for row in ('idle','talk','notice','hit'):
        for i in range(8):
            scene=giant.scene(row,i,8,view);d=points(scene)
            assert [k for k in d if 'eye' in k]==['eye']
            eye,head,jaw=(d[k] for k in ('eye','head','jaw'))
            assert eye.parent==jaw.parent=='head'
            assert eye.degrees==head.degrees
            assert rotate_point(sub(at(eye,scene),at(head,scene)),-head.degrees)==pytest.approx((x,-13.),abs=.48)


@pytest.mark.parametrize('opposite', [False,True])
def test_slam_contacts_ground(opposite):
    scene=giant.scene('slam',70,101,opposite=opposite)
    club=points(scene)['club']
    bounds=transformed_visible_y_bounds(club.image,club.pivot,club.degrees,club.scale_y)
    assert at(club,scene)[1]+bounds[1]/scene.s==pytest.approx(giant.GROUND,abs=4.)


def test_mirror_retains_anatomical_weapon_hand():
    for row in ('attack_side','attack_side~mirrored'):
        with recorded_paint(paint=False) as recorder:
            frame=giant.render_frame(row,4,16)
        d={x.name:x for x in recorder.ops_for(frame)}
        assert d['club'].parent=='near_arm_hand'
        assert math.dist(d['club'].world,d['near_arm_hand'].world)==pytest.approx(13.,abs=.6)


@pytest.mark.parametrize('opposite', [False, True])
def test_arm_depth_order(opposite):
    # The track names are anatomical, while the draw order is view-relative.
    # The runtime preserves the authored paint order during interpolation.
    near = 'far_arm' if opposite else 'near_arm'
    far = 'near_arm' if opposite else 'far_arm'
    for view in ('side', 'quarter', 'front'):
        for row in ('idle', 'windup', 'attack_side', 'slam', 'block'):
            for i in range(8):
                scene = giant.scene(row, i, 8, view, opposite=opposite)
                order = {draw.name: j for j, draw in enumerate(scene.ops)}
                head_parts = ('mouth_interior', 'jaw', 'head', 'near_ear',
                              'eye', 'nose', 'lip')
                for segment in ('upper', 'lower', 'hand'):
                    assert order[far+'_'+segment] < min(order[p] for p in head_parts)
                    assert max(order[p] for p in head_parts) < order[near+'_'+segment]
                if opposite:
                    assert order['club'] < order['head']
                else:
                    assert order['lip'] < order['club'] < order[near+'_hand']
