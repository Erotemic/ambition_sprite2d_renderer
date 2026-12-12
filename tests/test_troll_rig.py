"""Check the troll's joint constraints, gait and hand placement."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.targets.characters import troll


def points(scene):
    return {draw.name: draw for draw in scene.ops}


def at(draw, scene):
    return tuple(v / scene.s for v in draw.at)


@pytest.mark.parametrize('row', ['walk', 'run'])
@pytest.mark.parametrize('opposite', [False, True])
def test_gait_contacts(row, opposite):
    previous = {}
    for i in range(128):
        scene = troll.scene(row, i, 128, opposite=opposite)
        draws = points(scene)
        for side in ('near', 'far'):
            visual_near = (side == 'near') != opposite
            t = (i/128 + (0. if visual_near else .5)) % 1.
            foot = side+'_leg_foot'
            x, y = at(draws[foot], scene)
            if t < troll.STANCE:
                assert y == pytest.approx(troll.GROUND-14-(0 if visual_near else 6), abs=.35)
                if foot in previous and previous[foot][0] < t:
                    assert x <= previous[foot][1] + .35
                previous[foot] = (t,x)
            else:
                previous.pop(foot,None)


@pytest.mark.parametrize('row', ['idle','run','sit_idle','talk','raise_fist','attack_side','slam','death'])
def test_joint_lengths_and_attachments(row):
    for i in range(24):
        scene = troll.scene(row,i,24)
        draws = points(scene)
        for side in ('near','far'):
            pairs = [(side+'_arm_upper',side+'_arm_lower',troll.ARM_LENGTHS[0]),
                     (side+'_arm_lower',side+'_arm_hand',troll.ARM_LENGTHS[1]),
                     (side+'_leg_thigh',side+'_leg_shin',troll.LEG_LENGTHS[0]),
                     (side+'_leg_shin',side+'_leg_foot',troll.LEG_LENGTHS[1])]
            for a,b,length in pairs:
                assert draws[b].parent == a
                assert math.dist(at(draws[a],scene),at(draws[b],scene)) == pytest.approx(length,abs=math.sqrt(2)/scene.s)
        jaw, tusks, head = (draws[k] for k in ('jaw','tusks','head'))
        assert jaw.parent == 'head'
        assert tusks.parent == 'jaw'
        assert tusks.at == jaw.at
        assert tusks.degrees == jaw.degrees
        assert rotate_point(sub(at(jaw,scene),at(head,scene)),-head.degrees) == pytest.approx((-14.,9.),abs=.5)


@pytest.mark.parametrize('opposite', [False, True])
def test_slam_contact(opposite):
    # The two fists reach the same floor height in the contact pose.
    scene = troll.scene('slam', 67, 101, opposite=opposite)
    draws = points(scene)
    for side in ('near','far'):
        hand = draws[side+'_arm_hand']
        assert at(hand,scene)[1] == pytest.approx(troll.GROUND-29.,abs=.35)
        assert hand.degrees == pytest.approx(0.)


def test_strike_keeps_anatomical_arm_in_both_facings():
    n = 16
    for row in ('attack_side','attack_side~mirrored'):
        with recorded_paint(paint=False) as record:
            frame = troll.render_frame(row,troll.SWEEP_CONTACT[0],n)
        draws = {d.name:d for d in record.ops_for(frame)}
        near, far = (draws[name+'_arm_hand'] for name in ('near','far'))
        assert near.parent == 'near_arm_lower'
        assert far.parent == 'far_arm_lower'
        # The striking wrist extends beyond the supporting arm in each facing.
        direction = -1 if row.endswith('~mirrored') else 1
        assert direction*(near.world[0]-far.world[0]) > 35.
