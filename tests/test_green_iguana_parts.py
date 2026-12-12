"""Check iguana contact geometry, tail length, and part publication."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import green_iguana as m
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def test_clip_contract():
    assert ('attack_side', m.WHIP_FRAMES, 75) in m.ROWS
    assert [i for i, frame in enumerate(m.whip_hitbox()['frames']) if frame] == list(m.WHIP_CONTACT)
    assert m.ROWS[-1][0] == 'turnaround'
    assert m.ACTOR_METADATA['actor']['character_id'] == 'green_iguana'
    assert m.ACTOR_METADATA['body']['body_plan'] == 'Quadruped'


@pytest.mark.parametrize('row,count,duration', m.ROWS[:-1])
def test_geometry(row,count,duration):
    for i in range(96):
        p=m.pose(row,i,96)
        for front in (False,True):
            for near in (False,True):
                root,joint,foot,_,lengths,goal=m.leg_geometry(p,front,near,'side')
                assert math.dist(root,joint) == pytest.approx(lengths[0])
                assert math.dist(joint,foot) == pytest.approx(lengths[1])
                assert foot == pytest.approx(goal)
        points=m.tail_geometry(p,'side')
        assert len(points)==m.TAIL_N+1
        for a,b in zip(points,points[1:]):
            assert math.dist(a,b)==pytest.approx(m.TAIL_SEG)


def test_all_frames_fit():
    for row,count,_ in m.ROWS:
        for i in range(count):
            image=m.render_frame(row,i,count)
            box=visible_bbox(image)
            if row=='death' and i==count-1:
                assert box is None
            else:
                assert box is not None
                assert 0 < box[0] < box[2] < image.width
                assert 0 < box[1] < box[3] < image.height


def test_cold_turnaround_records_torso_and_head():
    m.turn_center.cache_clear()
    with recorded_paint(paint=False) as record:
        frame = m.render_frame('turnaround', 0, 5)
    assert frame.getbbox() is None
    assert {'torso', 'head'} <= {part.name for part in record.ops_for(frame)}


def test_published_parts(tmp_path):
    m.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'green_iguana_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={name for name,_,_ in m.ROWS}
    assert book.feet[0]==pytest.approx(m.turn_center())
    for row in m.TWEENS:
        frames=book.clips[row][1]
        count=len(frames)
        for i in range(count if row in K.LOOPS else count-1):
            if row=='death' and i==count-2:
                continue
            for u in (.25,.5,.75):
                draws=blend_draws(frames[i],frames[(i+1)%count],u,book.track_parents)
                tracks={d.track:d for d in draws}
                for side in ('near','far'):
                    for leg,lengths in [('fore',(32.,31.)),('hind',(34.,30.))]:
                        name=side+'_'+leg
                        for a,b,length in [('upper','lower',lengths[0]),('lower','foot',lengths[1])]:
                            assert math.dist(tracks[name+'_'+a].at,tracks[name+'_'+b].at)==pytest.approx(length,abs=.5)
                for flip in (False,True):
                    canvas=Image.new('RGBA',book.frame_size)
                    book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                    box=visible_bbox(canvas)
                    assert box is not None
                    assert 0 < box[0] < box[2] < canvas.width
                    assert 0 < box[1] < box[3] < canvas.height
