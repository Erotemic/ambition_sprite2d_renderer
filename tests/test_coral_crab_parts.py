"""Protect the coral crab's eight walking legs, reef and claw handedness."""
import math

import pytest
from PIL import Image
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint, tween_draws
from ambition_sprite2d_renderer.authoring.rig import yaw_camera
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import coral_crab as c
from ambition_sprite2d_renderer.targets.characters._hermit_crab_lineage import chitin_section, pinch_sample


def test_shared_chitin_and_action_contract():
    assert c.chitin_section is chitin_section
    assert c.BIG_SIDE == -1
    first_active = c.PINCH_START
    samples = [c.pose(*pinch_sample(frame, first_active)) for frame in range(first_active - 1, first_active + 3)]
    assert samples[0].opening > .5 and samples[1].opening == 0.
    assert [pose.snap for pose in samples] == [False, True, True, False]
    assert c.arm_chain(samples[1],c.BIG_SIDE)[-1][2] > c.arm_chain(samples[0],c.BIG_SIDE)[-1][2]+12


@pytest.mark.parametrize('row,n',[(row,n) for row,n,_ in c.BASE_ROWS])
def test_fixed_spatial_bones_and_reach(row,n):
    for i in range(n):
        p=c.pose(*(pinch_sample(i,c.PINCH_START) if row=='attack_side' else (row,i,n)))
        for direction in (-1,1):
            for side in (-1,1):
                arm=c.arm_chain(p,side,direction)
                assert [math.dist(a,b) for a,b in zip(arm,arm[1:])] == pytest.approx(c.ARM_LENGTHS)
                for j,lengths in enumerate(c.LEG_LENGTHS):
                    leg=c.leg_chain(p,side,j,direction)
                    assert [math.dist(a,b) for a,b in zip(leg,leg[1:])] == pytest.approx(lengths)
                    assert leg[-1] == pytest.approx(c.foot_goal(p,side,j,direction))


def test_lateral_gait_has_alternating_support_and_mirrors_travel():
    for i in range(32):
        p=c.Pose(gait=i/32,stride=1.)
        contacts=0
        for side in (-1,1):
            for j in range(4):
                a=c.foot_goal(p,side,j,1); b=c.foot_goal(p,side,j,-1)
                rest=c.foot_goal(c.Pose(),side,j)
                assert a[2] == b[2] == rest[2]
                assert a[0]+b[0] == pytest.approx(2*rest[0])
                assert a[1] == b[1]
                contacts+=a[1]==c.GROUND-6
        assert contacts >= 4


def test_turnaround_part_lineage():
    for yaw in c.TURN_YAWS:
        with recorded_paint(paint=False) as record:
            frame=c.view_frame(c.Pose(),yaw)
        ops=record.ops_for(frame)
        parents={op.name:op.parent for op in ops if op.bound}
        assert {op.name for op in ops if op.parent is None}=={'carapace'}
        for side in (-1,1):
            name=f'claw_{side:+d}'
            assert parents[name+'_finger']==name+'_palm'
            for j in range(4):
                leg=f'leg_{side:+d}_{j}'
                assert parents[leg+'_merus']=='carapace'
                assert parents[leg+'_dactyl']==leg+'_propodus'
        assert parents['reef_base']=='carapace'
        for part in ('fan','branch_a','branch_b','sponges'):
            assert parents['reef_'+part]=='reef_base'
        _,depth=yaw_camera(yaw,c.CX)
        far,near=sorted((-1,1),key=lambda s:depth(c.body_point(c.Pose(),s*28,0,0)))
        names=[op.name for op in ops]
        assert names.index(f'claw_{far:+d}_palm')<names.index('carapace')<names.index(f'claw_{near:+d}_palm')


def test_frame_bounds():
    for row,n,_ in c.ROWS:
        for i in range(n):
            im=c._render_frame(row,i,n); box=visible_bbox(im)
            if box:
                assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=3,(row,i,box)
            else:
                assert row.startswith('death') and i==n-1


def test_runtime_publication(tmp_path):
    c.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'coral_crab_parts.ron')
    assert set(book.clips)=={r for r,_,_ in c.ROWS}
    assert not book.baked_clips
    assert book.track_parents['claw_-1_finger']=='claw_-1_palm'
    assert book.track_parents['reef_base']=='carapace'
    for row,n,_ in c.ROWS:
        for i in range(n):
            for t in (0.,.25,.5,.75) if row in book.tweens else (0.,):
                im=Image.new('RGBA',book.frame_size)
                book.draw_frame(im,row,i,book.feet,draws=tween_draws(book,row,i,t))
                box=visible_bbox(im)
                if box:
                    assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=3,(row,i,t,box)
                else:
                    assert row.startswith('death') and i==n-1
