"""Check crown geometry, timing, surface contact and runtime replay."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PaintedPart, PartDraw, PartFlipbook, PartRaster, recorded_paint,
    replay_measure, CONTINUOUS_REPLAY_TOLERANCE, CONTINUOUS_REPLAY_PARITY,
    CONTINUOUS_REPLAY_BLOB,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import sea_anemone as a


def test_tentacle_roots_and_projection():
    for row,n,_ in a.BASE_ROWS:
        for i in range(n):
            p=a.pose(row,i,n)
            assert len({a.tentacle_root(p,j) for j in range(a.TENTACLE_COUNT)})==a.TENTACLE_COUNT
            for j in range(a.TENTACLE_COUNT):
                pts=a.tentacle_path(p,j)
                assert pts[0]==pytest.approx(a.tentacle_root(p,j))
                assert all(math.dist(v,w)>0 for v,w in zip(pts,pts[1:]))
                for yaw in a.TURN_YAWS:
                    project,_=a.camera(yaw)
                    assert a.tentacle_geometry(p,j,yaw)==[project(v) for v in pts]


def test_strike_and_withdrawal():
    for i in range(a.WINDUP_MS//a.SAMPLE_MS):
        assert a.pose('windup',i,6)==a.pose('attack_side',i,16)
    idle=a.Pose(); attack=a.pose('attack_side',7,16); closed=a.pose('retract',6,7)
    assert attack.charge>.58 and attack.lash==pytest.approx(1)
    assert max(v[2] for v in a.tentacle_path(attack,0))>max(v[2] for v in a.tentacle_path(idle,0))+40
    for j in range(a.TENTACLE_COUNT):
        def length(p):
            pts=a.tentacle_path(p,j)
            return sum(math.dist(v,w) for v,w in zip(pts,pts[1:]))
        assert length(closed)<.6*length(idle)
    assert a.pose('retract',6,7)==a.pose('retract_idle',0,4)==a.pose('emerge',0,7)
    assert a.pose('death',7,8)==a.pose('death_idle',0,1)


def test_frame_bounds_and_recorded_replay():
    for row,n,_ in a.ROWS:
        for i in range(n):
            with recorded_paint(paint=False) as record:
                frame=a._render_frame(row,i,n)
            ops=record.ops_for(frame)
            assert ops and all(isinstance(op,PaintedPart) for op in ops),(row,i)
            names=[op.name for op in ops]
            assert set(names)>={'pedal_disc','column','oral_disc',*(f'tentacle_{j}' for j in range(a.TENTACLE_COUNT))}
            assert set(names)<=set(a.TRACK_PARENTS)|{'pedal_disc'}
            assert len(names)==len(set(names))
            rasters=[PartRaster(op.name,op.sprite,op.pivot) for op in ops]
            draws=[PartDraw(j,op.world,math.radians(op.degrees),
                    (op.scale_x,op.scale_y),track=op.name,opacity=op.opacity)
                   for j,op in enumerate(ops)]
            book=PartFlipbook(a.TARGET_NAME,a.FRAME_SIZE,(0.,0.),rasters,
                              {row:(.08,[draws])},track_parents=a.TRACK_PARENTS)
            actual=a._render_frame(row,i,n)
            box=visible_bbox(actual)
            assert box and min(box[0],box[1],actual.width-box[2],actual.height-box[3])>=3,(row,i,box)
            assert abs(box[3]-(a.GROUND+1))<=2,(row,i,box)
            wrong,blob=replay_measure(actual,book.recompose(row,0),**CONTINUOUS_REPLAY_TOLERANCE)
            assert wrong<=CONTINUOUS_REPLAY_PARITY and blob<=CONTINUOUS_REPLAY_BLOB,(row,i,wrong,blob)
