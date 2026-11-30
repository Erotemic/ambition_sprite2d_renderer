"""Check the arm identities, surface contact and recorded playback."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PaintedPart, PartDraw, PartFlipbook, PartRaster, recorded_paint,
    replay_measure, CONTINUOUS_REPLAY_TOLERANCE, CONTINUOUS_REPLAY_PARITY,
    CONTINUOUS_REPLAY_BLOB,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import octopus as o


def test_spatial_arm_roots_and_projection():
    for row,n,_ in o.BASE_ROWS:
        for i in range(n):
            p=o.pose(row,i,n)
            roots={o.arm_root(p,j) for j in range(o.ARM_COUNT)}
            assert len(roots)==8
            for j in range(o.ARM_COUNT):
                pts=o.arm_path(p,j)
                assert pts[0]==pytest.approx(o.arm_root(p,j))
                assert all(math.dist(a,b)>0 for a,b in zip(pts,pts[1:]))
                for yaw in o.TURN_YAWS:
                    project,_=o.camera(yaw)
                    assert o.arm_geometry(p,j,yaw)==[project(q) for q in pts]
    assert o.pose('death',7,8)==o.pose('death_idle',0,1)
    for i in range(o.WINDUP_MS//o.SAMPLE_MS):
        assert o.pose('windup',i,5)==o.pose('attack_side',i,15)


def test_swim_and_attack_are_distinct():
    idle=o.Pose();swim=o.pose('swim',3,10)
    assert sum(o.arm_path(swim,j)[-1][2] for j in range(8)) < -300
    attack=o.pose('attack_side',7,15)
    assert o.arm_path(attack,0)[-1][2]>o.arm_path(idle,0)[-1][2]
    assert o.arm_path(attack,0)[-1][1]<o.arm_path(idle,0)[-1][1]


def test_frame_bounds_and_recorded_replay():
    for row,n,_ in o.ROWS:
        for i in range(n):
            with recorded_paint(paint=False) as record:
                frame=o._render_frame(row,i,n)
            ops=record.ops_for(frame)
            assert ops and all(isinstance(op,PaintedPart) for op in ops),(row,i)
            assert {op.name for op in ops}==set(o.TRACK_PARENTS)|{'mantle'},(row,i)
            assert len(ops)==11
            rasters=[PartRaster(op.name,op.sprite,op.pivot) for op in ops]
            draws=[PartDraw(j,op.world,math.radians(op.degrees),
                     (op.scale_x,op.scale_y),track=op.name,opacity=op.opacity)
                   for j,op in enumerate(ops)]
            book=PartFlipbook(o.TARGET_NAME,o.FRAME_SIZE,(0.,0.),rasters,
                {row:(.08,[draws])},track_parents=o.TRACK_PARENTS)
            actual=o._render_frame(row,i,n)
            box=visible_bbox(actual)
            assert box and min(box[0],box[1],actual.width-box[2],actual.height-box[3])>=3,(row,i,box)
            if not row.startswith('swim'):
                assert abs(box[3]-(o.GROUND+1))<=2,(row,i,box)
            wrong,blob=replay_measure(actual,book.recompose(row,0),**CONTINUOUS_REPLAY_TOLERANCE)
            assert wrong<=CONTINUOUS_REPLAY_PARITY and blob<=CONTINUOUS_REPLAY_BLOB,(row,i,wrong,blob)
