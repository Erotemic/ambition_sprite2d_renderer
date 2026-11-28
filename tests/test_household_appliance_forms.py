"""Ordinary and possessed forms share physical attachment coordinates."""
import math

import pytest
from ambition_sprite2d_renderer.targets.characters import barrow_minions as toaster
from ambition_sprite2d_renderer.targets.characters import barrow_vacuum as vacuum
from ambition_sprite2d_renderer.targets.characters._part_scene import PartScene
from ambition_sprite2d_renderer.targets.props.household_appliances import TARGETS


def locations(ops):
    return {name: (at[0]/PartScene.s, at[1]/PartScene.s)
            for name, _im, _pivot, at, _deg, _sy in ops}


def delta(a, b):
    return tuple(x-y for x,y in zip(a,b))


@pytest.mark.parametrize('yaw', vacuum.TURN_YAWS)
def test_hose_is_connected_and_parked_in_both_forms(monkeypatch, yaw):
    monkeypatch.setattr(PartScene, 'finish', lambda self, **kw: self.ops)
    P=vacuum.projection(yaw)
    for prop_form in (False, True):
        idle=vacuum.view_frame(vacuum.IDLE,0,yaw,prop_form=prop_form)
        idle=locations(idle)
        for track, socket in [('hose_collar',vacuum.HOSE_SOCKET),
                              ('hose',vacuum.HOSE_OUTLET),
                              ('nozzle',vacuum.PARKED_NOZZLE),
                              ('nozzle_clip',vacuum.NOZZLE_CLIP)]:
            assert delta(idle[track],idle['motor']) == pytest.approx(P(*socket),abs=2/3)
        # The nozzle's straight final segment is downward into the clip.
        root,tip,pts=vacuum.hose_points(vacuum.IDLE,P,lambda q:q,yaw)
        assert pts[0] == pytest.approx(root)
        assert pts[-1] == pytest.approx(tip)
        assert tip[1]>pts[-2][1]
        assert P(*vacuum.NOZZLE_CLIP)[0] == pytest.approx(tip[0])
        assert 0 < P(*vacuum.NOZZLE_CLIP)[1]-tip[1] < 10
        assert ('ghost' in idle) is (not prop_form)
        assert ('ghost_face' in idle) is (not prop_form)


@pytest.mark.parametrize('yaw', vacuum.TURN_YAWS)
def test_hose_does_not_leave_coupling_when_extended(yaw):
    P=vacuum.projection(yaw)
    for pose in (vacuum.READY,vacuum.SUCK,vacuum.SNAP,vacuum.SPENT):
        root,tip,pts=vacuum.hose_points(pose,P,lambda q:q,yaw)
        assert root == pytest.approx(P(*vacuum.HOSE_OUTLET))
        assert pts[0] == pytest.approx(root)
        assert pts[-1] == pytest.approx(tip)
        assert all(math.isfinite(coord) for point in pts for coord in point)


@pytest.mark.parametrize('yaw', toaster.TURN_YAWS)
def test_toaster_prop_keeps_chassis_but_no_haunted_limbs(monkeypatch,yaw):
    monkeypatch.setattr(PartScene, 'finish', lambda self, **kw: self.ops)
    P=toaster._turn_projection(yaw)
    static=locations(toaster.prop_frame(yaw))
    enemy=locations(toaster._view_frame(toaster.IDLE,0,yaw))
    for track in ('cord','lever'):
        assert delta(static[track],static['case']) == pytest.approx(delta(enemy[track],enemy['case']),abs=2/3)
    assert not any('spirit' in name or name.endswith('_upper') or name.endswith('_lower') for name in static)
    for x in (-18,18):
        for z in (-12,12):
            assert delta(static[f'rubber_foot_{x}_{z}'],static['case']) == pytest.approx(P(x,z,14),abs=2/3)


def test_prop_metadata_is_static_scenery():
    for name,spec in TARGETS.items():
        meta=spec['actor_metadata']
        assert meta['body']['body_kind']=='Scenery'
        assert meta['brain']['default_preset']=='stand_still'
        assert meta['actions']['default_preset']=='peaceful'
        assert meta['animation_bindings']=={'default':{'animation':'idle','events':[]}}
