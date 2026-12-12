"""Civilian service robot family: actual rendered poses and target contracts."""
import pytest
from PIL import ImageChops

from ambition_sprite2d_renderer.targets.characters import service_robots as s


@pytest.mark.parametrize('robot',s.ROBOTS,ids=lambda r:r.target)
def test_robot_views_and_work(robot):
    for yaw in (-135,-90,-48,0,48,90,135,180):
        im=s.view_frame(robot,yaw=yaw)
        x0,y0,x1,y1=im.getbbox()
        assert 0<x0<x1<im.width and 0<y0<y1<im.height
    idle=s.view_frame(robot,yaw=48)
    work=s.view_frame(robot,'interact',4,8,yaw=48)
    assert ImageChops.difference(idle,work).convert('RGB').getbbox()
    actor=s.TARGETS[robot.target]['actor_metadata']
    assert actor['actor']['display_name']==robot.name
    assert actor['body']['body_plan']==('Biped' if robot.base=='feet' else 'Wheeled')
    assert actor['animation_bindings']['interaction.use']['animation']=='interact'


def test_role_features_are_distinct():
    assert len({r.target for r in s.ROBOTS})==len(s.ROBOTS)
    assert len({r.objective for r in s.ROBOTS})==len(s.ROBOTS)
    assert {r.feature for r in s.ROBOTS}=={'register','parcel','repair','brush'}
