"""Check fixed-length limbs, attack timing and the published mantis rig."""
import math
import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import deadlock as s


def test_anatomy_and_attack_clock():
    for row,n,ms in s.BASE_ROWS:
        for i in range(n):
            p=s.pose(row,i,n)
            if row=='windup':
                assert p==s.pose('attack_side',i,s.MOVE_MS//ms)
                assert p.strike==0
            if row=='attack_side' and s.WINDUP_MS<=i*ms<s.WINDUP_MS+s.ACTIVE_MS:
                assert p.strike==1
            for side in (-1,1):
                a,b,c=s.arm_points(p,side)
                assert math.dist(a,b)==pytest.approx(s.ARM_L)
                assert math.dist(b,c)==pytest.approx(s.BLADE_L)
                for yaw in (s.SIDE_YAW,90.,180-s.SIDE_YAW):
                    f,_=s.body_transform(p,yaw)
                    for j in (0,1):
                        a,b,c=s.leg_points(p,yaw,j,side)
                        x,y=s.HIP_MOUNTS[j]
                        assert a==pytest.approx(f(x,side*6.,y))
                        local=s.leg_object_points(p,yaw,j,side)
                        assert (a,b,c)==tuple(f(*v) for v in local)
                        assert math.dist(local[0],local[1])==pytest.approx(s.LEG_L[0])
                        assert math.dist(local[1],local[2])==pytest.approx(s.LEG_L[1])
    jam=s.attack_pose(s.WINDUP_MS+s.ACTIVE_MS)
    release=s.attack_pose(s.WINDUP_MS)
    assert math.dist(s.arm_points(jam,-1)[2],s.arm_points(jam,1)[2])<2.
    assert math.dist(s.arm_points(release,-1)[2],s.arm_points(release,1)[2])>15.
    assert s.attack_pose(s.MOVE_MS).jam==0.
    events=s.ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']
    assert [e['t'] for e in events]==pytest.approx([.4,8/15])


def test_turnaround_views():
    for i in range(len(s.TURN_YAWS)):
        n=len(s.TURN_YAWS)
        assert s._render_frame('turnaround',i,n).tobytes()==s._render_frame('turnaround~mirrored',n-1-i,n).tobytes()
    for side in (-1,1):
        for j in (0,1):
            knees=[s.leg_points(s.Pose(),yaw,j,side)[1] for yaw in s.TURN_YAWS]
            assert max(math.dist(a,b) for a,b in zip(knees,knees[1:]))<12.
    assert s._render_frame('turnaround',10,11).tobytes()==s._render_frame('idle',0,8).tobytes()
    assert s._render_frame('turnaround',0,11).tobytes()==s._render_frame('idle~mirrored',0,8).tobytes()


def test_runtime_publication(tmp_path):
    s.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'deadlock_parts.ron')
    assert fb.realize=='parts'
    assert len(fb.clips)==len(s.ROWS)
    assert fb.track_parents==s.TRACK_PARENTS
    for row,n,ms in s.ROWS:
        duration,frames=fb.clips[row]
        assert len(frames)==n and duration==pytest.approx(ms/1000.)
        for i,draws in enumerate(frames):
            im=fb.recompose(row,i)
            assert im.size==s.FRAME_SIZE
            box=visible_bbox(im)
            if box:
                assert box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(row,i,box)
            else:
                assert row.startswith('death'),(row,i)
            assert len(draws)<=24
            if row in s.TWEEN_ROWS:
                im=Image.new('RGBA',fb.frame_size)
                fb.draw_frame(im,row,i,fb.feet,draws=tween_draws(fb,row,i,.5))
                box=visible_bbox(im)
                assert box and box[0]>0 and box[1]>0 and box[2]<im.width and box[3]<im.height,(row,i,box)
    for suffix in ('','~mirrored'):
        row='death'+suffix
        assert visible_bbox(fb.recompose(row,0)) is not None
        assert any(d.track and d.track.startswith('fragment_') for d in fb.clips[row][1][7])
        assert visible_bbox(fb.recompose(row,15)) is None
        assert visible_bbox(fb.recompose('death_idle'+suffix,0)) is None
