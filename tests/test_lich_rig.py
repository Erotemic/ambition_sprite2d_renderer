"""Lich attachments, facing identity, and reusable spell effects."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.targets.characters import lich


def at(draw, scene):
    return tuple(v / scene.s for v in draw.at)


@pytest.mark.parametrize('row', ['idle','walk','fly','talk','windup','cast','summon','ward','attack_side','hit','death','reform'])
def test_joints_and_attachments(row):
    for i in range(24):
        scene=lich.scene(row,i,24)
        draws={d.name:d for d in scene.ops}
        for side in ('near','far'):
            upper,lower,hand=(draws[side+'_arm_'+p] for p in ('upper','lower','hand'))
            assert lower.parent==upper.name and hand.parent==lower.name
            for a,b,L in [(upper,lower,lich.ARM_LENGTHS[0]),(lower,hand,lich.ARM_LENGTHS[1])]:
                assert math.dist(at(a,scene),at(b,scene))==pytest.approx(L,abs=.5)
            effect=draws.get(side+'_arm_spell')
            if effect:
                assert effect.parent==hand.name
                assert rotate_point(sub(at(effect,scene),at(hand,scene)),-hand.degrees)==pytest.approx((25.,0.),abs=.5)
        head=draws['head']; jaw=draws['jaw']; crown=draws['crown']
        assert head.parent=='torso'
        assert jaw.parent==head.name and crown.parent==head.name
        assert rotate_point(sub(at(jaw,scene),at(head,scene)),-head.degrees)==pytest.approx((-13.,6.),abs=.5)
        assert rotate_point(sub(at(crown,scene),at(head,scene)),-head.degrees)==pytest.approx((0.,-28.),abs=.5)
        if 'eye_light' in draws:
            eyes=draws['eye_light'];assert eyes.parent==head.name and eyes.at==head.at


@pytest.mark.parametrize('row', ['cast','cast~mirrored'])
def test_cast_same_anatomical_hand(row):
    with recorded_paint(paint=False) as record:
        frame=lich.render_frame(row,4,16)
    draws={d.name:d for d in record.ops_for(frame)}
    assert draws['near_arm_spell'].parent=='near_arm_hand'
    assert 'far_arm_spell' not in draws
    assert draws['near_arm_hand'].parent=='near_arm_lower'


def test_summon_both_hands():
    scene=lich.scene('summon',8,16)
    draws={d.name:d for d in scene.ops}
    assert draws['near_arm_spell'].parent=='near_arm_hand'
    assert draws['far_arm_spell'].parent=='far_arm_hand'
    assert math.dist(at(draws['near_arm_spell'],scene),at(draws['far_arm_spell'],scene))>100.


def test_collapse_and_reform_connect():
    dead=lich.render_frame('death_idle',0,1)
    assert lich.render_frame('death',15,16).tobytes()==dead.tobytes()
    assert lich.render_frame('reform',0,16).tobytes()==dead.tobytes()
    assert lich.render_frame('idle',0,12).getbbox()[3]<lich.GROUND-8
