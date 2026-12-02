"""Check horn topology, species poses and published antelope variants."""
from dataclasses import replace
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.characters import _antelope_family as family
from ambition_sprite2d_renderer.targets.characters import greater_kudu, oryx, impala, giant_sable
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox

VARIANTS = (greater_kudu, oryx, impala)


def test_horn_topologies():
    for profile in (family.KUDU, family.ORYX, family.IMPALA, family.SABLE):
        a=family.horn_points(profile,1,90)
        b=family.horn_points(profile,-1,90)
        for (x,y),(xx,yy) in zip(a,b):
            assert x == pytest.approx(-xx)
            assert y == pytest.approx(yy)
        assert all(math.dist(p,q)>0 for p,q in zip(a,a[1:]))
    # The oryx horn is straight in profile, not another backward arc.
    points=family.horn_points(family.ORYX,1,0)
    assert max(abs(x-points[-1][0]*i/40) for i,(x,y) in enumerate(points)) <= 2.51
    # Kudu horns cross their inclined axis repeatedly in the side view.
    points=family.horn_points(family.KUDU,1,0)
    offset=[x-points[-1][0]*i/40 for i,(x,y) in enumerate(points)]
    assert sum(a*b<0 for a,b in zip(offset,offset[1:]))>=3
    # The impala's tips flare outward again after the inward curve.
    points=family.horn_points(family.IMPALA,1,90)
    assert abs(points[-1][0]) > abs(points[35][0])
    # Horn topology can be changed without changing coat or limb anatomy.
    mixed=replace(family.IMPALA,horn_form='straight')
    assert mixed.coat_pattern==family.IMPALA.coat_pattern
    assert mixed.leg_lengths==family.IMPALA.leg_lengths
    assert family.horn_points(mixed,1,45)!=family.horn_points(family.IMPALA,1,45)


@pytest.mark.parametrize('module',VARIANTS,ids=lambda m:m.TARGET_NAME)
def test_species_geometry_and_authored_views(module):
    art=module.ART
    for row,n,_ in module.ROWS:
        for i in range(n):
            pose=art.pose(row,i,n)
            for name in ('far_hind','far_fore','near_hind','near_fore'):
                pts,goal,lengths,z,angle=art.leg_geometry(row,i,n,pose,name)
                assert math.dist(pts[0],pts[1])==pytest.approx(lengths[0])
                assert math.dist(pts[1],pts[2])==pytest.approx(lengths[1])
                assert pts[-1]==pytest.approx(goal)
                assert math.dist(pts[2],pts[3])==pytest.approx(math.hypot(2 if name.endswith('fore') else 4, art.b.cannon))
            frame=module._render_frame(row,i,n)
            box=visible_bbox(frame)
            assert box and min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=2,(row,i,box)
    turns=[module._render_frame('turnaround',i,5) for i in range(5)]
    assert len({im.tobytes() for im in turns})==5
    assert turns[0].tobytes()==family.reflect(art,turns[4]).tobytes()
    assert turns[1].tobytes()==family.reflect(art,turns[3]).tobytes()
    assert module.ACTOR_METADATA['actions']['default_preset']=='peaceful'


@pytest.mark.parametrize('module',VARIANTS,ids=lambda m:m.TARGET_NAME)
def test_species_runtime_publication(module,tmp_path):
    module.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path / (module.TARGET_NAME+'_parts.ron'))
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in module.ROWS}
    for row in family.TWEENS:
        n=len(book.clips[row][1])
        for i in range(n if row in family.LOOPS else n-1):
            draws=tween_draws(book,row,i,.5)
            for flip in (False,True):
                im=Image.new('RGBA',book.frame_size)
                book.draw_frame(im,row,i,book.feet,flip=flip,draws=draws)
                box=visible_bbox(im)
                assert box and min(box[0],box[1],im.width-box[2],im.height-box[3])>=2,(row,i,flip,box)
