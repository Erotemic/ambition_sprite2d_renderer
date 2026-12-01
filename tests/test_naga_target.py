"""Check naga source geometry and the part-first publication seam."""
import math

from ambition_sprite2d_renderer.authoring.part_flipbook import (
    PaintedPart, build_rig_flipbook, recorded_paint,
)
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.registry.discovery import discover_module_targets
from ambition_sprite2d_renderer.targets.characters import naga as n


def test_source_frames_and_part_tracks():
    for row, count, _ms in n.ROWS:
        for i in sorted({0, count // 2, count - 1}):
            with recorded_paint(paint=False) as record:
                frame = n.render_frame(row, i, count)
            ops = record.ops_for(frame)
            assert ops and all(isinstance(op, PaintedPart) for op in ops)
            names = [op.name for op in ops]
            assert len(names) == len(set(names))
            assert {'tail', 'torso', 'head', 'jaw', 'arm_near_hand'} <= set(names)
            assert all(op.parent in names for op in ops if op.name != 'tail')
            actual = n.render_frame(row, i, count)
            box = visible_bbox(actual)
            assert box and min(box[0], box[1], actual.width-box[2], actual.height-box[3]) >= 3, (row,i,box)
            assert abs(box[3] - (n.GROUND+1)) <= 2, (row,i,box)


def test_tail_is_continuous_and_animated():
    paths = []
    for i in range(12):
        pts, normals, radii = n.tail_path(n.pose('walk',i,12),1.)
        assert pts[0] == (0.,-7.)
        assert len(pts)==len(normals)==len(radii)
        assert all(math.dist(a,b)>0 for a,b in zip(pts,pts[1:]))
        assert all(abs(math.hypot(*v)-1)<1e-7 for v in normals)
        assert all(r>0 for r in radii)
        paths.append(tuple(pts))
    assert len(set(paths)) == len(paths)


def test_part_first_build_and_discovery():
    report=discover_module_targets()
    assert report.targets[n.TARGET_NAME].category=='characters'
    rows=[('idle',2,120),('attack_side',3,70),('turnaround',5,100)]
    book=build_rig_flipbook(n.TARGET_NAME,rows,n.render_frame,None,(0.,0.),n.FRAME_SIZE,paint=False)
    assert set(book.clips)=={r for r,_,_ in rows}
    assert len(book.parts)>1
    assert book.track_parents['torso']=='tail'
    assert book.track_parents['sash']=='torso'
    assert book.track_parents['jaw']=='head'
    assert {'chest_armor', 'belt'} <= book.track_geometry['idle'].keys()
