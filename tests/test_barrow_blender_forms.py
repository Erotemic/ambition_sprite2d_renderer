"""The blender has physical appliance sockets, both facings and a forward gait."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import barrow_blender as b
from ambition_sprite2d_renderer.targets.characters._part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def tracks(ops):
    return {name: (tuple(a/PartScene.s for a in at), angle, sy)
            for name, _im, _pivot, at, angle, sy in ops}


def delta(a,b):return tuple(x-y for x,y in zip(a,b))


@pytest.mark.parametrize('yaw',b.TURN_YAWS)
def test_prop_and_haunted_appliance_share_physical_sockets(monkeypatch,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    ordinary=tracks(b.prop_frame(yaw))
    haunted=tracks(b.view_frame(b.IDLE,0,yaw))
    P=b.projection(yaw)
    for name,socket in [('dial',b.DIAL_SOCKET),('lid',b.LID_SEAT),('cord',b.CORD_SOCKET)]:
        for view in (ordinary,haunted):
            assert delta(view[name][0],view['base'][0]) == pytest.approx(P(*socket),abs=2/3)
    for name in ('handle','jar_back','jar_front','blade'):
        assert delta(ordinary[name][0],ordinary['base'][0]) == pytest.approx(delta(haunted[name][0],haunted['base'][0]),abs=2/3)
    assert not any(name.startswith(('ghost','vapor')) or name.endswith('_stem') for name in ordinary)
    assert 'ghost' in haunted and 'ghost_face' in haunted
    assert len([name for name in ordinary if name.startswith('foot_')])==4
    assert len([name for name in haunted if name.endswith('_stem')])==4


@pytest.mark.parametrize('yaw',(b.SIDE_YAW,180-b.SIDE_YAW))
@pytest.mark.parametrize('row',('walk','run'))
def test_actual_feet_move_rearward_in_stance(monkeypatch,yaw,row):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    # foot_17_12 is planted during first half of cycle, raised during second.
    n=12; f=math.cos(math.radians(yaw))
    feet=[tracks(b.view_frame(b.pose(row,i,n),i/n,yaw))['foot_17_12'][0] for i in range(n)]
    for i in range(5):assert (feet[i+1][0]-feet[i][0])*f<0
    for i in range(6,11):assert (feet[i+1][0]-feet[i][0])*f>0
    assert feet[9][1]<feet[3][1]


@pytest.mark.parametrize('yaw',b.TURN_YAWS)
def test_haunted_lid_only_lifts_during_possession(monkeypatch,yaw):
    monkeypatch.setattr(PartScene,'finish',lambda self,**kw:self.ops)
    P=b.projection(yaw)
    active=tracks(b.view_frame(b.WHIRL,.4,yaw))
    expected=b.add(P(*b.LID_SEAT),(0,-b.WHIRL.lid))
    assert delta(active['lid'][0],active['base'][0])==pytest.approx(expected,abs=2/3)
    assert len([name for name in active if name.startswith('vapor_')])==4


def test_active_attack_matches_frames_and_prop_registration():
    n=22
    assert all(b.pose('attack_side',i,n).whirl==1 for i in range(8,12))
    assert all(b.pose('attack_side',i,n).whirl==0 for i in range(8))
    assert b.pose('attack_side',12,n).whirl==0
    for name in ('household_blender','household_blender_left'):
        assert TARGETS[name]['actor_metadata']['body']['body_kind']=='Scenery'
