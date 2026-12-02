"""Geometry checks for the shared dragon rig (no atlas rebuild required)."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.targets.characters import dragon, drake
from ambition_sprite2d_renderer.targets.characters._terrestrial_dragon import (
    NECK_LENGTHS, TAIL_LENGTHS, STANCE,
)


def recorded(target, row, index, count):
    with recorded_paint(paint=False) as recorder:
        image = target.render_frame(row, index, count)
    return {op.name: op for op in recorder.ops_for(image)}


@pytest.mark.parametrize('target', [dragon, drake])
@pytest.mark.parametrize('row', ['walk', 'run'])
def test_stance_feet_and_rigid_axial_links(target, row):
    previous = {}
    for i in range(48):
        scene = target._art.scene(row, i, 48)
        by = {op.name: op for op in scene.ops}
        def at(name):
            return tuple(v/scene.s for v in by[name].at)
        for name in by:
            if name.endswith('_paw'):
                fore, near = 'fore' in name, 'near' in name
                t = (i/48 + (.5 if fore else 0.) + (.5 if not near else 0.)) % 1
                if t < STANCE:
                    x, y = at(name)
                    assert y == pytest.approx(target.GROUND-12-(0 if near else 11), abs=.35)
                    if name in previous and previous[name][0] < t:
                        assert x <= previous[name][1] + .35
                    previous[name] = (t, x)
                else:
                    previous.pop(name, None)
        for prefix, lengths in [('tail', TAIL_LENGTHS), ('neck', NECK_LENGTHS)]:
            for j, L in enumerate(lengths[:-1]):
                a, b = f'{prefix}_{j}', f'{prefix}_{j+1}'
                assert by[b].parent == a
                assert math.dist(at(a), at(b)) == pytest.approx(L, abs=.5)
                # The child pivot is at the parent's distal end.
                local = rotate_point(sub(at(b),at(a)), -by[a].degrees)
                assert local == pytest.approx((L,0.), abs=.5)
        assert math.dist(at('head'),at('neck_2')) == pytest.approx(NECK_LENGTHS[-1], abs=.5)


@pytest.mark.parametrize('row', ['idle', 'fly', 'takeoff', 'dive', 'death'])
def test_wing_wrist_and_jaw_attachments(row):
    n = next(n for a,n,_ in dragon.ROWS if a==row)
    for i in range(n):
        scene=dragon._art.scene(row,i,n)
        by={op.name:op for op in scene.ops}
        def local(child, parent):
            a,b=by[parent],by[child]
            assert b.parent == parent
            return rotate_point(tuple(v/scene.s for v in sub(b.at,a.at)), -a.degrees)
        for name in ('near_wing','far_wing'):
            assert local(name+'_fan',name) == pytest.approx((-48.,-90.), abs=.5)
        assert local('jaw','head') == pytest.approx((-3.,12.), abs=.5)
        assert local('near_horn','head') == pytest.approx((-18.,-27.), abs=.5)


@pytest.mark.parametrize('target', [dragon, drake])
def test_mirror_records_and_turnaround(target):
    side = recorded(target,'walk',3,16)
    mirror = recorded(target,'walk~mirrored',3,16)
    assert side.keys() == mirror.keys()
    for name, draw in side.items():
        other=mirror[name]
        assert other.parent == draw.parent
        assert other.world[0] + draw.world[0] == pytest.approx(target.FRAME_SIZE[0], abs=.55)
        assert other.world[1] == pytest.approx(draw.world[1], abs=.1)
    front = recorded(target,'turnaround',2,5)
    assert front['front_head'].parent == 'front_neck'
    assert front['front_jaw'].parent == 'front_head'
    assert ('near_wing_fan' in side) == target._art.p.winged
