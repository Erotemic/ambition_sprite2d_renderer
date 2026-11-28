"""Uproot phase order, grounded root contacts, remote art and shared parts."""
import pytest
from ambition_sprite2d_renderer.targets.characters import treant as t
from ambition_sprite2d_renderer.authoring.part_flipbook import build_rig_flipbook


def test_uproot_phase_timing():
    assert t.UPROOT_COUNT*t.UPROOT_MS/1000 == pytest.approx(t.UPROOT_TOTAL)
    for i in range(t.UPROOT_COUNT):
        secs=i*t.UPROOT_TOTAL/t.UPROOT_COUNT
        q=t.pose('uproot',i,t.UPROOT_COUNT)
        if secs<t.UPROOT_RISE:
            assert q.uproot_spikes==0
        if t.UPROOT_ACTIVE<=secs<t.UPROOT_END:
            assert q.uproot_spikes==pytest.approx(1)
            assert q.root_plunge==pytest.approx(1)
        if secs>=t.UPROOT_RETRACT:
            assert q.uproot_spikes==0
    assert t.uproot_pose(.72).uproot_tell>0
    assert t.uproot_pose(.72).uproot_dirt>0
    assert t.uproot_pose(2.)==t.Pose(uproot_clock=2.)


@pytest.mark.parametrize('style', list(t.SPECIES.values()))
def test_uproot_root_planting(style):
    idle=t.root_points('side',style,t.Pose(),lambda v:v)
    lift=t.root_points('side',style,t.uproot_pose(.28),lambda v:v)
    buried=t.root_points('side',style,t.uproot_pose(1.),lambda v:v)
    for name in ('far_back','far_front','near_back'):
        assert lift[name][-1]==idle[name][-1]==buried[name][-1]
    for name in ('near_front','center'):
        assert lift[name][-1][1]<idle[name][-1][1]-30
        assert buried[name][-1][1]==pytest.approx(t.UPROOT_ART_GROUND-1)
        assert buried[name][-1][0]!=idle[name][-1][0]


def test_remote_zone_bounds_and_alignment():
    # Record the remote geometry in isolation. The nominal world-to-art scale
    # derives from the unchanged 108px standing height and 256px authored body.
    def render_zone(seconds):
        c=t.ImpScene(t.TARGET_NAME,t.FRAME_SIZE,t.ORIGIN)
        t.draw_uproot_zone(c,t.SPECIES['oak'],t.uproot_pose(seconds))
        return c.finish()
    assert render_zone(.28).getbbox() is None
    tell=render_zone(.72).getchannel('A').getbbox()
    hit=render_zone(1.08).getchannel('A').getbbox()
    x=t.ORIGIN[0]+t.UPROOT_ART_X; y=t.BODY_BOX[3]-1
    assert abs((hit[0]+hit[2])/2-x)<5
    assert abs((tell[0]+tell[2])/2-x)<5
    assert hit[1]<=y-t.UPROOT_HEIGHT/t.WORLD_PER_ART+4
    assert tell[1]>hit[1]+50
    assert min(hit[0],hit[1],t.FRAME_SIZE[0]-hit[2],t.FRAME_SIZE[1]-hit[3])>2


def test_uproot_part_recording():
    # Representative samples from the same full-timeline driver.
    rows=[('uproot',10,200)]
    x0,_,x1,y1=t.BODY_BOX
    book=build_rig_flipbook(t.TARGET_NAME,rows,t._render_frame,None,
        ((x0+x1-1)/2,y1-1),t.FRAME_SIZE,(),paint=False,track_parents=t.TRACK_PARENTS)
    assert not book.baked_clips
    _,frames=book.clips['uproot']
    assert not any((d.track or '').startswith('uproot_spike') for d in frames[3])
    spikes=[[d for d in frames[i] if (d.track or '').startswith('uproot_spike')] for i in (5,6)]
    assert len(spikes[0])==len(spikes[1])==3
    assert [d.part for d in spikes[0]]==[d.part for d in spikes[1]]
    book.pack()
    assert book.packed_texels()<book.frame_count()*t.FRAME_SIZE[0]*t.FRAME_SIZE[1]
