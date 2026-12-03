"""Prehistoric wildlife: fixed geometry and published runtime replay."""
import math
from pathlib import Path
import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import spinosaurus, quetzalcoatlus, megatherium, dire_wolf

VARIANTS=(spinosaurus,quetzalcoatlus,megatherium,dire_wolf)

@pytest.mark.parametrize('m',VARIANTS,ids=lambda m:m.TARGET_NAME)
def test_geometry(m):
    a=m.ART
    for row,n,_ in a.BASE_ROWS:
        for i in range(n):
            p=a.pose(row,i,n)
            for leg in a.legs():
                g=a.leg_pose(p,leg,0.)
                assert math.dist(g.root,g.knee)==pytest.approx(leg.lengths[0])
                assert math.dist(g.knee,g.ankle)==pytest.approx(leg.lengths[1])
                assert math.dist(g.foot,g.target)<.2,(row,i,leg.name)
                if m is quetzalcoatlus and leg.kind=='fore':
                    digit=a.finger_chain(p,leg,0.,g)
                    for x,y,length in zip(digit,digit[1:],a.FINGER_LENGTHS,strict=False):
                        assert math.dist(x,y)==pytest.approx(length)
            if m is quetzalcoatlus:
                pts=a.neck_points(p,0.)
                for x,y,length in zip(pts,pts[1:],a.NECK_LENGTHS,strict=False):
                    assert math.dist(x,y)==pytest.approx(length)
            if m in (megatherium,dire_wolf):
                pts=a.tail_points(p)
                for x,y,length in zip(pts,pts[1:],a.TAIL_LENGTHS,strict=False):
                    assert math.dist(x,y)==pytest.approx(length)


def test_special_poses():
    a=spinosaurus.ART
    p=a.pose('idle',0,12)
    # Foreclaws are held off the floor; only hind feet support the animal.
    fore=[l for l in a.legs() if l.kind=='fore'];hind=[l for l in a.legs() if l.kind=='hind']
    assert max(a.leg_pose(p,l,0.).target[1] for l in fore)<min(a.leg_pose(p,l,0.).target[1] for l in hind)-20
    a=quetzalcoatlus.ART
    p=a.pose('idle',0,12)
    for l in a.legs():
        assert abs(a.leg_pose(p,l,0.).target[1]-.19*l.z-(a.GROUND-6-.19*a.a.half_width))<.1
    a=megatherium.ART
    p=a.pose('browse',0,20)
    assert p.rear==1.
    assert a.GROUND-14<a.body_point(p,0.,a.tail_points(p)[-1])[1]<a.GROUND+2
    a=dire_wolf.ART
    assert a.pose('howl',8,16).nod<-20


@pytest.mark.parametrize('m',VARIANTS,ids=lambda m:m.TARGET_NAME)
def test_publication(m,tmp_path):
    m.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/f'{m.TARGET_NAME}_parts.ron')
    assert fb.realize=='parts' and not fb.baked_clips
    assert set(fb.clips)=={row for row,_,_ in m.ROWS}
    assert not any('alarm' in k or 'notice_mark' in k for k in fb.track_parents)
    for row,n,ms in m.ROWS:
        assert fb.clips[row][0]==pytest.approx(ms/1000.)
        for i in range(n):
            frames=[fb.recompose(row,i)]
            if row in fb.tweens and i%3==0 and i+1<n:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5));frames.append(im)
            for im in frames:
                box=visible_bbox(im)
                if box:
                    assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=1,(row,i,box)
                else:
                    assert row.startswith('death')


def test_pterosaur_fold_and_flight_direction():
    art=quetzalcoatlus.ART
    # Both folded digits rise behind the supporting wrists. The flight
    # stroke keeps the fingertips behind the neck in side projection.
    extents=[]
    for row in ('idle','walk','run','takeoff','fly','glide','land'):
        n=next(n for r,n,_ in art.BASE_ROWS if r==row)
        for i in range(n):
            p=art.pose(row,i,n)
            for leg in art.legs():
                if leg.kind!='fore':continue
                g=art.leg_pose(p,leg,0.)
                tip=art.finger_chain(p,leg,0.,g)[-1]
                assert tip[0]<g.root[0]
                if p.flight==0.:
                    assert tip[1]<g.ankle[1]-80.
                if row=='fly' and leg.side==1:
                    extents.append(tip[1]-g.root[1])
    assert max(extents)-min(extents)>75.
