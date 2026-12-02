"""The autonomous rodeo machine uses fixed links and real runtime parts."""
import math
import pytest
from ambition_sprite2d_renderer.targets.characters import mechanical_bull as b
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.core.measure import visible_bbox


def test_rigid_linkage_ground_and_saddle():
    for row,n,_ in b.BASE_ROWS:
        for i in range(n):
            q=b.pose_for(row,i,n)
            origin,front,rear,legs=b.geometry(q)
            assert front((0.,0.))==rear((0.,0.))==origin
            assert math.dist(b.saddle_socket(q),origin)==pytest.approx(math.hypot(48,67))
            length=math.dist(front((24,20)),rear((-38,15)))
            assert 42 < length < 80  # the two rigid actuator halves overlap
            for name,(root,knee,ankle,pitch,goal) in legs.items():
                assert math.dist(root,knee)==pytest.approx(b.UPPER)
                assert math.dist(knee,ankle)==pytest.approx(b.LOWER)
                assert ankle==pytest.approx(goal,abs=1e-4),(row,i,name)
                bottom=max(b.rot(p,pitch)[1] for p in ((-17,13),(18,13),(-21,8),(21,7)))
                assert ankle[1]+bottom<=b.GROUND+1e-4
    idle=b.pose_for('idle',0,12);buck=b.pose_for('buck',6,16)
    assert buck.rear>30 and buck.hind_lift>90
    assert b.saddle_socket(buck)[1]<b.saddle_socket(idle)[1]-25


def test_published_parts(tmp_path):
    b.render(tmp_path)
    fb=PartFlipbook.from_published(tmp_path/'mechanical_bull_parts.ron')
    assert fb.realize=='parts'
    assert not fb.baked_clips
    assert set(fb.clips)=={row for row,_,_ in b.ROWS}
    for row,n,ms in b.ROWS:
        dt,frames=fb.clips[row]
        assert dt==pytest.approx(ms/1000.) and len(frames)==n
        for i in range(n):
            im=fb.recompose(row,i);box=visible_bbox(im)
            assert box and 0<box[0]<box[2]<im.width and 0<box[1]<box[3]<im.height,(row,i,box)
    for row in ('idle','buck','attack_side','idle~mirrored'):
        names={d.track for d in fb.clips[row][1][0]}
        assert {'front_chassis','rear_chassis','saddle','head','horn_near','near_fore_hoof','near_hind_hoof'}<=names
