"""The division clip is a real change of membrane topology, not a crossfade."""
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters.amoeboids import (
    ART, CX, GROUND, Pose, division_geometry,
)


def test_cytokinesis_and_daughter_geometry():
    connected, _, _, _, _ = division_geometry(0., Pose())
    separated, centers, _, _, _ = division_geometry(1., Pose())
    daughter, _, _, _, _ = division_geometry(0., Pose(), daughter=True)
    assert len(connected) == 1
    assert len(separated) == 2
    assert max(x for x, _ in separated[0]) < min(x for x, _ in separated[1])
    # The free-living daughter shares the separated lobes' footprint and height.
    for contour, center in zip(separated, centers):
        assert abs(min(x for x, _ in contour) - center - min(x for x, _ in daughter[0])) < 1e-6
        assert abs(max(x for x, _ in contour) - center - max(x for x, _ in daughter[0])) < 1e-6
        assert abs(min(y for _, y in contour) - min(y for _, y in daughter[0])) < .01
        assert max(y for _, y in contour) == -2.


def test_divide_merge_endpoint_and_clear_gap():
    art = ART['amoeboid_divider']
    n = next(n for row, n, _ in art.base_rows if row == 'divide')
    start = art.render_frame('divide', 0, n)
    end = art.render_frame('divide', n - 1, n)
    assert start.tobytes() == art.render_frame('merge', n - 1, n).tobytes()
    assert end.tobytes() == art.render_frame('merge', 0, n).tobytes()
    assert end.tobytes() == art.render_frame('divided_idle', 0, 12).tobytes()
    assert start.getchannel('A').crop((int(CX)-3, 0, int(CX)+3, start.height)).getbbox()
    assert end.getchannel('A').crop((int(CX)-3, 0, int(CX)+3, end.height)).getbbox() is None
    # Both separated cells still meet the same 2D platform line.
    left = end.crop((0, 0, int(CX), end.height))
    right = end.crop((int(CX), 0, end.width, end.height))
    assert visible_bbox(left)[3] == visible_bbox(right)[3] == int(GROUND)+1
