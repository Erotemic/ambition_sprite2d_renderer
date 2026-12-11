"""Check shared crocodilian articulation and species-specific motion."""
from __future__ import annotations

import math

from PIL import Image
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_hierarchy import blend_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import _crocodilian_family as F
from ambition_sprite2d_renderer.targets.characters import saltwater_crocodile, black_caiman, gharial

SPECIES=(saltwater_crocodile,black_caiman,gharial)


def test_species_profiles():
    a,b,g=(m.ART.s for m in SPECIES)
    assert a.walk_raise>b.walk_raise>g.walk_raise
    assert g.snout/g.head>a.snout/a.head>b.snout/b.head
    assert b.nose_width>a.nose_width>g.nose_width
    assert g.tooth_count>a.tooth_count>b.tooth_count
    assert a.gait.stride>b.gait.stride>g.gait.stride
    assert a.gape>b.gape>g.gape
    for m in SPECIES:
        tips=[m.ART.swim_tail_geometry(m.pose('swim',i,48))[-1] for i in range(48)]
        assert max(t[2] for t in tips)-min(t[2] for t in tips)>20
        assert max(t[1] for t in tips)-min(t[1] for t in tips)<3
        assert m.ACTOR_METADATA['actor']['character_id']==m.TARGET_NAME
        assert m.ACTOR_METADATA['body']['body_plan']=='Quadruped'
        count = next(n for row, n, _ in m.ROWS if row == 'attack_side')
        bite = m.ART.s.bite_frame
        assert m.pose('attack_side', bite, count).snap
        assert m.pose('attack_side', bite, count).gape == 0.
        assert m.pose('attack_side', bite - 1, count).gape > .5
        samples = m.ART.bite_hitbox()['frames']
        assert [i for i, sample in enumerate(samples) if sample['poly']] == [bite, bite + 1]


@pytest.mark.parametrize('m',SPECIES,ids=lambda m:m.TARGET_NAME)
def test_geometry(m):
    art=m.ART
    for row,count,_ in m.ROWS:
        # Dense samples of cyclic motion and the original discrete attack.
        n=96 if row in F.LOOPS else count
        for i in range(n):
            p=art.pose(row,i,n)
            views=('side','quarter','front') if row=='turnaround' else ('side',)
            for view in views:
                for fore in (False,True):
                    for near in (False,True):
                        root,knee,ankle,foot,lengths,goal=art.leg_geometry(p,fore,near,view)
                        assert math.dist(root,knee)==pytest.approx(lengths[0])
                        assert math.dist(knee,ankle)==pytest.approx(lengths[1])
                        assert foot==pytest.approx(goal)
                points,length=art.tail_geometry(p,view)
                assert len(points)==F.TAIL_N+1
                chain=art.swim_tail_geometry(p) if view=='side' and p.swim else points
                for a,b in zip(chain,chain[1:]):
                    assert math.dist(a,b)==pytest.approx(length)
                if view=='side' and not p.swim:
                    for j,point in enumerate(points):
                        radius=.45+art.s.tail_base*(1-j/F.TAIL_N)**1.45
                        assert point[1]+radius<=F.GROUND+1e-6
            upper,lower=art.jaw_angles(p)
            assert lower-upper==pytest.approx(p.gape*art.s.gape)


@pytest.mark.parametrize('m',SPECIES,ids=lambda m:m.TARGET_NAME)
def test_all_frames_fit(m):
    for row,count,_ in m.ROWS:
        for i in range(count):
            image=m.render_frame(row,i,count)
            box=visible_bbox(image)
            if row=='death' and i==count-1:
                assert box is None
            else:
                assert box is not None
                assert 0<box[0]<box[2]<image.width
                assert 0<box[1]<box[3]<image.height
                if row!='swim':
                    assert box[3]<=F.GROUND+2


@pytest.mark.parametrize('m',SPECIES,ids=lambda m:m.TARGET_NAME)
def test_published_parts(m,tmp_path):
    m.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/f'{m.TARGET_NAME}_parts.ron')
    assert book.realize=='parts'
    assert not book.baked_clips
    assert set(book.clips)=={name for name,_,_ in m.ROWS}
    assert book.feet[0]==pytest.approx(F.CENTER)
    for row in m.TWEENS:
        frames=book.clips[row][1]
        count=len(frames)
        for i in range(count if row in F.LOOPS else count-1):
            if row=='death' and i==count-2:
                continue
            for u in (.25,.5,.75):
                draws=blend_draws(frames[i],frames[(i+1)%count],u,book.track_parents)
                tracks={d.track:d for d in draws}
                for side in ('near','far'):
                    for leg,lengths in [('fore',m.ART.s.fore_lengths),('hind',m.ART.s.hind_lengths)]:
                        name=side+'_'+leg
                        for a,b,length in [('upper','lower',lengths[0]),('lower','foot',lengths[1])]:
                            assert math.dist(tracks[name+'_'+a].at,tracks[name+'_'+b].at)==pytest.approx(length,abs=.55)
                for flip in (False,True):
                    canvas=Image.new('RGBA',book.frame_size)
                    book.draw_frame(canvas,row,i,book.feet,flip=flip,draws=draws)
                    box=visible_bbox(canvas)
                    assert box is not None
                    assert 0<box[0]<box[2]<canvas.width
                    assert 0<box[1]<box[3]<canvas.height
