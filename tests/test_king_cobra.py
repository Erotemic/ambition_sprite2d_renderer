"""The flat cobra's axial articulation, action clock, and transition endpoints."""
import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.characters import king_cobra as c
from ambition_sprite2d_renderer.core.measure import visible_bbox


def test_original_action_contract():
    assert c.ROWS[:7] == [('idle',8,120),('walk',12,75),('notice',8,85),('windup',8,85),
                          ('attack_side',26,50),('hit',6,70),('death',12,90)]
    assert (c.WINDUP_S,c.ACTIVE_S,c.RECOVERY_S) == (.55,.15,.60)
    assert c.ACTOR_METADATA['body']['body_plan'] == 'Serpentine'
    assert c.ACTOR_METADATA['body']['locomotion_hint'] == 'Walk'


@pytest.mark.parametrize('row',[r for r,_,_ in c.ROWS if r!='turnaround'])
def test_fixed_length_spine(row):
    for t in np.linspace(0.,1.,41):
        p=c.pose(row,float(t)); xyz=np.asarray(c.spine(p))
        assert len(xyz)==c.N+1 and np.isfinite(xyz).all()
        assert np.linalg.norm(np.diff(xyz,axis=0),axis=1)==pytest.approx(c.LINK,abs=1e-8)
        assert np.all(xyz[:c.GROUND_LINKS+1,1]==0.)
        if row not in ('idle','uncoil','coil'):
            assert p.coil==0.
            assert np.all(np.diff(xyz[:c.GROUND_LINKS+1,0])>0.)
        for view in ('side','quarter','front'):
            ribbon=c.projected(p,view)
            assert np.isfinite(ribbon.points).all()
            assert all(w>0 for w in ribbon.radii)


def test_coil_and_slither():
    a,b=c.spine(c.rest()),c.spine(c.travel())
    assert abs(a[c.GROUND_LINKS][0]-a[0][0]) < 60
    assert b[c.GROUND_LINKS][0]-b[0][0] > 230
    assert c.travel().hood == 0.
    for t in np.linspace(0.,1.,15):
        p,q=c.pose('uncoil',float(t)),c.pose('coil',1-float(t))
        assert np.asarray(c.spine(p))==pytest.approx(np.asarray(c.spine(q)),abs=1e-8)
    assert c.pose('uncoil',0)==c.rest()
    assert c.pose('uncoil',1)==c.travel()
    assert c.pose('coil',0)==c.travel()
    assert c.pose('coil',1)==c.rest()
    for a,b in [(c.pose('uncoil',0),c.rest()),(c.pose('uncoil',1),c.travel()),
                (c.pose('coil',0),c.travel()),(c.pose('coil',1),c.rest()),
                (c.travel(0),c.travel(1))]:
        assert c.render_pose(a).tobytes()==c.render_pose(b).tobytes()


def test_wave_and_local_hood():
    points=np.asarray(c.spine(c.travel(0)))
    changed=np.asarray(c.spine(c.travel(.25)))
    assert np.max(abs(points[:,2]-changed[:,2]))>15
    assert points==pytest.approx(np.asarray(c.spine(c.travel(1))),abs=1e-8)
    threat=c.pose('notice',1)
    assert c.half_width(c.N,threat,'side')==c.half_width(c.N,c.travel(),'side')
    assert all(c.half_width(i,threat,'side')==c.half_width(i,c.travel(),'side')
               for i in range(c.GROUND_LINKS+1))
    assert max(c.half_width(i,threat,'front') for i in range(c.N+1)) > 2*max(c.half_width(i,c.travel(),'front') for i in range(c.N+1))


def test_strike_timing_and_recovery():
    peak=c.pose('attack_side',.635/c.TOTAL_S)
    assert peak.strike==pytest.approx(1.)
    assert peak.gape>30 and peak.hood<.3
    a=c.spine(c.pose('attack_side',0))[-1]; b=c.spine(peak)[-1]
    assert b[0]>a[0]+75
    assert c.pose('attack_side',.54/c.TOTAL_S).strike==0
    end=c.pose('attack_side',1)
    assert end.rise==0 and end.hood==0 and end.gape==0
    assert np.asarray(c.spine(end))==pytest.approx(np.asarray(c.spine(c.travel())),abs=1e-8)


def test_all_authored_frames_and_publication(tmp_path):
    for row,n,_ in c.ROWS:
        for i in range(n):
            im=c._render_frame(row,i,n)
            box=visible_bbox(im)
            if box is None:
                assert row=='death' and i==n-1
            else:
                assert box[0]>=2 and box[1]>=2 and box[2]<=im.width-2 and box[3]<=im.height-2,(row,i,box)
    outputs=c.render(tmp_path)
    assert all(p.exists() for p in outputs)
    assert (tmp_path/'king_cobra_spritesheet.ron').exists()
