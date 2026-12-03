"""Authoring invariants for the articulated linen mummy."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import mummy as m
from ambition_sprite2d_renderer.targets.characters._linen_parts import strip_chain


def test_walk_fixed_lengths_and_planted_feet():
    for side, gait, offset in ((1, m.WALK, 0.), (-1, m.DRAG, .5)):
        samples = []
        for k in range(128):
            p = m.Pose(cycle=k/128, walk=1.)
            (hip, knee, ankle), lift = m.leg_geometry(side, p)
            assert math.dist(hip, knee) == pytest.approx(m.LEGS[0])
            assert math.dist(knee, ankle) == pytest.approx(m.LEGS[1])
            # The contact target should be reachable, even in the shamble.
            assert ankle[2] == pytest.approx(m.GROUND - 8 - lift)
            assert lift == pytest.approx(gait.foot_offset(p.cycle, offset)[1])
            samples.append((knee, ankle))
        for k, (knee, ankle) in enumerate(samples):
            next_knee, next_ankle = samples[(k+1)%128]
            assert math.dist(knee, next_knee) < 3.
            u = (k/128 + offset) % 1.
            if .01 < u < gait.stance-.02:
                # Rearward relative to the moving body, in both facings.
                for yaw in (m.SIDE_YAW, 180-m.SIDE_YAW):
                    P = m.view_projection(yaw)
                    assert (P(*next_ankle)[0]-P(*ankle)[0])*math.cos(math.radians(yaw)) < 0
                assert next_ankle[2] == pytest.approx(ankle[2])
    assert m.DRAG.lift < m.WALK.lift


def test_attack_timeline_and_spatial_arms():
    peak = m.Pose(grab=1.)
    for i in range(33):
        p = m.pose('attack_side', i, 33)
        for side in (-1, 1):
            shoulder, elbow, wrist = m.arm_geometry(side, p)
            assert math.dist(shoulder, elbow) == pytest.approx(m.ARMS[0])
            assert math.dist(elbow, wrist) == pytest.approx(m.ARMS[1])
            if m.WINDUP_MS <= i*50 < m.WINDUP_MS+m.ACTIVE_MS:
                assert p.grab == 1.
                assert wrist == pytest.approx(m.arm_geometry(side, peak)[2])
        if i < 14:
            assert p == m.pose('windup', i, 14)
    assert 33*50 == m.MOVE_MS
    assert m.attack_pose(m.MOVE_MS).grab == 0.


def test_linen_socket_and_turn_continuity():
    lengths = m.HEAD_RIBBON
    points = strip_chain((2., 3.), lengths, [25., 62., 105., 141.])
    for a, b, length in zip(points, points[1:], lengths):
        assert math.dist(a,b) == pytest.approx(length)
    for seed in (0.,2.2):
        right = m.attached_ribbon((100.,100.),m.Pose(),89.,lengths,seed)
        left = m.attached_ribbon((100.,100.),m.Pose(),91.,lengths,seed)
        assert right[0] == left[0] == (100.,100.)
        assert max(math.dist(a,b) for a,b in zip(right,left)) < 2.


def test_published_runtime_parts_and_death(tmp_path):
    m.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path/'mummy_parts.ron')
    assert fb.realize == 'parts'
    assert len(fb.clips) == len(m.ROWS)
    assert fb.feet == (m.CX, m.GROUND)
    assert fb.track_parents['head_ribbon_0'] == 'head'
    assert fb.track_parents['wrist_ribbon_0'] == 'arm_-1_hand'
    for side in (-1,1):
        assert fb.track_parents[f'arm_{side:+d}_hand'] == f'arm_{side:+d}_lower'
        assert fb.track_parents[f'leg_{side:+d}_foot'] == f'leg_{side:+d}_lower'
    for row,n,ms in m.ROWS:
        dt, draws = fb.clips[row]
        assert dt == pytest.approx(ms/1000.)
        assert len(draws) == n
        base = m.MIRROR_OF.get(row,row)
        for i in range(n):
            frame = fb.recompose(row,i)
            assert frame.size == m.FRAME_SIZE
            box = visible_bbox(frame)
            if base == 'death_idle' or (base == 'death' and i == n-1):
                assert box is None
            else:
                assert box and box[0]>0 and box[1]>0 and box[2]<frame.width and box[3]<frame.height, (row,i,box)
            if row in fb.tweens:
                mid=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(mid,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                box=visible_bbox(mid)
                if box:
                    assert box[0]>0 and box[1]>0 and box[2]<mid.width and box[3]<mid.height, (row,i,box)
                else:
                    assert base == 'death' and i >= n-2
        if base == 'death':
            # A loose-linen-only phase precedes the transparent endpoint.
            assert any(d.track and d.track.startswith('loose_') for d in draws[-4])
            assert not any(d.track == 'torso' for d in draws[-4])
