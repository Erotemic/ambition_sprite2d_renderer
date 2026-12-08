"""A projected multi-legged animal still stands on one platform edge."""
import math

import pytest
from ambition_sprite2d_renderer.authoring.rig import add, yaw_camera
from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint
from ambition_sprite2d_renderer.core.measure import transformed_visible_y_bounds, visible_bbox
from ambition_sprite2d_renderer.targets.characters import riffle_alien as r


def test_six_reachable_contacts_share_the_authored_floor():
    for row, count, _ in r.BASE_ROWS:
        for i in range(2*count):
            t=i/(2*count-1)
            yaws=(-r.YAW+2*r.YAW*t,) if row=='turnaround' else (-r.YAW,r.YAW)
            for yaw in yaws:
                p=r.pose(row,t)
                project,_=yaw_camera(yaw,0.,depth_to_y=r.DEPTH_TO_Y)
                center=r.body_center(p,yaw)
                legs=r.leg_poses(p,yaw)
                assert len(legs)==6
                assert sum(leg.lift<1e-6 for leg in legs)>=3
                for leg in legs:
                    assert math.dist(leg.hip,leg.joint)==pytest.approx(r.LEG_LENGTHS[0])
                    assert math.dist(leg.joint,leg.tip)==pytest.approx(r.LEG_LENGTHS[1])
                    tip=add(center,project(leg.tip))
                    assert tip==pytest.approx(leg.goal,abs=1e-6)
                    sole=r.pad_floor_offset(leg.name,yaw,leg.theta,leg.depth<0)
                    assert tip[1]+sole==pytest.approx(r.GROUND-leg.lift,abs=1e-6)


def test_every_authored_foot_is_grounded_or_intentionally_lifted():
    # Observe the actual named pad rasters, not the nominal ankle alone.
    # A tolerance of one published pixel accounts for raster sampling.
    for row,count,_ in r.ROWS:
        for i in range(count):
            base=r.MIRROR_OF.get(row,row)
            t=r.frame_phase(i,count,base in r.LOOPS)
            yaw=(-r.YAW+2*r.YAW*i/max(1,count-1) if base=='turnaround'
                 else (-r.YAW if row in r.MIRROR_OF else r.YAW))
            expected={leg.name+'_pad':r.GROUND-1-leg.lift
                      for leg in r.leg_poses(r.pose(base,t),yaw)}
            with recorded_paint(paint=True) as record:
                frame=r.render_frame(row,i,count)
            pads={op.name:op for op in record.ops_for(frame) if op.name in expected}
            assert pads.keys()==expected.keys()
            for name,op in pads.items():
                _,bottom=transformed_visible_y_bounds(op.sprite,op.pivot,op.degrees,op.scale_y)
                assert op.world[1]+bottom==pytest.approx(expected[name],abs=1.0),(row,i,name)
            assert abs(visible_bbox(frame)[3]-r.GROUND)<=1,(row,i)
