"""Check the coconut crab's inherited chitin art and anatomical rig."""
import math
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, recorded_paint
from ambition_sprite2d_renderer.authoring.rig import yaw_camera
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import coconut_crab as c, hermit_crab as h
from ambition_sprite2d_renderer.targets.characters._hermit_crab_lineage import chitin_section, pinch_sample


def test_lineage_and_contract():
    assert c.chitin_section is h.chitin_section is chitin_section
    assert c.BIG_SIDE == -1
    first_active = c.PINCH_START
    ready, close = (c.pose(*pinch_sample(frame, first_active)) for frame in (first_active - 1, first_active))
    assert ready.opening > .5 and not ready.snap
    assert close.opening == 0. and close.snap
    assert c.arm_chain(close,c.BIG_SIDE)[-1][2] > c.arm_chain(ready,c.BIG_SIDE)[-1][2]+12


@pytest.mark.parametrize('row,count',[(r,n) for r,n,_ in c.BASE_ROWS])
def test_spatial_geometry(row,count):
    for i in range(count):
        p=c.pose(*(pinch_sample(i,c.PINCH_START) if row=='attack_side' else (row,i,count)))
        for side in (-1,1):
            arm=c.arm_chain(p,side)
            assert [math.dist(a,b) for a,b in zip(arm,arm[1:])] == pytest.approx(c.ARM_LENGTHS)
            for j,lengths in enumerate(c.LEG_LENGTHS):
                leg=c.leg_chain(p,side,j)
                assert [math.dist(a,b) for a,b in zip(leg,leg[1:])] == pytest.approx(lengths)
                lift=0.
                if p.stride:
                    _,lift,_=c.sample_step(p.gait+j/3.+(.5 if side>0 else 0),0.,13.*p.stride,11.*p.stride,stance=.67)
                assert leg[-1][1] == pytest.approx(c.GROUND-5-lift-2*p.slump)


def test_turnaround_hierarchy():
    for yaw in c.TURN_YAWS:
        with recorded_paint(paint=False) as record:
            frame=c.view_frame(c.Pose(),yaw)
        ops=record.ops_for(frame)
        parents={op.name:op.parent for op in ops if op.bound}
        assert {op.name for op in ops if op.parent is None} == {'shield'}
        names=[op.name for op in ops]
        _,depth=yaw_camera(yaw,c.CX)
        far,near=sorted((-1,1),key=lambda side:depth(c.body_point(c.Pose(),side*20,0,0)))
        assert names.index(f'claw_{far:+d}_palm') < names.index('shield') < names.index(f'claw_{near:+d}_palm')
        for side in (-1,1):
            claw=f'claw_{side:+d}'
            assert parents[claw+'_finger']==claw+'_palm'
            for j in range(3):
                leg=f'leg_{side:+d}_{j}'
                assert parents[leg+'_merus']=='shield'
                assert parents[leg+'_dactyl']==leg+'_propodus'


def test_frame_bounds():
    for row,n,_ in c.ROWS:
        for i in range(n):
            im=c._render_frame(row,i,n)
            box=visible_bbox(im)
            if not box:
                assert row.startswith('death') and i==n-1
            else:
                assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=3,(row,i,box)


def test_publication(tmp_path):
    c.render(tmp_path)
    book=PartFlipbook.from_published(tmp_path/'coconut_crab_parts.ron')
    assert set(book.clips)=={r for r,_,_ in c.ROWS}
    assert book.track_parents['claw_-1_finger']=='claw_-1_palm'
    for row,n,_ in c.ROWS:
        for i in range(n):
            im=book.recompose(row,i)
            box=visible_bbox(im)
            if box:
                assert min(box[0],box[1],im.width-box[2],im.height-box[3])>=3,(row,i,box)
