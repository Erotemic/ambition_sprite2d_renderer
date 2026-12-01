"""Check the boxer rig, punch timing, and recorded playback."""
import math

import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PaintedPart, PartDraw, PartFlipbook, PartRaster, recorded_paint,
    replay_measure, CONTINUOUS_REPLAY_TOLERANCE, CONTINUOUS_REPLAY_PARITY,
    CONTINUOUS_REPLAY_BLOB,
)
from ambition_sprite2d_renderer.authoring.rig import yaw_camera
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import mantis_shrimp as m


def test_spatial_joints_and_punch_timing():
    for row,n,_ in m.BASE_ROWS:
        for i in range(n):
            p=m.pose(row,i,n)
            for side in (-1,1):
                for points,lengths in [(m.arm_chain(p,side),m.ARM_LENGTHS)]+[(m.leg_chain(p,side,j),m.LEG_LENGTHS) for j in range(3)]:
                    assert [math.dist(a,b) for a,b in zip(points,points[1:])]==pytest.approx(lengths)
            assert [math.dist(a,b) for a,b in zip(m.abdomen_chain(p),m.abdomen_chain(p)[1:])]==pytest.approx([17.]*5)
    for i in range(6):
        assert m.pose('windup',i,6)==m.pose('attack_side',i,16)
    for row,side in [('attack_side',-1),('attack_cross',1)]:
        idle=m.Pose(); wind=m.pose(row,5,16); active=m.pose(row,7,16)
        assert active.punch_side==side
        assert m.arm_chain(wind,side)[-1][2]<m.arm_chain(idle,side)[-1][2]
        assert m.arm_chain(active,side)[-1][2]>m.arm_chain(idle,side)[-1][2]+15
        assert m.arm_chain(active,side)[-1][2]>m.arm_chain(active,-side)[-1][2]+25
    assert m.pose('death',7,8)==m.pose('death_idle',0,1)


def test_frame_bounds_and_recorded_replay():
    for row,n,_ in m.ROWS:
        for i in range(n):
            with recorded_paint(paint=False) as record:
                frame=m._render_frame(row,i,n)
            ops=record.ops_for(frame)
            assert ops and all(isinstance(op,PaintedPart) for op in ops),(row,i)
            parents = {op.name: op.parent for op in ops if op.bound}
            assert len(ops) == len(parents) + 1 == 36, (row, i)
            assert {op.name for op in ops if not op.bound} == {'thorax'}
            assert parents['tail_fan'] == 'abdomen_4'
            for side in (-1, 1):
                arm = f'arm_{side:+d}'
                assert parents[arm + '_glove'] == arm + '_fore'
                for j in range(3):
                    leg = f'leg_{side:+d}_{j}'
                    assert parents[leg + '_upper'] == ('thorax' if j == 0 else f'abdomen_{j - 1}')
                    assert parents[leg + '_foot'] == leg + '_lower'
            rasters=[PartRaster(op.name,op.sprite,op.pivot) for op in ops]
            draws=[PartDraw(j,op.world,math.radians(op.degrees),
                            (op.scale_x,op.scale_y),track=op.name,opacity=op.opacity)
                   for j,op in enumerate(ops)]
            book=PartFlipbook(m.TARGET_NAME,m.FRAME_SIZE,(0.,0.),rasters,
                             {row:(.06,[draws])},track_parents=parents)
            actual=m._render_frame(row,i,n)
            box=visible_bbox(actual)
            assert box and min(box[0],box[1],actual.width-box[2],actual.height-box[3])>=3,(row,i,box)
            if not row.startswith('swim'):
                assert abs(box[3]-(m.GROUND+1))<=2,(row,i,box)
            wrong,blob=replay_measure(actual,book.recompose(row,0),**CONTINUOUS_REPLAY_TOLERANCE)
            assert wrong<=CONTINUOUS_REPLAY_PARITY and blob<=CONTINUOUS_REPLAY_BLOB,(row,i,wrong,blob)


def test_camera_depth_in_three_quarter_views():
    p=m.Pose()
    for yaw in (-45,45):
        with recorded_paint(paint=False) as record:
            frame=m.view_frame(p,yaw)
        names=[op.name for op in record.ops_for(frame)]
        _,depth=yaw_camera(yaw,m.CX)
        far,near=sorted((-1,1),key=lambda s:depth(m.arm_chain(p,s)[0]))
        assert names.index(f'arm_{far:+d}_glove')<names.index('thorax')<names.index(f'arm_{near:+d}_glove')
        for j in range(3):
            assert names.index(f'leg_{far:+d}_{j}_upper')<names.index('thorax')<names.index(f'leg_{near:+d}_{j}_upper')
