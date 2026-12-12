"""Check Oriotoko's surface contact, poses, and independent runtime parts."""

import math

import numpy as np
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PaintedPart, PartDraw, PartFlipbook, PartRaster, recorded_paint,
    replay_measure, CONTINUOUS_REPLAY_TOLERANCE, CONTINUOUS_REPLAY_PARITY,
    CONTINUOUS_REPLAY_BLOB,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import oriotoko as o


def test_surface_contact_and_arm_attachment():
    for yaw in o.TURN_YAWS:
        box = visible_bbox(o.view_frame(o.Pose(), yaw))
        assert abs(box[3] - o.GROUND) <= 2
        assert box[3] - box[1] > 200
        for row in ('idle', 'walk', 'attack_side', 'portal_open'):
            n = next(n for r, n, _ in o.ROWS if r == row)
            for i in range(n):
                p = o.pose(row, i, n)
                for side in (-1, 1):
                    a, b, w, _, l1, l2 = o.arm_geometry(p, yaw, side)
                    assert math.dist(a, b) == pytest.approx(l1)
                    assert math.dist(b, w) == pytest.approx(l2)
    for i in range(12):
        box = visible_bbox(o._render_frame('walk', i, 12))
        assert abs(box[3] - o.GROUND) <= 2


def test_opening_and_transition():
    assert o.pose('portal_open', 0, 9).opening == 0
    assert o.pose('portal_open', 8, 9) == o.pose('portal_idle', 0, 6)
    assert o.pose('portal_close', 0, 9) == o.pose('portal_idle', 0, 6)
    assert o.pose('portal_close', 8, 9).opening == 0
    windup_n = next(n for row, n, _ in o.ROWS if row == 'windup')
    attack_n = next(n for row, n, _ in o.ROWS if row == 'attack_side')
    for i in range(windup_n):
        assert o.pose('windup', i, windup_n) == o.pose('attack_side', i, attack_n)
    assert max(o.pose('attack_side', i, attack_n).opening for i in range(attack_n)) == 1
    closed = np.asarray(o.view_frame(o.Pose(), 0.))
    opened = np.asarray(o.view_frame(o.Pose(opening=1), 0.))
    # The area below the eyes is dark at rest. Light appears inside the cut.
    assert closed[108:125, 164:220, :3].max() < 100
    assert np.count_nonzero(opened[110:166, 158:226, 0] > 180) > 100
    for a in (closed, opened):
        assert np.array_equal(a[:, :, 0], a[:, :, 1])
        assert np.array_equal(a[:, :, 1], a[:, :, 2])


def test_all_frames_fit_and_death_finishes():
    for row, n, _ in o.ROWS:
        for i in range(n):
            im = o._render_frame(row, i, n)
            assert im.size == o.FRAME_SIZE
            b = visible_bbox(im)
            if b is None:
                assert row.startswith('death')
                continue
            assert min(b[0], b[1], im.width-b[2], im.height-b[3]) >= 3, (row,i,b)
    assert visible_bbox(o._render_frame('death_idle',0,1)) is None
    assert visible_bbox(o._render_frame('death',9,10)) is None


def test_runtime_parts_are_reusable():
    # Exercise the same draw recorder used by the publisher. Do not run the
    # global atlas optimizer in this target-specific test.
    rasters, indices, frames = [], {}, []
    parents = {}
    for i in range(4):
        with recorded_paint(paint=False) as record:
            im = o._render_frame('walk', i, 4)
        ops = record.ops_for(im)
        assert ops and all(isinstance(op, PaintedPart) for op in ops)
        parents.update((op.name, op.parent) for op in ops if op.bound)
        assert len(parents) == 10 and parents['aperture'] == 'head'
        draws = []
        for op in ops:
            key = (op.sprite.size, op.sprite.tobytes(), op.pivot)
            if key not in indices:
                indices[key] = len(rasters)
                rasters.append(PartRaster(op.name, op.sprite, op.pivot))
            draws.append(PartDraw(indices[key], (op.world[0]-o.CX, op.world[1]-o.GROUND),
                                  math.radians(op.degrees), (op.scale_x, op.scale_y),
                                  track=op.name, opacity=op.opacity))
        frames.append(draws)
    book = PartFlipbook(o.TARGET_NAME, o.FRAME_SIZE, (o.CX, o.GROUND), rasters,
                        {'walk': (.09, frames)}, track_parents=parents)
    for track in ('arm_+1_upper', 'arm_+1_lower'):
        draws = [d for frame in frames for d in frame if d.track == track]
        assert len(draws) == 4
        assert len({d.part for d in draws}) == 1
        assert len({(d.rotation, d.at) for d in draws}) > 1
    for i in range(4):
        actual = o._render_frame('walk', i, 4)
        replay = book.recompose('walk', i)
        wrong, blob = replay_measure(actual, replay, **CONTINUOUS_REPLAY_TOLERANCE)
        assert wrong <= CONTINUOUS_REPLAY_PARITY
        assert blob <= CONTINUOUS_REPLAY_BLOB


@pytest.mark.parametrize('row', ['death', 'death~mirrored'])
def test_collapsed_parts_replay(row):
    # A severe squash must filter the local rasters before reduction.
    # Check every frame, not only the middle-frame publication sample.
    n = next(n for name, n, _ in o.ROWS if name == row)
    for i in range(n):
        with recorded_paint(paint=False) as record:
            frame = o._render_frame(row, i, n)
        rasters, draws, parents = [], [], {}
        for op in record.ops_for(frame):
            assert isinstance(op, PaintedPart)
            if op.bound:
                parents[op.name] = op.parent
            draws.append(PartDraw(len(rasters), op.world,
                                  math.radians(op.degrees), (op.scale_x, op.scale_y),
                                  track=op.name, opacity=op.opacity))
            rasters.append(PartRaster(op.name, op.sprite, op.pivot))
        book = PartFlipbook(o.TARGET_NAME, o.FRAME_SIZE, (0., 0.), rasters,
                            {row: (.095, [draws])}, track_parents=parents)
        painted = o._render_frame(row, i, n)
        wrong, blob = replay_measure(painted, book.recompose(row, 0),
                                     **CONTINUOUS_REPLAY_TOLERANCE)
        assert wrong <= CONTINUOUS_REPLAY_PARITY, (row, i, wrong)
        assert blob <= CONTINUOUS_REPLAY_BLOB, (row, i, blob)


@pytest.mark.parametrize('row', ['turnaround', 'turnaround~mirrored'])
def test_turn_tracks_follow_anatomical_arms(row):
    yaws = o.TURN_YAWS[::-1] if row in o.MIRROR_OF else o.TURN_YAWS
    for index, yaw in enumerate(yaws):
        with recorded_paint(paint=False) as record:
            frame = o._render_frame(row, index, len(yaws))
        ops = {op.name: op for op in record.ops_for(frame)}
        for side in (-1, 1):
            prefix = f'arm_{side:+d}'
            joints = o.arm_geometry(o.Pose(), yaw, side)[:3]
            parent = 'torso'
            for endpoint, joint in zip(('upper', 'lower', 'hand'), joints):
                op = ops[f'{prefix}_{endpoint}']
                assert op.bound and op.parent == parent
                assert op.world == pytest.approx(joint, abs=.2)
                parent = op.name
