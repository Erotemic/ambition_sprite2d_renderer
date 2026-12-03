"""Species geometry, special locomotion, and part-based runtime replay."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import red_fox, badger, skunk, river_otter
from ambition_sprite2d_renderer.targets.characters._small_mammals import SmallMammalArt

VARIANTS=(red_fox,badger,skunk,river_otter)


@pytest.mark.parametrize('m',VARIANTS,ids=lambda m:m.TARGET_NAME)
def test_geometry(m):
    a=m.ART
    assert isinstance(a,SmallMammalArt)
    assert a.ACTOR_METADATA['actions']['default_preset']=='peaceful'
    for row,n,_ in a.BASE_ROWS:
        for i in range(n):
            p=a.pose(row,i,n)
            for leg in a.legs():
                g=a.leg_pose(p,leg,0.)
                assert math.dist(g.root,g.knee)==pytest.approx(leg.lengths[0])
                assert math.dist(g.knee,g.ankle)==pytest.approx(leg.lengths[1])
                assert math.dist(g.foot,g.target)<.2,(row,i,leg.name)
            pts=a.tail_points(p)
            for x,y,length in zip(pts,pts[1:],a.TAIL_LENGTHS):
                assert math.dist(x,y)==pytest.approx(length)


def test_specialized_motion():
    a=red_fox.ART
    for l in a.legs():
        assert a.leg_pose(a.pose('pounce',7,14),l,0.).target[1]<a.leg_pose(a.pose('idle',0,12),l,0.).target[1]-12
    a=badger.ART
    p=a.pose('dig',5,20)
    fore=[l for l in a.legs() if l.kind=='fore']
    assert abs((a.leg_pose(p,fore[0],0.).target[1]-.19*fore[0].z)-(a.leg_pose(p,fore[1],0.).target[1]-.19*fore[1].z))>2
    a=river_otter.ART
    for l in a.legs():
        xs=[a.leg_pose(a.pose('swim',i,24),l,0.).target[0] for i in range(24)]
        assert (max(xs)-min(xs)>15)==(l.kind=='hind')
    a=skunk.ART
    p=a.pose('threat',8,18)
    assert p.tail>25
    assert a.tail_points(p)[-1]!=a.tail_points(a.pose('idle',0,12))[-1]


@pytest.mark.parametrize('m',VARIANTS,ids=lambda m:m.TARGET_NAME)
def test_publication(m,tmp_path):
    m.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/f'{m.TARGET_NAME}_parts.ron')
    assert fb.realize=='parts' and not fb.baked_clips
    assert set(fb.clips)=={row for row,_,_ in m.ROWS}
    assert fb.track_parents['tail']=='torso'
    assert not any('alarm' in k or 'notice_mark' in k for k in fb.track_parents)
    for row,n,ms in m.ROWS:
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            frames=[fb.recompose(row,i)]
            if row in fb.tweens and i%2==0 and i+1<n:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                frames.append(im)
            for im in frames:
                box=visible_bbox(im)
                if box:
                    assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=1,(row,i,box)
                else:
                    assert row.startswith('death')
