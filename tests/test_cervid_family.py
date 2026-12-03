"""Cervid antler topology, articulation and part publication."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.targets.characters import _antelope_family as base
from ambition_sprite2d_renderer.targets.characters import _cervid_family as family
from ambition_sprite2d_renderer.targets.characters import white_tailed_deer, elk, moose, reindeer
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox

VARIANTS = (white_tailed_deer, elk, moose, reindeer)


def test_antler_topology():
    for rack in family.RACKS.values():
        assert rack.beam[0] == (0, 0, 0)
        assert len(rack.beam) == len(rack.radii)
        assert all(radius > 0 for radius in rack.radii)
        attached = set(rack.beam)
        for tine in rack.tines:
            assert tine[0] in attached
            attached.update(tine)
        for x,y,z in attached | set(rack.palm):
            l = base.project(x,y,z,90)
            r = base.project(x,y,-z,90)
            assert l[0] == pytest.approx(-r[0])
            assert l[1] == pytest.approx(r[1])
    assert family.MOOSE_RACK.palm and not family.MOOSE_RACK.tines
    assert not family.DEER_RACK.palm


@pytest.mark.parametrize('module', VARIANTS, ids=lambda m: m.TARGET_NAME)
def test_species_geometry(module):
    art = module.ART
    assert isinstance(art, base.AntelopeArt)
    assert module.ACTOR_METADATA['actions']['default_preset'] == 'peaceful'
    for row,n,_ in module.ROWS:
        for i in range(n):
            pose=art.pose(row,i,n)
            for name in ('far_hind','far_fore','near_hind','near_fore'):
                pts,goal,lengths,z,angle=art.leg_geometry(row,i,n,pose,name)
                assert math.dist(pts[0],pts[1]) == pytest.approx(lengths[0])
                assert math.dist(pts[1],pts[2]) == pytest.approx(lengths[1])
                assert pts[-1] == pytest.approx(goal)
            frame=module._render_frame(row,i,n)
            box=visible_bbox(frame)
            assert box and min(box[0],box[1],frame.width-box[2],frame.height-box[3])>=2,(row,i,box)
    turns=[module._render_frame('turnaround',i,5) for i in range(5)]
    assert len({im.tobytes() for im in turns}) == 5
    assert turns[0].tobytes() == base.reflect(art,turns[4]).tobytes()
    assert turns[1].tobytes() == base.reflect(art,turns[3]).tobytes()


@pytest.mark.parametrize('module', VARIANTS, ids=lambda m: m.TARGET_NAME)
def test_species_publication(module,tmp_path):
    module.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path / (module.TARGET_NAME+'_parts.ron'))
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in module.ROWS}
    assert book.track_parents['horn_near'] == 'head'
    assert book.track_parents['horn_far'] == 'head'
    assert 'notice_mark' not in book.track_parents
    for row in base.TWEENS:
        n=len(book.clips[row][1])
        for i in range(n if row in base.LOOPS else n-1):
            draws=tween_draws(book,row,i,.5)
            for flip in (False,True):
                im=Image.new('RGBA',book.frame_size)
                book.draw_frame(im,row,i,book.feet,flip=flip,draws=draws)
                box=visible_bbox(im)
                assert box and min(box[0],box[1],im.width-box[2],im.height-box[3])>=2,(row,i,flip,box)
