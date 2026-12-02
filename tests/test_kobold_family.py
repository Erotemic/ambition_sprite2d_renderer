"""Geometry checks for kobold gait and mounted hand/weapon tracks."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.targets.characters import (
    kobold, kobold_spearman, kobold_miner, kobold_merchant, kobold_shaman,
    kobold_inventor, kobold_winged,
)
from ambition_sprite2d_renderer.targets.characters._kobold_family import STANCE, TAIL_LENGTHS


@pytest.mark.parametrize('target', [kobold, kobold_spearman, kobold_miner, kobold_merchant,
                                    kobold_shaman, kobold_inventor, kobold_winged])
@pytest.mark.parametrize('row', ['walk', 'run'])
@pytest.mark.parametrize('opposite', [False, True])
def test_gait_and_chain(target, row, opposite):
    previous = {}
    for i in range(64):
        scene = target._art.scene(row, i, 64, opposite=opposite)
        by = {op.name: op for op in scene.ops}
        def at(name):
            return tuple(x / scene.s for x in by[name].at)
        for side in ('near', 'far'):
            physical_near = side == 'near'
            visual_near = physical_near != opposite
            t = (i/64 + (0. if visual_near else .5)) % 1
            name = side + '_leg_paw'
            if t < STANCE:
                x,y=at(name)
                assert y == pytest.approx(target.GROUND-9-(0 if visual_near else 5),abs=.35)
                if name in previous and previous[name][0] < t:
                    assert x <= previous[name][1]+.35
                previous[name]=(t,x)
            else:
                previous.pop(name,None)
        for j,L in enumerate(TAIL_LENGTHS[:-1]):
            a,b=f'tail_{j}',f'tail_{j+1}'
            assert by[b].parent == a
            assert rotate_point(sub(at(b),at(a)),-by[a].degrees) == pytest.approx((L,0.),abs=.5)


@pytest.mark.parametrize('row', ['idle','walk','run','attack_side','jump','death'])
def test_spear_mount_is_same_physical_hand(row):
    target=kobold_spearman
    n=next(n for a,n,_ in target.ROWS if a==row)
    for facing in (row,row+'~mirrored'):
        for i in range(n):
            with recorded_paint(paint=False) as r:
                im=target.render_frame(facing,i,n)
            by={op.name:op for op in r.ops_for(im)}
            spear,hand=by['spear'],by['near_arm_hand']
            assert spear.parent=='near_arm_hand'
            assert math.dist(spear.world,hand.world)<.35
            assert spear.degrees==pytest.approx(hand.degrees)
            assert by['near_arm_guard'].parent=='near_arm_upper'
            assert by['far_arm_guard'].parent=='far_arm_upper'


def test_turnaround_preserves_spear_hand():
    for i in range(5):
        with recorded_paint(paint=False) as r:
            im=kobold_spearman.render_frame('turnaround',i,5)
        by={op.name:op for op in r.ops_for(im)}
        assert by['spear'].parent=='near_arm_hand'
        assert math.dist(by['spear'].world,by['near_arm_hand'].world)<.35

CIVILIANS = [kobold_miner, kobold_merchant, kobold_shaman, kobold_inventor]


@pytest.mark.parametrize('target', CIVILIANS)
def test_tool_chirality_and_work_poses(target):
    tool = target._art.p.equipment
    rows = ['idle', 'walk', 'run', 'turnaround', 'attack_side']
    rows.extend(a for a in ('work','trade','cast') if any(r==a for r,_,_ in target.ROWS))
    for row in rows:
        n=next(n for a,n,_ in target.ROWS if a==row)
        for facing in ([row] if row=='turnaround' else [row,row+'~mirrored']):
            for i in range(n):
                with recorded_paint(paint=False) as r:
                    im=target.render_frame(facing,i,n)
                by={op.name:op for op in r.ops_for(im)}
                held=by[tool]; hand=by['near_arm_hand']
                assert held.parent=='near_arm_hand'
                assert math.dist(held.world,hand.world)<.35
                assert held.degrees==pytest.approx(hand.degrees)
                if 'headgear' in by:
                    assert by['headgear'].parent=='head'
                if 'pack' in by:
                    assert by['pack'].parent=='torso'


@pytest.mark.parametrize('row', ['idle', 'walk', 'fly', 'fly_idle', 'death'])
@pytest.mark.parametrize('opposite', [False, True])
def test_wing_bone_lengths(row, opposite):
    art=kobold_winged._art
    for i in range(64):
        scene=art.scene(row,i,64,opposite=opposite)
        by={op.name:op for op in scene.ops}
        for name in ('far_wing','near_wing'):
            upper,lower,fan=[by[name+s] for s in ('_upper','_lower','_fan')]
            assert upper.parent=='torso'
            assert lower.parent==name+'_upper'
            assert fan.parent==name+'_lower'
            # Two independently rounded supersampled positions can differ
            # by sqrt(2)/scene.s in distance.
            tol=math.sqrt(2)/scene.s
            assert math.dist(upper.at,lower.at)/scene.s==pytest.approx(19.,abs=tol)
            assert math.dist(lower.at,fan.at)/scene.s==pytest.approx(21.,abs=tol)
