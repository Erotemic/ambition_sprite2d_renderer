"""The cabinet family keeps its hardware attached and its effects in-window."""
import math
from dataclasses import replace

import pytest
from ambition_sprite2d_renderer.targets.characters import barrow_kitchen_cabinets as b
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def tracks(ops):
    return {op.name: tuple(v / PartScene.s for v in op.at) for op in ops}


@pytest.mark.parametrize('v', b.VARIANTS)
@pytest.mark.parametrize('yaw', b.FRIDGE.turn_yaws)
def test_ordinary_hardware(monkeypatch,v,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    for ordinary in (False,True):
        p=b.Pose(spirit=0) if ordinary else b.idle(v)
        t=tracks(b.view_frame(v,p,0,yaw,prop_form=ordinary))
        root=t['cabinet']
        assert b.sub(t['cord'],root)==pytest.approx(v.project(yaw)(*v.cord),abs=2/3)
        expected=v.project(yaw)(*v.hinge) if v.fridge else (0,0)
        assert b.sub(t['door'],root)==pytest.approx(expected,abs=2/3)
        assert ('spirit' in t or 'peek' in t)==(not ordinary)
        assert not ('spirit' in t and 'peek' in t)
        assert sum(k.endswith('_stem') for k in t)==(0 if ordinary else 4)
        assert 'blast' not in t


@pytest.mark.parametrize('yaw',b.TURN_YAWS)
def test_fridge_door_hinge_and_width(yaw):
    v=b.FRIDGE
    root,F=b.door_transform(v,yaw,0)
    assert root==v.project(yaw)(*v.hinge)
    for angle in (0,24,56,100):
        r,f=b.door_transform(v,yaw,angle)
        assert r==root
        assert f(0,0)==pytest.approx((0,0))
        assert f(0,40)==pytest.approx((0,40))
        # The physical free edge rotates about the hinge, not the cabinet center.
        p=v.project(yaw);a=math.radians(angle);hx,hz,hy=v.hinge;w=2*v.width-4
        assert f(w,0)==pytest.approx(b.sub(p(hx+w*math.sin(a),hz+w*math.cos(a),hy),root))


@pytest.mark.parametrize('v',b.VARIANTS)
@pytest.mark.parametrize('yaw',(b.FRIDGE.side_yaw,180-b.FRIDGE.side_yaw))
@pytest.mark.parametrize('row',('walk','run'))
def test_forward_gait(monkeypatch,v,yaw,row):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    x,z=v.mounts[-1];name=f'foot_{x}_{z}'
    feet=[tracks(b.view_frame(v,b.pose(v,row,i,12),i/12,yaw))[name] for i in range(12)]
    f=math.cos(math.radians(yaw))
    assert all((feet[i+1][0]-feet[i][0])*f<0 for i in range(5))
    assert all((feet[i+1][0]-feet[i][0])*f>0 for i in range(6,11))
    assert feet[9][1]<feet[3][1]


@pytest.mark.parametrize('v',b.VARIANTS)
@pytest.mark.parametrize('yaw',(b.FRIDGE.side_yaw,180-b.FRIDGE.side_yaw))
def test_attack_window_and_emission(monkeypatch,v,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    n=v.startup+v.active+v.recovery
    for i in (0,v.startup-1,v.startup,v.startup+v.active-1,v.startup+v.active,n-1):
        p=b.pose(v,'attack_side',i,n)
        t=tracks(b.view_frame(v,p,i/(n-1),yaw))
        active=v.startup<=i<v.startup+v.active
        assert ('blast' in t)==active
        if active:
            side=1 if yaw<90 else -1
            shelf=.37 if v.fridge else .55
            root=b.rot(v.project(yaw)(v.depth+4,0 if v.fridge else -8,-v.height*shelf),p.tilt*side)
            assert b.sub(t['blast'],t['cabinet'])==pytest.approx(root,abs=2/3)
            assert (p.door>=90)==v.fridge


def test_prop_targets():
    for name in ('household_refrigerator','household_refrigerator_open','household_microwave'):
        for suffix in ('','_left'):
            assert TARGETS[name+suffix]['actor_metadata']['body']['body_kind']=='Scenery'


@pytest.mark.parametrize('yaw',(b.FRIDGE.side_yaw,180-b.FRIDGE.side_yaw))
def test_cold_blast_door_clears_opening_and_frost_is_attached(monkeypatch,yaw):
    """The active door must not obscure the cavity in either facing."""
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    v=b.FRIDGE
    P=v.project(yaw)
    n=v.startup+v.active+v.recovery
    p=b.pose(v,'attack_side',v.startup,n)
    root,F=b.door_transform(v,yaw,p.door)
    # The free edge and the hinge must project on the opposite side of the
    # hinge from the cavity, rather than lying across the front opening.
    free=b.add(root,F(2*v.width-4,0))
    other=P(v.depth+1,v.width-2,-v.height+4)
    assert (free[0]-root[0])*(other[0]-root[0])<0
    t=tracks(b.view_frame(v,p,0,yaw))
    assert t['frost']==t['cabinet']
    start=b.pose(v,'windup',0,v.startup)
    charge=b.pose(v,'windup',v.startup-1,v.startup)
    assert start.door < charge.door
    assert 'frost' not in tracks(b.view_frame(v,start,0,yaw))
    assert 'frost' in tracks(b.view_frame(v,charge,1,yaw))
    assert 'frost' not in tracks(b.prop_frame(v,yaw,opened=True))
    assert 'frost' not in tracks(b.view_frame(v,b.idle(v),0,yaw))
