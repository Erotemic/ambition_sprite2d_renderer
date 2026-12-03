"""Geometry and actual published-part tests for the Bosch-inspired target."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import squelch as b


def test_anatomy_and_fixed_contacts():
    for row,n,_ in b.BASE_ROWS:
        for i in range(n):
            p=b.pose(row,i,n)
            for side in (-1,1):
                a,d=b.ear_geometry(p,side)
                assert math.dist(a,d)==pytest.approx(67.)
                for fore in (False,True):
                    a,m,d,g=b.limb_geometry(p,side,fore)
                    lengths=b.ARM_LENGTHS if fore else b.LEG_LENGTHS
                    assert math.dist(a,m)==pytest.approx(lengths[0])
                    assert math.dist(m,d)==pytest.approx(lengths[1])
                    assert d==pytest.approx(g)


def test_walk_foot_stance_and_direction():
    for i in range(100):
        p=b.Pose(cycle=i/100,stride=1.)
        supported=0
        for side in (-1,1):
            x,lift=b.GAIT.foot_offset(p.cycle,0 if side>0 else .5)
            d=b.limb_geometry(p,side,False)[2]
            assert d[1]==pytest.approx(b.GROUND-4-lift)
            assert d[2]==pytest.approx(4+x)
            if lift==0.:
                supported+=1
                phase=b.GAIT.phase_at(p.cycle,0 if side>0 else .5)
                if .01<phase<b.GAIT.stance-.02:
                    next_d=b.limb_geometry(b.Pose(cycle=(i+1)/100,stride=1.),side,False)[2]
                    assert next_d[2]<d[2]
                    assert next_d[1]==pytest.approx(d[1])
        assert supported>=1


def test_attack_clock_and_notice():
    assert b.MOVE_MS==37*25
    for i in range(14):
        assert b.pose('windup',i,14)==b.pose('attack_side',i,37)
    for ms in range(b.WINDUP_MS,b.WINDUP_MS+b.ACTIVE_MS,25):
        assert b.attack_pose(ms).strike==1.
    assert b.attack_pose(b.MOVE_MS).strike==0.
    assert b.pose('notice',4,10).alert>0.9


def test_blink_and_ear_follow_through():
    # Both closing and opening have an intermediate expression.
    assert [b.pose('idle', i, 16).blink for i in range(8, 13)] == [0., .5, 1., .5, 0.]
    for side in (-1, 1):
        root, tip = b.ear_geometry(b.Pose(), side)
        other_root, other_tip = b.ear_geometry(b.Pose(follow=.8), side)
        assert root == other_root
        assert math.dist(root, other_tip) == pytest.approx(math.dist(root, tip))
        assert math.dist(tip, other_tip) > 3.
        # Looping walks must not reset the ears at the cycle seam.
        assert b.ear_geometry(b.Pose(cycle=0., stride=1.), side)[1] == pytest.approx(
            b.ear_geometry(b.Pose(cycle=1., stride=1.), side)[1])
    assert abs(b.attack_pose(b.WINDUP_MS).follow) < 1e-8
    assert abs(b.attack_pose(b.WINDUP_MS+b.ACTIVE_MS).follow) < 1e-8
    assert abs(b.attack_pose(b.MOVE_MS).follow) < 1e-8


def test_four_teeth_match_asymmetric_jaw():
    # Work in the head's local coordinates. The reference has two upper
    # fangs and two staggered lower fangs, not a row of identical teeth.
    def geometry(gape, sign=1):
        mh = 8.5 + 6.5*gape
        return b.mouth_teeth(1.5, .85+mh, 8.4+gape, mh, sign)
    small, large = geometry(.125), geometry(1.)
    assert len(small) == len(large) == 4
    for i, (a, d) in enumerate(zip(small, large)):
        # Upper teeth are fixed to the upper lip, lower teeth follow
        # the changing jaw. Tooth length and shape remain constant.
        if i < 2:
            assert d[0][1] == pytest.approx(a[0][1])
        else:
            assert d[0][1] > a[0][1]
        assert math.dist(a[0], a[3]) == pytest.approx(math.dist(d[0], d[3]))
        assert (d[3][1] > d[0][1]) == (i < 2)
    assert large[0][3][1] - large[0][0][1] > large[1][3][1] - large[1][0][1]
    assert large[2][0][1] > large[3][0][1]
    assert abs(large[2][0][0]-1.5) < abs(large[3][0][0]-1.5)
    # The head raster mirrors at negative yaw. Dental asymmetry is
    # compensated in local coordinates, so it does not swap at zero yaw.
    reflected = geometry(1., -1)
    for right, left in zip(large, reflected):
        for (x,y), (lx,ly) in zip(right, left):
            assert lx == pytest.approx(3.-x)
            assert ly == pytest.approx(y)


def test_published_parts(tmp_path):
    b.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/(b.TARGET_NAME+'_parts.ron'))
    assert book.realize=='parts'
    assert set(book.clips)=={r for r,_,_ in b.ROWS}
    assert not book.baked_clips
    assert book.track_parents['ear_left']=='head'
    assert book.track_parents['ear_right']=='head'
    assert book.track_parents['left_arm_digits']=='left_arm_lower'
    for row,n,ms in b.ROWS:
        base=b.MIRROR_OF.get(row,row)
        assert book.clips[row][0]==pytest.approx(ms/1000)
        for i in range(n):
            frame=book.recompose(row,i)
            box=visible_bbox(frame)
            if base=='death_idle' or (base=='death' and i==n-1):
                assert box is None
                continue
            assert box and min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=2,(row,i,box)
            if row in book.tweens:
                frame=Image.new('RGBA',book.frame_size)
                draws=tween_draws(book,row,i,.5)
                book.draw_frame(frame,row,i,book.feet,draws=draws)
                box=visible_bbox(frame)
                assert box and min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=2,(row,i,box,'midpoint')
                tracks={d.track for d in draws}
                assert 'ear_left' in tracks and 'ear_right' in tracks
                assert not any('alarm' in name or 'notice' in name for name in tracks)
