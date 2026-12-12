"""Ink Wisp's material flow and runtime publication contract."""
import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import ink_wisp as s

ROWS = {row:(n,dt) for row,n,dt in s.ROWS}


def test_material_cycles_and_shared_contour():
    assert s.ink_transform(s.Pose())(0.,0.) == pytest.approx((0.,0.))
    for row in ('idle','walk','notice','brain_windup','aim'):
        n,_=ROWS[row]
        P=s.ink_transform(s.pose(row,0,n))
        Q=s.ink_transform(s.pose(row,n,n))
        for point in s.CONTOUR_POINTS:
            assert P(*point)==pytest.approx(Q(*point))
    idle=s.ink_transform(s.Pose())
    loaded=s.ink_transform(s.Pose(charge=1.))
    assert loaded(16.,0.)[0] > idle(16.,0.)[0]*1.15
    assert abs(loaded(0.,-18.)[1]) < abs(idle(0.,-18.)[1])*.9
    assert loaded(0.,0.) == pytest.approx((0.,0.))


def test_ranged_melee_and_death_contract():
    n,dt=ROWS['attack_side']
    assert n*dt==s.MELEE_WINDUP+s.MELEE_ACTIVE+s.MELEE_RECOVERY
    wn,wd=ROWS['windup']
    assert wn*wd==s.MELEE_WINDUP
    for i in range(wn):
        assert s.pose('windup',i,wn)==s.pose('attack_side',i,n)
    for i in range(n):
        if s.MELEE_WINDUP <= i*dt < s.MELEE_WINDUP+s.MELEE_ACTIVE:
            assert s.pose('attack_side',i,n).spit==1.
    assert s.melee_pose(n*dt).spit==0.
    for row in ('brain_windup','aim'):
        n,_=ROWS[row]
        assert all(s.pose(row,i,n).charge>=.85 for i in range(n))
    n,dt=ROWS['shoot']
    assert n*dt==s.RANGED_ACTIVE
    for i in range(s.SHOT_FRAME):
        assert s.pose('shoot',i,n).charge > .5
        assert s.pose('shoot',i,n).spit == 0.
    assert s.pose('shoot',s.SHOT_FRAME,n).spit == 1.
    assert s.pose('shoot',s.SHOT_FRAME,n).release == 1.
    assert s.pose('shoot',n-1,n).spit==0.
    for d in (.3,.4,.55,.7,.8):
        p=s.Pose(death=d)
        P=s.ink_transform(p)
        bottom=max(P(*q)[1] for q in s.CONTOUR_POINTS)+s.body_placement(p)[1]
        assert bottom==pytest.approx(s.GROUND-1)
    assert s.render_pose(s.Pose(death=1.)).getbbox() is None


def test_runtime_part_publication(tmp_path):
    s.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'ink_wisp_parts.ron')
    assert fb.realize=='parts'
    assert set(fb.clips)==set(ROWS)
    assert fb.track_parents['face']==fb.track_parents['aura']=='body'
    tracks={draw.track for _,frames in fb.clips.values() for draws in frames for draw in draws}
    assert {'body','face','aura','splash_0','splash_1','splash_2','splash_3'} <= tracks
    assert not any(name and ('projectile' in name or 'alarm' in name or 'spit_glob' in name) for name in tracks)
    for row,(n,dt) in ROWS.items():
        duration,frames=fb.clips[row]
        assert duration==pytest.approx(dt/1000.)
        assert len(frames)==n
        for i in range(n):
            for t in (0.,.5):
                image=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(image,row,i,fb.feet,draws=tween_draws(fb,row,i,t))
                box=image.getbbox()
                if box is None:
                    assert row in ('death','death_idle')
                else:
                    assert 0<box[0]<box[2]<image.width and 0<box[1]<box[3]<image.height,(row,i,t,box)
    assert visible_bbox(fb.recompose('death',ROWS['death'][0]-1)) is None
    assert visible_bbox(fb.recompose('death_idle',0)) is None
