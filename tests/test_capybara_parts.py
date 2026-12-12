"""Check the capybara's rodent lineage, stance and publication."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import capybara as c, giant_rat, plague_rat
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters import _quadruped_contours as Q


def test_lineage_and_contract():
    assert c.limb_segment is giant_rat.limb_segment is plague_rat.limb_segment
    assert c.articulated is Q.articulated
    assert {row for row, _, _ in K.ENEMY_ROWS if row != 'windup'} <= {row for row, _, _ in c.ROWS}
    assert c.ACTOR_METADATA['body']['traits'] == ['rodent','capybara','charge','headbutt']
    cues = [i for i in range(c.HEADBUTT_FRAMES) if c.pose('attack_side',i,c.HEADBUTT_FRAMES).impact]
    contact = [i for i, frame in enumerate(c.headbutt_hitbox()['frames']) if frame['poly']]
    assert cues == contact == list(c.HEADBUTT_CONTACT)


@pytest.mark.parametrize('row,count,_duration', c.ROWS)
def test_leg_geometry(row,count,_duration):
    for i in range(count):
        p=c.pose(row,i,count)
        for spec in c.limb_specs('side'):
            hip,knee,ankle,foot,angle,target=c.leg_geometry(p,spec)
            assert math.dist(hip,knee) == pytest.approx(c.leg_lengths(spec,'side')[0])
            assert math.dist(knee,ankle) == pytest.approx(c.leg_lengths(spec,'side')[1])
            assert foot == pytest.approx(target)


def test_walk_support():
    for i in range(128):
        p=c.pose('walk',i,128)
        supports=0
        for spec in c.limb_specs('side'):
            name,_,rest_x,depth,fore,near=spec
            _,_,_,foot,_,_=c.leg_geometry(p,spec)
            dx,lift=c.WALK.foot_offset(p.phase,c.PHASES[name])
            assert foot == pytest.approx((p.root[0]+rest_x+dx,c.GROUND-6+depth-lift))
            supports+=lift<1e-8
        assert supports>=2


def test_turnaround_geometry():
    p=c.Pose(root=(c.turn_center(),c.ROOT[1]))
    for view in ('quarter','front'):
        for spec in c.limb_specs(view):
            hip,knee,ankle,foot,_,target=c.leg_geometry(p,spec,view)
            assert math.dist(hip,knee) == pytest.approx(c.leg_lengths(spec,view)[0])
            assert math.dist(knee,ankle) == pytest.approx(c.leg_lengths(spec,view)[1])
            assert foot == pytest.approx(target)


def test_frame_bounds():
    for row,n,_ in c.ROWS:
        for i in range(n):
            image=c.render_frame(row,i,n)
            box=visible_bbox(image)
            if box is None:
                assert row=='death' and i==n-1
            else:
                assert min(box[0],box[1],image.width-box[2],image.height-box[3])>=3,(row,i,box)


def test_publication(tmp_path):
    c.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'capybara_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in c.ROWS}
    assert book.feet[0]==pytest.approx(c.turn_center())
    assert book.track_parents['jaw']=='head'
    assert book.track_parents['near_ear']=='head'
    for row in c.TWEENS:
        frames=book.clips[row][1]
        n=len(frames)
        for i in range(n if row in c.LOOPS else n-1):
            if row=='death' and i==n-2:
                continue
            a,b=frames[i],frames[(i+1)%n]
            for u in (.25,.5,.75):
                draws=blend_draws(a,b,u,book.track_parents)
                tracks={d.track:d for d in draws}
                for name,_,_,_,fore,_ in c.limb_specs('side'):
                    for parent,child,length in [('upper','lower',c.LENGTHS[fore][0]),
                                                ('lower','wrist',c.LENGTHS[fore][1])]:
                        assert math.dist(tracks[name+'_'+parent].at,tracks[name+'_'+child].at)==pytest.approx(length,abs=.6)
                for flip in (False,True):
                    canvas=Image.new('RGBA',book.frame_size)
                    book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                    box=visible_bbox(canvas)
                    if box:
                        assert min(box[0],box[1],canvas.width-box[2],canvas.height-box[3])>=2,(row,i,u,flip,box)
