"""Public-facing robot family: silhouette, native motion and role contracts."""
import pytest
from PIL import ImageChops
from ambition_sprite2d_renderer.targets.characters import civilian_robots as robots


@pytest.mark.parametrize('robot',robots.ROBOTS,ids=lambda r:r.target)
def test_draw_views_and_actions(robot):
    for yaw in (-135,-90,-42,0,42,90,135,180):
        im=robots.view_frame(robot,yaw=yaw)
        x0,y0,x1,y1=im.getbbox()
        assert 0<x0<x1<im.width and 0<y0<y1<im.height
    idle=robots.view_frame(robot,yaw=42)
    for row,i,n in [('walk',3,12),('talk',1,8),('interact',4,10),('hit',2,5),('death',6,7)]:
        frame=robots.view_frame(robot,row,i,n,yaw=42)
        assert ImageChops.difference(idle,frame).convert('RGB').getbbox()
        assert frame.getbbox()[0]>0 and frame.getbbox()[2]<frame.width
    data=robots.TARGETS[robot.target]['actor_metadata']
    assert data['body']['body_plan']=='HumanoidBiped'
    assert data['animation_bindings']['interaction.use']['animation']=='interact'
    assert robot.objective in data['authoring_description']


def test_unique_roles_and_ids():
    assert len(robots.TARGETS)==4
    assert len({r.objective for r in robots.ROBOTS})==4
    assert len({r.style for r in robots.ROBOTS})==4
    assert not set(robots.TARGETS)&{'robot_tally','robot_dispatch','robot_patch','robot_sweep','player_robot_v3'}
