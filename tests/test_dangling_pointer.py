"""Authoring invariants for the pointer scorpion (no GPU or game needed)."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import dangling_pointer as s


def test_tail_rigid_lengths_and_stale_marker():
    for yaw in s.TURN_YAWS:
        for i in range(30):
            p = s.pose('attack_side',i,30)
            points,screen,tip = s.tail_geometry(p,yaw)
            for a,b,length in zip(points,points[1:],s.TAIL_LENGTHS):
                assert math.dist(a,b)==pytest.approx(length)
            assert math.dist(screen[-1],tip)==pytest.approx(s.POINTER_LENGTH)
            if s.WINDUP_MS <= i*50 < s.WINDUP_MS+s.ACTIVE_MS:
                assert p.strike == 1 and p.lock
                assert tip==pytest.approx(s.strike_point(yaw))
        for i in range(14):
            assert s.pose('windup',i,14)==s.pose('attack_side',i,30)
    right=s.strike_point(s.SIDE_YAW);left=s.strike_point(180-s.SIDE_YAW)
    assert right[0]+left[0]==pytest.approx(2*s.CX)
    assert right[1]==pytest.approx(left[1])


def test_leg_lengths_and_planted_motion():
    for yaw in (s.SIDE_YAW,180-s.SIDE_YAW,90.):
        for i in range(4):
            for side in (-1,1):
                for k in range(12):
                    p=s.pose('walk',k,12)
                    a,b,c=s.leg_geometry(i,side,p,yaw)
                    assert math.dist(a,b)==pytest.approx(18.)
                    assert math.dist(b,c)==pytest.approx(21.)
                    assert c[1]<=s.GROUND+1


def test_published_parts_and_death(tmp_path):
    s.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'dangling_pointer_parts.ron')
    assert fb.realize=='parts'
    assert len(fb.clips)==len(s.ROWS)
    assert fb.track_parents['pointer']=='tail_5'
    for row,n,ms in s.ROWS:
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            frame=fb.recompose(row,i)
            assert frame.size==s.FRAME_SIZE
            box=visible_bbox(frame)
            if box:
                assert box[0]>0 and box[1]>0 and box[2]<frame.width and box[3]<frame.height,(row,i,box)
            elif not row.startswith('death'):
                pytest.fail(f'Blank live frame: {row}:{i}')
        if row.startswith('death_idle'):
            assert all(visible_bbox(fb.recompose(row,i)) is None for i in range(n))
    # The dissolve is actually in the published animation, not just a
    # post-render preview. It has independent fragment tracks, no invalid
    # child-without-parent hierarchy, and a genuinely transparent endpoint.
    for suffix in ('','~mirrored'):
        row='death'+suffix; fs=fb.clips[row][1]
        assert any(d.track and d.track.startswith('fragment_') for d in fs[7])
        assert visible_bbox(fb.recompose(row,0)) is not None
        assert visible_bbox(fb.recompose(row,len(fs)-1)) is None
    for row in ('walk','walk~mirrored','run','run~mirrored'):
        for i in range(len(fb.clips[row][1])):
            im=Image.new('RGBA',fb.frame_size)
            fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
            box=visible_bbox(im)
            assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height
