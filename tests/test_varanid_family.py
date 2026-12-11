"""Varanid shared skeleton, profile extension and actual published parts."""
import math
from dataclasses import replace

from PIL import Image, ImageDraw
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import _art_cast_kit as K
from ambition_sprite2d_renderer.targets.characters import _varanid_family as F
from ambition_sprite2d_renderer.targets.characters._varanid_skin import skin_sections, skin_mesh
from ambition_sprite2d_renderer.targets.characters import water_monitor, megalania

SPECIES = (water_monitor, megalania)


def test_species_and_contract():
    w,m=(mod.ART.s for mod in SPECIES)
    assert w.tail_height/w.tail_width > 1
    assert w.neck_lengths[0]/w.half_body > m.neck_lengths[0]/m.half_body
    assert m.skull_width > w.skull_width and m.leg_mass > w.leg_mass
    assert m.gait.stance > w.gait.stance
    assert water_monitor.pose('attack_side',2,w.attack_frames).tail_raise > .4
    assert megalania.pose('attack_side',2,m.attack_frames).jaw > .5
    for mod in SPECIES:
        s=mod.ART.s
        ordinary=[row for row in K.ENEMY_ROWS if row[0] not in ('attack_side','windup')]
        assert [row for row in mod.ROWS[:len(ordinary)+1] if row[0]!='attack_side'] == ordinary
        assert mod.pose('attack_side',s.bite_frame-1,s.attack_frames).jaw > .5
        assert mod.pose('attack_side',s.bite_frame,s.attack_frames).snap
        assert mod.pose('attack_side',s.bite_frame,s.attack_frames).jaw == 0
        assert mod.ACTOR_METADATA['body']['body_plan']=='Quadruped'


@pytest.mark.parametrize('mod',SPECIES,ids=lambda mod:mod.TARGET_NAME)
def test_spatial_geometry(mod):
    art=mod.ART
    for row,n,_ in mod.ROWS:
        if row in F.LOOPS:n=96
        for i in range(n):
            p=art.pose(row,i,n)
            for fore in (False,True):
                for near in (False,True):
                    a,b,d,goal,L=art.leg_geometry(p,fore,near)
                    assert math.dist(a,b)==pytest.approx(L[0],abs=1e-6)
                    assert math.dist(b,d)==pytest.approx(L[1],abs=1e-6)
                    assert d==pytest.approx(goal,abs=1e-6)
            tail=art.tail_geometry(p)
            for j,(a,b) in enumerate(zip(tail,tail[1:]),1):
                assert math.dist(a,b)==pytest.approx(art.s.tail_segment)
                if not p.swimming:
                    r=.4+art.s.tail_height*(1-j/F.TAIL_N)**1.3
                    assert b[1]+r<=art.GROUND-4+1e-6
            neck,_=art.neck_geometry(p)
            for a,b,L in zip(neck,neck[1:],art.s.neck_lengths):
                assert math.dist(a,b)==pytest.approx(L)
    tips=[art.tail_geometry(art.pose('swim',i,96))[-1] for i in range(96)]
    assert max(p[0] for p in tips)-min(p[0] for p in tips)>20
    assert max(p[1] for p in tips)-min(p[1] for p in tips)<1e-6


def test_additional_profile():
    s=replace(F.MEGALANIA,name='varanid_test',half_body=56,skull_length=45,
              skull_width=14,neck_lengths=(22,20),tail_segment=11.4,
              pattern='ocelli',attack='snap')
    art=F.VaranidArt(s,{'animation_bindings':{}})
    for row,n,_ in art.ROWS:
        for i in range(n):
            p=art.pose(row,i,n)
            for fore in (False,True):
                for near in (False,True):
                    a,b,d,goal,L=art.leg_geometry(p,fore,near)
                    assert d==pytest.approx(goal,abs=1e-6)
    for i in (2,3,4):
        assert visible_bbox(art.render_frame('turnaround',i,5))


@pytest.mark.parametrize('mod',SPECIES,ids=lambda mod:mod.TARGET_NAME)
def test_authored_frames(mod):
    for row,n,_ in mod.ROWS:
        for i in range(n):
            im=mod.render_frame(row,i,n)
            box=visible_bbox(im)
            if row=='death' and i==n-1:
                assert box is None
            else:
                assert box and 0<box[0]<box[2]<im.width and 0<box[1]<box[3]<im.height


@pytest.mark.parametrize('mod',SPECIES,ids=lambda mod:mod.TARGET_NAME)
def test_publication(mod,tmp_path):
    mod.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/f'{mod.TARGET_NAME}_parts.ron')
    assert book.realize=='parts' and not book.baked_clips
    assert set(book.clips)=={row for row,_,_ in mod.ROWS}
    assert book.track_parents['near_fore_upper']=='torso'
    assert book.track_parents['far_hind_upper']=='torso'
    assert not {'neck','tail','head','jaw'} & set(book.track_parents)
    for _, frames in book.clips.values():
        for draws in frames:
            tracks = [d.track for d in draws]
            if tracks:
                assert tracks.count('torso') == 1
                assert not {'neck','tail','head','jaw','face'} & set(tracks)
    for row in mod.TWEENS:
        frames=book.clips[row][1]; n=len(frames)
        for i in range(n if row in F.LOOPS else n-1):
            if row=='death' and i==n-2:continue
            for u in (.25,.5,.75):
                draws=tween_draws(book,row,i,u)
                for flip in (False,True):
                    im=Image.new('RGBA',book.frame_size)
                    book.draw_frame(im,row,i,book.feet,flip=flip,draws=draws)
                    box=visible_bbox(im)
                    assert box and 0<box[0]<box[2]<im.width and 0<box[1]<box[3]<im.height


@pytest.mark.parametrize('mod',SPECIES,ids=lambda mod:mod.TARGET_NAME)
def test_continuous_axial_surface(mod):
    """No independent root caps, or detached axial mass through the turns."""
    import numpy as np
    art=mod.ART
    for row,i,n,view in [('idle',0,6,'side'),('turnaround',3,5,'quarter'),
                         ('turnaround',2,5,'front'),('attack_side',art.s.bite_frame-1,art.s.attack_frames,'side'),
                         ('attack_side',art.s.bite_frame,art.s.attack_frames,'side'),('swim',3,12,'side'),
                         ('death',3,6,'side')]:
        p=art.pose(row,i,n)
        sections=skin_sections(art,p)
        assert np.all(np.diff(sections[:,-1])>0)
        assert np.all(sections[:,3:5]>0)
        mesh=skin_mesh(sections)
        assert np.allclose(mesh[:,0],mesh[:,-1])
        scene,_=art.draw_scene(row,i,n,view)
        axial=next(d.image for d in scene.ops if d.name=='torso')
        # The body, neck, tail and skull must be one connected opaque
        # component. Allow only tiny isolated anti-aliased detail pixels.
        alpha=axial.getchannel('A').point(lambda x:255 if x>127 else 0)
        a=np.asarray(alpha)
        ys,xs=np.nonzero(a)
        start=(int(xs[len(xs)//2]),int(ys[len(ys)//2]))
        ImageDraw.floodfill(alpha,start,127)
        remaining=np.count_nonzero(np.asarray(alpha)==255)
        assert remaining <= 9, (mod.TARGET_NAME,row,view,remaining)
