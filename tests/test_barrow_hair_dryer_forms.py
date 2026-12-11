"""Check physical sockets, chirality and the active blast window."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import barrow_hair_dryer as b
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def tracks(ops):
    return {op.name: (tuple(v / PartScene.s for v in op.at), op.degrees) for op in ops}


def delta(a,b):return tuple(x-y for x,y in zip(a,b))


@pytest.mark.parametrize('yaw',b.TURN_YAWS)
def test_shared_attachments(monkeypatch,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    for prop in (False,True):
        t=tracks(b.prop_frame(yaw) if prop else b.view_frame(b.IDLE,0,yaw))
        origin,angle=t['shell'];P=b.projection(yaw)
        assert delta(t['cord'][0],origin)==pytest.approx(b.rot(P(*b.CORD_SOCKET),angle),abs=2/3)
        assert t['handle']==t['shell']==t['nozzle']
        visible=math.cos(math.radians(yaw))>.12
        assert ('switch' in t)==visible
        if visible:assert delta(t['switch'][0],origin)==pytest.approx(b.rot(P(*b.SWITCH_SOCKET),angle),abs=2/3)
        assert ('ghost' in t)==(not prop)
        assert not any(k.startswith('heat_') for k in t)


@pytest.mark.parametrize('yaw',(b.SIDE_YAW,180-b.SIDE_YAW))
def test_heat_stream_follows_muzzle_and_facing(monkeypatch,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    t=tracks(b.view_frame(b.FIRE,.5,yaw));origin,angle=t['shell']
    muzzle=b.add(origin,b.rot(b.projection(yaw)(*b.NOZZLE),angle))
    sign=1 if yaw<90 else -1
    at,direction=t['heat_plume']
    assert at==pytest.approx(muzzle,abs=2/3)
    assert direction==pytest.approx(angle)
    ops=b.view_frame(b.FIRE,.5,yaw)
    plume = next(op for op in ops if op.name == 'heat_plume')
    im, pivot = plume.image, plume.pivot
    box=im.getchannel('A').getbbox()
    assert box is not None
    # Full reach in the forward direction; almost no spill behind the nozzle.
    forward=(box[2]-pivot[0] if sign==1 else pivot[0]-box[0])/PartScene.s
    backward=(pivot[0]-box[0] if sign==1 else box[2]-pivot[0])/PartScene.s
    assert b.HEAT_REACH-8 <= forward <= b.HEAT_REACH+1
    assert backward <= 3
    assert im.getchannel('A').getextrema()[1] < 255


def test_attack_window_and_prop_targets():
    assert all(b.pose('attack_side',i,24).blast==1 for i in range(8,16))
    assert all(b.pose('attack_side',i,24).blast==0 for i in list(range(8))+list(range(16,24)))
    for name in ('household_hair_dryer','household_hair_dryer_left'):
        assert TARGETS[name]['actor_metadata']['body']['body_kind']=='Scenery'
