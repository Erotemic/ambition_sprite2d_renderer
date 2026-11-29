"""Test the beetle's attachments and its published part playback."""
import math
import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook,tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import logic_bomb as s


def test_rig_and_warning():
    charges=[s.pose('attack_side',i,s.ATTACK_MS//s.FRAME_MS)
             for i in range(s.ATTACK_MS//s.FRAME_MS)]
    assert charges[0]==s.Pose()
    assert all(a.charge<=b.charge and a.deploy<=b.deploy for a,b in zip(charges,charges[1:]))
    assert charges[-1].charge==charges[-1].deploy==charges[-1].unstable==1.
    assert s.pose('death',0,10)==charges[-1]
    assert s.pose('death_idle',0,1).gone
    assert s.ACTOR_METADATA['actions']['default_preset']=='logic_bomb_detonate'
    assert s.ACTOR_METADATA['animation_bindings']['action.melee.primary']['animation']=='attack_side'
    assert not {'shoot','aim','brain_windup'}.intersection(r for r,_,_ in s.BASE_ROWS)
    for row,n,ms in s.BASE_ROWS:
        if row=='windup':assert n*ms==s.FUSE_MS
        if row=='attack_side':assert n*ms==s.ATTACK_MS
        if row=='death':assert n*ms==s.DEATH_MS
        for i in range(n):
            p=s.pose(row,i,n);pts=s.vent_geometry(p)
            for a,b,L in zip(pts,pts[1:],s.VENT_LENGTHS):
                assert math.dist(a,b)==pytest.approx(L)
            for yaw in (s.SIDE_YAW,90.,180-s.SIDE_YAW):
                f=s.body_transform(p,yaw)
                for side in (-1,1):
                    for j,(x,z) in enumerate(s.MOUNTS):
                        a,b,c=s.leg_geometry(p,yaw,j,side)
                        assert a==pytest.approx(f(x,side*z,4.))
                        assert math.dist(a,b)==pytest.approx(s.LEG_LENGTHS[0])
                        assert math.dist(b,c)==pytest.approx(s.LEG_LENGTHS[1])


def test_published_parts(tmp_path):
    s.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'logic_bomb_parts.ron')
    assert fb.realize=='parts'
    assert fb.track_parents['vent_0']=='abdomen'
    assert fb.track_parents['vent_1']=='vent_0'
    assert fb.track_parents['vent_2']=='vent_1'
    assert fb.track_parents['pressure_0']=='abdomen'
    assert len(fb.clips)==len(s.ROWS)
    max_draws=0
    for row,n,ms in s.ROWS:
        duration,frames=fb.clips[row]
        assert len(frames)==n
        assert duration==pytest.approx(ms/1000.)
        for i in range(n):
            im=fb.recompose(row,i);box=visible_bbox(im)
            assert im.size==s.FRAME_SIZE
            if box:assert box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(row,i,box)
            else:assert row.startswith('death'),(row,i)
            max_draws=max(max_draws,len(frames[i]))
            if s.MIRROR_OF.get(row,row) in s.LOOPS:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                box=visible_bbox(im)
                assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height
    assert max_draws<=36
    for suffix in ('','~mirrored'):
        row='death'+suffix;fs=fb.clips[row][1]
        assert visible_bbox(fb.recompose(row,0)) is not None
        assert any(d.track and d.track.startswith('fragment_') for d in fs[8])
        assert any(d.track=='rupture_core' for d in fs[-1])
        assert not any(d.track=='abdomen' or (d.track or '').startswith('fragment_') for d in fs[-1])
        assert visible_bbox(fb.recompose(row,len(fs)-1)) is not None
        assert visible_bbox(fb.recompose('death_idle'+suffix,0)) is None
        assert any(d.track=='pressure_0' for d in fb.clips['attack_side'+suffix][1][-1])

