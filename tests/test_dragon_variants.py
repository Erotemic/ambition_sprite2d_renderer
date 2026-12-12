"""Test the new anatomical topologies and authored contact invariants."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import rotate_point, sub
from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.targets.characters import hydra, wyvern
from ambition_sprite2d_renderer.targets.characters._dragon_family import STANCE
from ambition_sprite2d_renderer.targets.characters._dragon_variants import HYDRA_CONTACT, HYDRA_NECKS, WING_LENGTHS


def _scene(target,row,i,n,view='side'):
    scene=target._art.scene(row,i,n,view)
    return {op.name:op for op in scene.ops}, scene.s


def _at(op,s):
    return tuple(v/s for v in op.at)


def _local(ops,s,child,parent):
    a,b=ops[parent],ops[child]
    assert b.parent==parent
    return rotate_point(sub(_at(b,s),_at(a,s)),-a.degrees)


@pytest.mark.parametrize('row',['idle','attack_side','walk','death'])
def test_each_hydra_neck_is_independently_articulated(row):
    for i in range(13):
        ops,s=_scene(hydra,row,i,13)
        for j,(_,lengths,_) in enumerate(HYDRA_NECKS):
            for k,L in enumerate(lengths):
                name=f'neck{j}_{k}'
                child=f'neck{j}_{k+1}' if k<3 else f'head{j}'
                assert _local(ops,s,child,name)==pytest.approx((L,0.),abs=.5)
                assert ops[name].parent==('torso' if k==0 else f'neck{j}_{k-1}')
            assert _local(ops,s,f'head{j}_jaw',f'head{j}')==pytest.approx((-4.,8.),abs=.5)


def test_hydra_bites_are_staggered():
    art = hydra._art
    root = (380., 411.)
    frames = art.bite_hitbox()['frames']
    for j, first in enumerate(HYDRA_CONTACT):
        jaws = [art.neck_pose(j, root, 0., i/(art.ATTACK_FRAMES - 1), 'attack_side', 'side', 0.)[2]
                for i in (first - 1, first, first + 1)]
        assert jaws[0] > jaws[1] > jaws[2]
        assert not frames[first - 1]['poly']
        assert frames[first]['poly'] and frames[first + 1]['poly']


@pytest.mark.parametrize('target,ends', [(hydra, ('hind', 'fore')), (wyvern, ('hind',))])
def test_front_leg_projection_keeps_the_knees_apart(target, ends):
    ops, scale = _scene(target, 'idle', 0, 12, 'front')
    for end in ends:
        far, near = (_at(ops[f'{side}_{end}_lower'], scale) for side in ('far', 'near'))
        assert far[0] + 20 < near[0]


@pytest.mark.parametrize('row',['idle','walk','run','fly','takeoff','dive','death'])
def test_wyvern_uses_wings_as_forelimbs(row):
    for i in range(17):
        ops,s=_scene(wyvern,row,i,17)
        assert not any('fore' in name for name in ops)
        for name in ('far_wing','near_wing'):
            assert _local(ops,s,name+'_lower',name+'_upper')==pytest.approx((WING_LENGTHS[0],0),abs=.5)
            for part in ('fan','knuckle'):
                assert _local(ops,s,name+'_'+part,name+'_lower')==pytest.approx((WING_LENGTHS[1],0),abs=.5)
            assert math.dist(_at(ops[name+'_web'],s),_at(ops[name+'_upper'],s))<.1


@pytest.mark.parametrize('target',[hydra,wyvern])
@pytest.mark.parametrize('row',['walk','run'])
def test_ground_contact_and_sweep(target,row):
    previous={}
    for i in range(96):
        ops,s=_scene(target,row,i,96)
        for name,op in ops.items():
            if not name.endswith(('_paw','_knuckle')):continue
            near='near' in name;fore='fore' in name or 'wing' in name
            t=(i/96+(.5 if fore else 0.)+(.5 if not near else 0.))%1
            x,y=_at(op,s)
            if t<STANCE:
                assert y==pytest.approx(target.GROUND-12-(0 if near else 11),abs=.35)
                if name in previous and previous[name][0]<t:
                    assert x<=previous[name][1]+.35
                previous[name]=(t,x)
            else:
                previous.pop(name,None)


@pytest.mark.parametrize('target',[hydra,wyvern])
def test_mirror_preserves_anatomical_attachment_ids(target):
    def ops(row):
        with recorded_paint(paint=False) as recorder:
            im=target.render_frame(row,4,16)
        return {op.name:op for op in recorder.ops_for(im)}
    a,b=ops('walk'),ops('walk~mirrored')
    assert a.keys()==b.keys()
    for name,op in a.items():
        assert b[name].parent==op.parent
        assert b[name].world[0]+op.world[0]==pytest.approx(target.FRAME_SIZE[0],abs=.55)
        assert b[name].world[1]==pytest.approx(op.world[1],abs=.1)
