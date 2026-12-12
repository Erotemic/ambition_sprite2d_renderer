"""The silk moth keeps its wing hinges, clip durations and part publication."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters import silk_moth as M


def test_clip_timing_and_turn():
    old = {row: n*ms for row, n, ms in K.ENEMY_ROWS}
    old['brain_windup'] = old.pop('windup')
    old['attack_side'] = M.RAM_FRAMES*65
    assert {row: n*ms for row, n, ms in M.BASE_ROWS if row != 'turnaround'} == old
    assert M.TURN_YAWS[0] == 180-M.SIDE_YAW
    assert M.TURN_YAWS[-1] == M.SIDE_YAW
    assert 90 in M.TURN_YAWS
    for row, n, _ in M.BASE_ROWS:
        if row in M.LOOPS:
            a, b = M.pose(row, 0, n), M.pose(row, n, n)
            for k in ('flap', 'sweep', 'flex', 'pitch', 'bob', 'antenna', 'tuck'):
                assert getattr(a,k) == pytest.approx(getattr(b,k))


def test_wing_hinge_and_sweep():
    for side in (-1,1):
        for flap in (-55, 0, 75):
            for flex in (-15,0,15):
                assert M.wing_point(0,0,side,flap,0,flex) == (0,0,0)
                for u,v in M.FORE + M.HIND:
                    a = M.wing_point(u,v,side,flap,0,flex)
                    # Sweep changes direction, not the radial distance. A
                    # different twist changes the chord, so use v=0 for
                    # the fixed span check below.
                    b = M.wing_point(u,0,side,flap,0,flex)
                    c = M.wing_point(u,0,side,flap,1,flex)
                    assert math.dist((0,0,0), b) == pytest.approx(math.dist((0,0,0), c))
                    opposite = M.wing_point(u,v,-side,flap,0,flex)
                    assert a == pytest.approx((opposite[0],-opposite[1],opposite[2]))


def test_part_publication(tmp_path):
    M.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path/'silk_moth_parts.ron')
    assert fb.realize == 'parts'
    assert set(fb.clips) == {r for r,_,_ in M.ROWS}
    for s in (-1,1):
        for w in ('hind','fore'):
            assert fb.track_parents[f'wing_{s:+d}_{w}'] == 'thorax'
        assert fb.track_parents[f'antenna_{s:+d}'] == 'head'
        for i in range(3):
            name = f'leg_{s:+d}_{i}'
            assert fb.track_parents[name+'_lower'] == name+'_upper'
    def check(im, row, i):
        box = visible_bbox(im)
        if box is None:
            assert M.MIRROR_OF.get(row,row)=='death'
        else:
            assert box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height, (row,i,box)
    for row,n,ms in M.ROWS:
        assert fb.clips[row][0] == pytest.approx(ms/1000.)
        for i in range(n):
            check(fb.recompose(row,i),row,i)
            if row in fb.tweens:
                image=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(image,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                check(image,row,i+.5)
