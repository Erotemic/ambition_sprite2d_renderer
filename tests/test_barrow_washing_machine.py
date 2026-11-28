"""Runtime attachment, gait and attack-window contracts for the washer."""
import math

import pytest
from ambition_sprite2d_renderer.targets.characters import barrow_washing_machine as b
from ambition_sprite2d_renderer.targets.characters._part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def tracks(ops):
    return {name: tuple(v / PartScene.s for v in at) for name, _, _, at, _, _ in ops}


@pytest.mark.parametrize('yaw', b.TURN_YAWS)
def test_rigid_hardware_and_ordinary_form(monkeypatch, yaw):
    monkeypatch.setattr(PartScene, 'finish', lambda self, **kw: self.ops)
    ordinary = tracks(b.prop_frame(yaw))
    haunted = tracks(b.view_frame(b.IDLE, 0, yaw))
    for t in (ordinary, haunted):
        base = t['cabinet']
        for name in ('door', 'controls', 'drum', 'glass', 'drain_hose'):
            assert t[name] == base
        assert tuple(x-y for x,y in zip(t['cord'],base)) == pytest.approx(
            b.projection(yaw)(*b.CORD_SOCKET), abs=2/3)
    assert 'spirit' not in ordinary and 'spirit' in haunted
    assert not any(k.endswith('_stem') for k in ordinary)
    assert sum(k.endswith('_stem') for k in haunted) == len(b.MOUNTS)


@pytest.mark.parametrize('yaw', (b.SIDE_YAW,180-b.SIDE_YAW))
@pytest.mark.parametrize('row', ('walk','run'))
def test_forward_gait(monkeypatch,yaw,row):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    pts=[tracks(b.view_frame(b.pose(row,i,12),i/12,yaw))['foot_19_22'] for i in range(12)]
    f=math.cos(math.radians(yaw))
    assert all((pts[i+1][0]-pts[i][0])*f<0 for i in range(5))
    assert all((pts[i+1][0]-pts[i][0])*f>0 for i in range(6,11))
    assert pts[9][1]<pts[3][1]


def test_attack_effect_window_and_props(monkeypatch):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    for i in (0,9,10,13,14,23):
        p=b.pose('attack_side',i,24)
        ops=tracks(b.view_frame(p,i/23,b.SIDE_YAW))
        assert ('shock_1' in ops)==('shock_-1' in ops)==(10<=i<14)
        if 10<=i<14:
            assert ops['shock_1']==ops['shock_-1']==(b.CENTER_X,b.GROUND-5)
    for suffix in ('','_left'):
        assert TARGETS['household_washing_machine'+suffix]['actor_metadata']['body']['body_kind']=='Scenery'
