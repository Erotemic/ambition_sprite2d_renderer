"""Check the scarab's anatomy, original actions and part publication."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K, scarab_beetle as s
from ambition_sprite2d_renderer.targets.characters._hermit_crab_lineage import chitin_section


def test_original_actions_and_lineage():
    assert s.ROWS[:-1] == K.ENEMY_ROWS
    assert s.chitin_section is chitin_section
    assert s.pose('attack_side', 3, 6).ball_shift > s.pose('attack_side', 0, 6).ball_shift
    assert s.pose('hit', 1, 3).spread == pytest.approx(1.)
    assert not s.pose('turnaround', 0, 5).push_ball


@pytest.mark.parametrize('row,n',[(row,n) for row,n,_ in s.ROWS])
def test_spatial_leg_lengths_and_frame_bounds(row,n):
    for i in range(n):
        p=s.pose(row,i,n)
        for side in (-1,1):
            for pair,lengths in enumerate(s.LEG_LENGTHS):
                chain=s.leg_chain(p,side,pair)
                assert [math.dist(a,b) for a,b in zip(chain,chain[1:])] == pytest.approx(lengths)
                assert chain[-1] == pytest.approx(s.foot_goal(p,side,pair))
        frame=s._render_frame(row,i,n)
        box=visible_bbox(frame)
        if box:
            assert min(box[0],box[1],frame.width-box[2],frame.height-box[3]) >= 3,(row,i,box)
        else:
            assert row=='death' and i==n-1


def test_tripod_gait_and_ball_lineage():
    for i in range(60):
        p=s.Pose(gait=i/60,stride=1.,push_ball=False)
        count=sum(s.foot_goal(p,side,j)[1]==s.GROUND-4 for side in (-1,1) for j in range(3))
        assert count>=3
    with recorded_paint(paint=False) as rec:
        frame=s._render_frame('walk',1,8)
    parents={op.name:op.parent for op in rec.ops_for(frame)}
    assert parents['ball_texture']=='ball'
    assert parents['ball_lighting']=='ball'
    assert parents['ball'] is None
    for side in (-1,1):
        assert parents[f'elytron_{side:+d}']=='abdomen'
        assert parents[f'antenna_{side:+d}']=='head'
        for pair in range(3):
            name=f'leg_{side:+d}_{pair}'
            assert parents[name+'_femur']=='thorax'
            assert parents[name+'_tibia']==name+'_femur'
            assert parents[name+'_tarsus']==name+'_tibia'


def test_publication(tmp_path):
    s.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'scarab_beetle_parts.ron')
    assert set(book.clips)=={r for r,_,_ in s.ROWS}
    assert not book.baked_clips
    for row,n,_ in s.ROWS:
        for i in range(n):
            for t in (0.,.25,.5,.75) if row in book.tweens else (0.,):
                frame=Image.new('RGBA',book.frame_size)
                book.draw_frame(frame,row,i,book.feet,draws=tween_draws(book,row,i,t))
                box=visible_bbox(frame)
                if box:
                    assert min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=3,(row,i,t,box)
                else:
                    assert row=='death' and i==n-1
