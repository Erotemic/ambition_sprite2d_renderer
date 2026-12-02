"""Check the swan's neck and foot geometry and published parts."""
import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import black_swan as s
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


def test_clip_contract():
    assert s.ROWS[:len(K.ENEMY_ROWS)] == K.ENEMY_ROWS
    assert s.ACTOR_METADATA['actor']['character_id'] == 'black_swan'
    assert s.ACTOR_METADATA['body']['body_plan'] == 'Avian'
    assert s.ACTOR_METADATA['body']['locomotion_hint'] == 'Walk'


@pytest.mark.parametrize('row', s.TWEENS)
def test_geometry(row):
    for i in range(96):
        p=s.pose(row,i,96)
        points,lengths=s.neck_geometry(p,'side')
        for a,b,length in zip(points,points[1:],lengths):
            assert math.dist(a,b)==pytest.approx(length)
        for near in (False,True):
            hip,knee,foot,_=s.leg_geometry(p,near,'side')
            assert math.dist(hip,knee)==pytest.approx(s.UPPER)
            assert math.dist(knee,foot)==pytest.approx(s.LOWER)
            if row=='walk':
                dx,lift=s.WALK.foot_offset(p.walk,0. if near else .5)
                goal=(s.ROOT[0]+(4 if near else -12)+dx,
                      s.GROUND-6-(0 if near else 3)-lift)
                assert foot==pytest.approx(goal)


def test_all_frames_fit():
    for row,count,_ in s.ROWS:
        for i in range(count):
            im=s.render_frame(row,i,count)
            box=visible_bbox(im)
            if row=='death' and i==count-1:
                assert box is None
            else:
                assert box is not None
                assert 0<box[0]<box[2]<im.width
                assert 0<box[1]<box[3]<im.height


def test_published_parts(tmp_path):
    s.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'black_swan_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={name for name,_,_ in s.ROWS}
    assert book.feet[0]==pytest.approx(s.turn_center())
    for row in s.TWEENS:
        frames=book.clips[row][1]
        count=len(frames)
        for i in range(count if row in s.LOOPS else count-1):
            if row=='death' and i==count-2:
                continue
            for u in (.25,.5,.75):
                draws=blend_draws(frames[i],frames[(i+1)%count],u,book.track_parents)
                tracks={d.track:d for d in draws}
                for side in ('near','far'):
                    for a,b,l in [('thigh','shank',s.UPPER),('shank','foot',s.LOWER)]:
                        assert math.dist(tracks[side+'_'+a].at,tracks[side+'_'+b].at)==pytest.approx(l,abs=.5)
                for flip in (False,True):
                    canvas=Image.new('RGBA',book.frame_size)
                    book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                    box=visible_bbox(canvas)
                    assert box is not None
                    assert 0<box[0]<box[2]<canvas.width
                    assert 0<box[1]<box[3]<canvas.height
