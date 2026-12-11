"""Guard shared heavy-quadruped contacts and runtime part contracts."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import diprotodon, hippo
from ambition_sprite2d_renderer.targets.characters import _heavy_quadruped as Q
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K


ARTS=[diprotodon.ART,hippo.ART]


@pytest.mark.parametrize('art',ARTS,ids=lambda a:a.TARGET_NAME)
def test_contact_geometry(art):
    for row,n,_ in art.BASE_ROWS:
        count=128 if row=='walk' else n
        for i in range(count):
            yaw=Q.SIDE_YAW if row!='turnaround' else min(Q.TURN_YAWS[i],180-Q.TURN_YAWS[i])
            p=art.pose(row,i,count)
            for leg in art.legs():
                g=art.leg_pose(p,leg,yaw)
                a,b=art.leg_lengths(leg,yaw)
                assert math.dist(g.root,g.knee)==pytest.approx(a)
                assert math.dist(g.knee,g.ankle)==pytest.approx(b)
                assert g.foot==pytest.approx(g.target,abs=.1)
    # A supporting foot moves back relative to the actor, at a fixed height.
    for leg in art.legs():
        phase=Q.PHASES[leg.kind,leg.side]
        times=[(u-phase)%1. for u in (.1,.2,.3,.4)]
        points=[art.leg_pose(Q.Pose(phase=t),leg,Q.SIDE_YAW).foot for t in times]
        assert all(a[0]>b[0] for a,b in zip(points,points[1:]))
        assert [p[1] for p in points]==pytest.approx([points[0][1]]*4)


@pytest.mark.parametrize('art',ARTS,ids=lambda a:a.TARGET_NAME)
def test_part_publication(art,tmp_path):
    art.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/(art.TARGET_NAME+'_parts.ron'))
    assert fb.realize=='parts'
    assert not fb.baked_clips
    assert fb.track_parents['head']=='torso'
    for leg in art.legs():
        name=leg.name
        assert fb.track_parents[name+'_upper']=='torso'
        assert fb.track_parents[name+'_lower']==name+'_upper'
        assert fb.track_parents[name+'_foot']==name+'_lower'
    if art is hippo.ART:
        assert fb.track_parents['jaw']=='head'
    assert set(fb.clips)=={row for row,_,_ in art.ROWS}
    old_durations={r:n*ms for r,n,ms in K.ENEMY_ROWS}
    for row,n,ms in art.ROWS:
        base=art.MIRROR_OF.get(row,row)
        if base in old_durations and (art is not hippo.ART or base != 'attack_side'):
            assert n*ms==old_durations[base]
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            images=[fb.recompose(row,i)]
            if row in fb.tweens:
                image=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(image,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                images.append(image)
            for image in images:
                box=visible_bbox(image)
                if box is None:
                    assert base=='death'
                else:
                    assert min(box[0],box[1],image.width-box[2],image.height-box[3])>=2,(row,i,box)
