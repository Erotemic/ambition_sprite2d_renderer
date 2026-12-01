"""The two lamps retain the normal hardware and share a runtime pose contract."""
import math
import pytest
from ambition_sprite2d_renderer.targets.characters import barrow_table_lamp as b
from ambition_sprite2d_renderer.authoring.part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def tracks(ops):
    return {op.name: (tuple(v / PartScene.s for v in op.at), op.degrees, op.scale_y) for op in ops}


def delta(a,b):return tuple(x-y for x,y in zip(a,b))


@pytest.mark.parametrize('v',b.VARIANTS)
@pytest.mark.parametrize('yaw',b.TURN_YAWS)
def test_physical_sockets(monkeypatch,v,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    P=b.projection(yaw)
    for prop in (False,True):
        t=tracks(b.prop_frame(v,yaw) if prop else b.view_frame(v,b.IDLE,0,yaw))
        origin,angle,_=t['base']
        assert delta(t['cord'][0],origin)==pytest.approx(P(*b.CORD_SOCKET),abs=2/3)
        assert delta(t['shade'][0],origin)==pytest.approx(P(*b.SHADE_SOCKET),abs=2/3)
        if 'chain' in t:
            assert delta(t['chain'][0],origin)==pytest.approx(P(*b.CHAIN_SOCKET),abs=2/3)
        assert ('ghost' in t)==(not prop)
        assert sum(k.endswith('_stem') for k in t)==(0 if prop else 4)
        assert 'flash' not in t


@pytest.mark.parametrize('yaw',(b.SIDE_YAW,180-b.SIDE_YAW))
@pytest.mark.parametrize('row',('walk','run'))
def test_planted_feet_travel_rearward(monkeypatch,yaw,row):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    feet=[tracks(b.view_frame(b.BRASS_LAMP,b.pose(row,i,12),i/12,yaw))['foot_12_9'][0] for i in range(12)]
    f=math.cos(math.radians(yaw))
    assert all((feet[i+1][0]-feet[i][0])*f<0 for i in range(5))
    assert all((feet[i+1][0]-feet[i][0])*f>0 for i in range(6,11))
    assert feet[9][1]<feet[3][1]


@pytest.mark.parametrize('v',b.VARIANTS)
@pytest.mark.parametrize('yaw',(b.SIDE_YAW,180-b.SIDE_YAW))
def test_flash_attached_and_directional(monkeypatch,v,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    ops=b.view_frame(v,b.FIRE,.45,yaw);t=tracks(ops)
    sign=1 if yaw<90 else -1
    assert 20<sign*(t['flash'][0][0]-t['shade'][0][0])<26
    flash = next(op for op in ops if op.name == 'flash')
    img, pivot = flash.image, flash.pivot
    l,_,r,_=img.getchannel('A').getbbox()
    assert (r-pivot[0] if sign>0 else pivot[0]-l)>b.FLASH_REACH*b.PartScene.s*.85
    assert 'flash' not in tracks(b.view_frame(v,b.READY,.3,yaw))


def test_flash_windows_and_prop_registration():
    assert all(b.pose('attack_side',i/2,20).flash==(1 if 16<=i<22 else 0) for i in range(40))
    for name in ('household_table_lamp','household_ceramic_lamp'):
        for suffix in ('','_left'):
            assert TARGETS[name+suffix]['actor_metadata']['body']['body_kind']=='Scenery'
