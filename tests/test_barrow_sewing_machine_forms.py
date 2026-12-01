"""Regression tests for the shared machine, chiral hardware, and tethered needle."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import barrow_sewing_machine as b
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def tracks(ops):
    return {op.name: (tuple(v / PartScene.s for v in op.at), op.degrees, op.scale_y) for op in ops}


def delta(a,b):return tuple(x-y for x,y in zip(a,b))


@pytest.mark.parametrize('yaw',b.TURN_YAWS)
def test_prop_and_haunted_share_hardware(monkeypatch,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    P=b.projection(yaw)
    for prop in (False,True):
        t=tracks(b.prop_frame(yaw) if prop else b.view_frame(b.IDLE,0,yaw))
        origin,angle,_=t['bed']
        for name,socket in [('cord',b.CORD_SOCKET),('handwheel',b.WHEEL_SOCKET),
                            ('spool',b.SPOOL_SOCKET),('needle',b.CLAMP_SOCKET)]:
            assert delta(t[name][0],origin)==pytest.approx(P(*socket),abs=2/3)
        assert ('guide' in t)==(math.cos(math.radians(yaw))>.12)
        if 'guide' in t:assert delta(t['guide'][0],origin)==pytest.approx(P(*b.GUIDE_SOCKET),abs=2/3)
        assert ('ghost' in t)==(not prop)
        assert sum(k.endswith('_stem') for k in t)==(0 if prop else 4)
        assert t['needle'][1:]==(0,1)
        assert 'thread' in t and 'presser' in t


@pytest.mark.parametrize('yaw',(b.SIDE_YAW,180-b.SIDE_YAW))
@pytest.mark.parametrize('row',('walk','run'))
def test_gait_stance(monkeypatch,yaw,row):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    feet=[tracks(b.view_frame(b.pose(row,i,12),i/12,yaw))['foot_30_13'][0] for i in range(12)]
    f=math.cos(math.radians(yaw))
    assert all((feet[i+1][0]-feet[i][0])*f<0 for i in range(5))
    assert all((feet[i+1][0]-feet[i][0])*f>0 for i in range(6,11))
    assert feet[9][1]<feet[3][1]


@pytest.mark.parametrize('yaw',(b.SIDE_YAW,180-b.SIDE_YAW))
def test_needle_thrust_tracks_its_thread(monkeypatch,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    t=tracks(b.view_frame(b.JAB,.5,yaw));origin,angle,_=t['bed']
    body=lambda q:b.add(origin,b.rot(q,angle))
    at,degrees,scale,eye=b.needle_pose(b.JAB,yaw,body)
    sign=1 if yaw<90 else -1
    assert t['needle'][0]==pytest.approx(at,abs=2/3)
    assert t['needle'][1:]==pytest.approx((degrees,scale))
    tip=b.add(at,b.rot((0,b.NEEDLE_LENGTH*scale),degrees))
    assert 86<sign*(tip[0]-origin[0])<94
    assert abs(tip[1]-eye[1])<.01
    ops=b.view_frame(b.JAB,.5,yaw)
    thread = next(op for op in ops if op.name == 'thread')
    im, pivot, root = thread.image, thread.pivot, thread.at
    # Thread pixels actually reach the needle eye in its local raster.
    sx=round(eye[0]*PartScene.s-root[0]+pivot[0]);sy=round(eye[1]*PartScene.s-root[1]+pivot[1])
    assert im.crop((sx-5,sy-5,sx+6,sy+6)).getchannel('A').getbbox()


def test_attack_windows_and_prop_registration():
    assert all(b.pose('attack_side',i,22).thrust==1 for i in range(8,12))
    assert all(b.pose('attack_side',i,22).thrust==0 for i in [*range(8),*range(12,22)])
    for name in ('household_sewing_machine','household_sewing_machine_left'):
        assert TARGETS[name]['actor_metadata']['body']['body_kind']=='Scenery'
