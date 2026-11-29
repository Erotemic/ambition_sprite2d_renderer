"""Check Stack Overflow's curling rig, attack timing and runtime playback."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import stack_overflow as s


def test_curl_chain_and_attack_timeline():
    for row,n,ms in s.BASE_ROWS:
        for i in range(n):
            p=s.pose(row,i,n)
            chain=s.chain(p)
            assert len(chain)==9
            for (a,_),(b,_) in zip(chain,chain[1:]):
                assert math.dist(a,b)==pytest.approx(s.LINK)
            if row=='windup':
                assert p==s.pose('attack_side',i,s.MOVE_MS//ms)
            if row=='attack_side':
                if i*ms<s.WINDUP_MS:
                    assert p.stacking and p.spin==0
                elif i*ms<s.WINDUP_MS+s.ACTIVE_MS:
                    assert p.curl==1 and p.spin==pytest.approx(360*(i*ms-s.WINDUP_MS)/s.ACTIVE_MS)
                    assert p.overflow>0 and not p.stacking
                else:
                    assert p.spin==360 and not p.stacking and p.overflow==0
    open_chain=s.chain(s.Pose())
    closed=s.chain(s.Pose(curl=1.))
    assert math.dist(open_chain[0][0],open_chain[-1][0])>60
    assert math.dist(closed[0][0],closed[-1][0])<10
    assert s.pose('attack_side',0,s.MOVE_MS//s.SAMPLE_MS).curl==0


def test_leg_attachment_and_lengths():
    for p in (s.Pose(),s.Pose(curl=.5),s.Pose(curl=1.,spin=130),s.Pose(stride=1.,gait=.6)):
        for yaw in s.TURN_YAWS:
            cs=s.local_geometry(p,yaw)
            for i in range(1,8):
                for side in (-1,1):
                    a,b,c=s.leg_geometry(i,side,p,yaw,cs)
                    _,rz,_=s.dimensions(i)
                    expected=s.add(cs[i][0],s.rot(s.projection(yaw)(0,side*rz*.66,2.1),cs[i][1]))
                    assert a==pytest.approx(expected)
                    assert math.dist(a,b)==pytest.approx(6.)
                    assert math.dist(b,c)==pytest.approx(7.)


def test_published_parts_and_dissolve(tmp_path):
    s.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'stack_overflow_parts.ron')
    assert fb.realize=='parts'
    assert set(fb.clips)=={r for r,_,_ in s.ROWS}
    assert fb.track_parents['plate_8']=='plate_7'
    assert fb.track_parents['leg_3_+1_upper']=='plate_3'
    assert fb.track_parents['antenna_-1_1']=='antenna_-1_0'
    max_draws=0
    for row,n,ms in s.ROWS:
        dt,frames=fb.clips[row]
        assert dt==pytest.approx(ms/1000.) and len(frames)==n
        for i in range(n):
            im=fb.recompose(row,i)
            box=visible_bbox(im)
            assert im.size==s.FRAME_SIZE
            if box:
                assert box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(row,i,box)
                if not row.startswith('death'):
                    assert abs(box[3]-(s.GROUND+1))<=2,(row,i,box)
            else:assert row.startswith('death'),(row,i)
            max_draws=max(max_draws,len(frames[i]))
            if s.MIRROR_OF.get(row,row) in s.LOOPS:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                box=visible_bbox(im)
                assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height
    assert max_draws<=45
    for suffix in ('','~mirrored'):
        row='death'+suffix;fs=fb.clips[row][1]
        assert visible_bbox(fb.recompose(row,0)) is not None
        assert any(d.track and d.track.startswith('fragment_') for d in fs[7])
        assert visible_bbox(fb.recompose(row,len(fs)-1)) is None
        assert visible_bbox(fb.recompose('death_idle'+suffix,0)) is None
        row='attack_side'+suffix;fs=fb.clips[row][1]
        assert any(d.track and d.track.startswith('overflow_') for d in fs[s.WINDUP_MS//s.SAMPLE_MS-1])
        assert all(not (d.track and d.track.startswith('overflow_')) for d in fs[(s.WINDUP_MS+s.ACTIVE_MS)//s.SAMPLE_MS])


def test_closed_shell_and_rigid_roll():
    import numpy as np
    from ambition_sprite2d_renderer.targets.characters._clockwork_enemy_art import sub, rot
    for yaw in (s.SIDE_YAW,180-s.SIDE_YAW):
        initial=s.local_geometry(s.Pose(curl=1.),yaw)
        f=1 if yaw<90 else -1
        for spin in range(0,360,45):
            p=s.Pose(curl=1.,spin=spin)
            current=s.local_geometry(p,yaw)
            for (a,_),(b,_) in zip(initial,current):
                assert sub(b,current[4][0])==pytest.approx(rot(sub(a,initial[4][0]),f*spin))
            image=s.view_frame(p,yaw)
            box=visible_bbox(image)
            assert box
            x=(box[0]+box[2])//2;y=(box[1]+box[3])//2
            # No ventral hole or exposed hub of tucked legs in the ball.
            alpha=np.asarray(image.getchannel('A'))
            assert alpha[y-4:y+5,x-4:x+5].min()>220


def test_warning_stack_release_continuity():
    for yaw in (s.SIDE_YAW,180-s.SIDE_YAW):
        charged=s.Pose(curl=1.,charge=1.,stacking=True,clock=1.)
        before=list(s.stack_layout(charged,yaw,46.))
        after=list(s.stack_layout(s.attack_pose(s.WINDUP_MS),yaw,46.))
        assert len(before)==4
        assert before==after
        assert before[-1][2]!=0
        assert not list(s.stack_layout(s.attack_pose(s.WINDUP_MS+s.ACTIVE_MS),yaw,46.))
