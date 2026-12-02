"""The autonomous rodeo machine uses fixed links and real runtime parts."""
import math
import pytest
from ambition_sprite2d_renderer.targets.characters import mechanical_bull as b
from ambition_sprite2d_renderer.targets.characters import _mechanical_bull_assembly as assembly
from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.core.measure import visible_bbox


def test_rigid_linkage_ground_and_saddle():
    for row,n,_ in b.BASE_ROWS:
        for i in range(n):
            q=b.pose_for(row,i,n)
            motion = b.quadruped_motion(q)
            g = assembly.geometry(0., beast=motion)
            origin, front, rear = g['origin'], g['front'], g['rear']
            assert front((0.,0.))==rear((0.,0.))==origin
            assert math.dist(g['saddle_socket'],origin)==pytest.approx(math.hypot(48,67))
            length=math.dist(front((24,20)),rear((-38,15)))
            assert 42 < length < 92
            for limb in (*g['legs'].values(), *g['arms'].values()):
                link = limb.link
                assert math.dist(link.root,link.joint)==pytest.approx(assembly.UPPER)
                assert math.dist(link.joint,link.tip)==pytest.approx(assembly.LOWER)
                assert link.tip==pytest.approx(limb.goal,abs=1e-4),(row,i,limb)
    idle=b.pose_for('idle',0,12);buck=b.pose_for('buck',6,16)
    assert buck.rear>30 and buck.hind_lift>90
    idle_g = assembly.geometry(0., beast=b.quadruped_motion(idle))
    buck_g = assembly.geometry(0., beast=b.quadruped_motion(buck))
    assert buck_g['saddle_socket'][1] < idle_g['saddle_socket'][1] - 25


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
        names={name for d in fb.clips[row][1][0] for name in d.track.split('+')}
        assert {'front_chassis','rear_chassis','saddle','head','horn_near','near_palm','near_hoof'}<=names
    for suffix in ('', '~mirrored'):
        idle, arrival = 'idle'+suffix, 'transform'+suffix
        last = assembly.BODY_FRAMES - 1
        assert b.render_frame(arrival, last, assembly.BODY_FRAMES).tobytes() == b.render_frame(idle, 0, b.BASE_ROWS[0][1]).tobytes()
        assert fb.recompose(arrival, last).tobytes() == fb.recompose(idle, 0).tobytes()
