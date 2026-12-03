"""The Industrial Age coin thrower keeps its action and attachment contract."""
import math

import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import robber_baron as m
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def parts(row,i,n):
    with recorded_paint(paint=False) as record:
        im=m._render_frame(row,i,n)
    return {op.name:op for op in record.ops_for(im)}


def test_legacy_rows_and_coin_release():
    assert m.ROWS[:len(K.ENEMY_ROWS)]==K.ENEMY_ROWS
    windup=parts('windup',1,4)
    assert windup['held_coin'].parent=='near_hand'
    assert windup['near_hand'].parent=='near_lower'
    assert windup['money_sack'].parent=='far_hand'
    assert windup['top_hat'].parent=='head'
    assert 'held_coin' in parts('attack_side',0,6)
    assert 'held_coin' not in parts('attack_side',3,6)
    assert parts('hit',1,3)['top_hat'].parent is None
    assert parts('death',3,6)['money_sack'].parent is None
    assert 'notice_mark' not in parts('notice',1,4)


def test_bounds_and_turnaround():
    for row,n,_ in m.ROWS:
        for i in range(n):
            im=m._render_frame(row,i,n)
            b=visible_bbox(im)
            if row=='death' and i==n-1:
                assert b is None
            else:
                assert b is not None,(row,i)
                assert min(b[0],b[1],im.width-b[2],im.height-b[3])>=1,(row,i,b)
    turns=[m._render_frame('turnaround',i,5) for i in range(5)]
    assert len({im.tobytes() for im in turns})==5


def test_publication(tmp_path):
    m.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'robber_baron_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in m.ROWS}
    for row in m.TWEENS:
        frames=book.clips[row][1]
        for i in range(len(frames) if row in K.LOOPS else len(frames)-1):
            draws=tween_draws(book,row,i,.5)
            im=Image.new('RGBA',book.frame_size)
            book.draw_frame(im,row,i,book.feet,draws=draws)
            b=visible_bbox(im)
            if b is not None:
                assert min(b[0],b[1],im.width-b[2],im.height-b[3])>=1,(row,i,b)


def test_knees_bend_forward_and_feet_reach_targets():
    for row,n,_ in m.ROWS:
        for i in range(n):
            view = ('front' if i==2 else 'quarter' if i in (1,3) else 'side') if row=='turnaround' else 'side'
            p = m.pose('idle',0,6) if row=='turnaround' else m.pose(row,i,n)
            p = m.fit_stance(p,row,view)
            for near in (False,True):
                hip,goal,_ = m.leg_targets(p,row,view,near)
                knee,ankle = m.leg_joints(hip,goal,view,near)
                dx,dy = m.sub(ankle,hip)
                kx,ky = m.sub(knee,hip)
                # Negative cross product means forward on a downward chain.
                cross = dx*ky-dy*kx
                assert cross * (-1 if view=='front' and not near else 1) < 0
                assert math.dist(hip,knee) == pytest.approx(m.LEG_LENGTHS[0])
                assert math.dist(knee,ankle) == pytest.approx(m.LEG_LENGTHS[1])
                if not p.collapse:
                    assert ankle == pytest.approx(goal,abs=1e-6)
