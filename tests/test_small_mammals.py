"""Check the natural mammal contacts and published parts."""
import math
import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import squirrel, raccoon, beaver
from ambition_sprite2d_renderer.targets.characters._small_mammals import MammalPose

TARGETS=(squirrel,raccoon,beaver)

@pytest.mark.parametrize('m',TARGETS,ids=lambda m:m.TARGET_NAME)
def test_contacts(m):
    art=m.ART
    for row,n,_ in art.BASE_ROWS:
        for i in range(n):
            p=art.pose(row,i,n)
            for leg in art.legs():
                g=art.leg_pose(p,leg,0.)
                assert math.dist(g.root,g.knee)==pytest.approx(leg.lengths[0])
                assert math.dist(g.knee,g.ankle)==pytest.approx(leg.lengths[1])
                assert math.dist(g.foot,g.target)<.2,(row,i,leg.name)
                if p.rear and leg.kind=='hind':
                    assert g.foot[1]==pytest.approx(art.leg_pose(MammalPose(),leg,0.).foot[1])
            im=art.render_frame(row,i,n)
            box=visible_bbox(im)
            if box:
                assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=1,(row,i,box)
                assert box[3]<=art.GROUND+6,(row,i,box)
    for leg in art.legs():
        phase=art.gait_phase(MammalPose(),leg)
        points=[art.leg_pose(MammalPose(phase=(u-phase)%1),leg,0).foot for u in (.12,.24,.36,.48)]
        assert all(a[0]>b[0] for a,b in zip(points,points[1:]))
        assert [v[1] for v in points]==pytest.approx([points[0][1]]*4)


def test_species_motion():
    art=squirrel.ART
    phases={(l.kind,l.side):art.gait_phase(MammalPose(charge=True),l) for l in art.legs()}
    assert abs(phases['fore',1]-phases['fore',-1])<.1
    assert abs(phases['hind',1]-phases['hind',-1])<.1
    assert abs(phases['hind',1]-phases['fore',1])>.4
    art=beaver.ART
    assert max(art.pose('tail_slap',i,18).tail for i in range(18))>40
    assert art.pose('swim',4,16).swim==1.


@pytest.mark.parametrize('m',TARGETS,ids=lambda m:m.TARGET_NAME)
def test_publication(m,tmp_path):
    m.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/f'{m.TARGET_NAME}_parts.ron')
    assert fb.realize=='parts'
    assert not fb.baked_clips
    assert set(fb.clips)=={r for r,_,_ in m.ROWS}
    assert fb.track_parents['tail']=='torso'
    assert fb.track_parents['ear_-1']=='head'
    for row,n,ms in m.ROWS:
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            frames=[fb.recompose(row,i)]
            if row in fb.tweens and i%3==0:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                frames.append(im)
            for im in frames:
                box=visible_bbox(im)
                if box:
                    assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=1,(row,i,box)
                else:
                    assert row.startswith('death')
