"""Check the authored flight rig and its published playback."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import packet_loss as s


def test_flight_rig_and_timing():
    for row,n,ms in s.BASE_ROWS:
        for i in range(n):
            p=s.pose(row,i,n)
            pts=s.abdomen_geometry(p)
            for a,b,L in zip(pts,pts[1:],s.LENGTHS):
                assert math.dist(a,b)==pytest.approx(L)
            if row=='windup':assert p==s.pose('attack_side',i,s.MOVE_MS//ms)
            if row=='brain_windup':assert p.load==1 and p.warning>=.7
            if row=='attack_side' and s.START_MS<=i*ms<s.START_MS+s.ACTIVE_MS:
                assert p.strike==1
            for yaw in (s.SIDE_YAW,90.,180-s.SIDE_YAW):
                f=s.body_transform(p,yaw)
                for side in (-1,1):
                    for pair in (0,1):
                        root,tip=s.wing_geometry(p,yaw,pair,side)
                        assert root==pytest.approx(f(*s.wing_socket(pair,side)))
                        assert math.dist(root,tip)>0
                    for j in range(3):
                        a,b,c=s.leg_geometry(p,yaw,j,side)
                        assert math.dist(a,b)==pytest.approx(8.)
                        assert math.dist(b,c)==pytest.approx(9.)
    assert s.START_MS+s.ACTIVE_MS+s.RECOVER_MS==14*50


def test_part_publication(tmp_path):
    s.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'packet_loss_parts.ron')
    assert fb.realize=='parts'
    assert len(fb.clips)==len(s.ROWS)
    for side in (-1,1):
        for pair in (0,1):
            assert fb.track_parents[f'wing_{pair}_{side:+d}']=='thorax'
    assert fb.track_parents['abdomen_5']=='abdomen_4'
    max_draws=0
    for row,n,ms in s.ROWS:
        duration,frames=fb.clips[row]
        assert len(frames)==n
        assert duration==pytest.approx(ms/1000.)
        for i in range(n):
            frame=fb.recompose(row,i)
            assert frame.size==s.FRAME_SIZE
            box=visible_bbox(frame)
            if box:
                assert box[0]>0 and box[1]>0 and box[2]<frame.width and box[3]<frame.height,(row,i,box)
            else:assert row.startswith('death'),(row,i)
            max_draws=max(max_draws,len(frames[i]))
            if s.MIRROR_OF.get(row,row) in s.LOOPS:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                box=visible_bbox(im)
                assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height
    assert max_draws<=32
    for suffix in ('','~mirrored'):
        row='death'+suffix; fs=fb.clips[row][1]
        assert visible_bbox(fb.recompose(row,0)) is not None
        assert any(d.track and d.track.startswith('fragment_') for d in fs[7])
        assert visible_bbox(fb.recompose(row,len(fs)-1)) is None
        assert visible_bbox(fb.recompose('death_idle'+suffix,0)) is None
