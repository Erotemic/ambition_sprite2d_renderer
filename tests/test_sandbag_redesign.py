"""Keep the redesigned training bag compatible with its original contract."""
import pytest

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.targets.characters import sandbag as s


def test_canonical_body_and_anchor():
    frame = s.render_sandbag_frame('idle', 0, 6)
    assert frame.size == (128, 128)
    metrics = s._measure_body_extent(frame)
    # These are the measured values of the original pale-cloth sprite.
    assert metrics['body_pixel_bbox'] == {'x': 41, 'y': 28, 'w': 48, 'h': 85}
    assert metrics['feet_pixel'] == {'x': 64.5, 'y': 112.0}
    assert metrics['feet_anchor_norm'] == {'x': 0.003906, 'y': -0.375}


def test_sparse_publication_and_death_clearance(tmp_path):
    s.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path / 'sandbag_parts.ron')
    assert fb.realize == 'parts'
    assert fb.frame_size == (128, 128)
    assert fb.feet == (64.5, 112.0)
    assert list(fb.clips) == ['idle', 'hit', 'death']
    assert s.SANDBAG_ROWS == [('idle', 6, 120), ('hit', 4, 75), ('death', 7, 112)]
    for row, count, ms in s.SANDBAG_ROWS:
        dt, poses = fb.clips[row]
        assert len(poses) == count
        assert dt == pytest.approx(ms / 1000)
        for i in range(count):
            for image in (s.render_sandbag_frame(row, i, count), fb.recompose(row, i)):
                box = image.getchannel('A').getbbox()
                assert box is not None
                assert 0 < box[0] < box[2] < 128, (row, i, box)
                assert 0 < box[1] < box[3] < 128, (row, i, box)


def test_adapter_review_rows_still_render():
    # The sparse target publishes only three rows; the shared character
    # adapter retains its broader animation vocabulary for the inspector.
    for row, timing in s.SandbagGenerator().animations().items():
        for i in range(timing['frames']):
            frame = s.render_sandbag_frame(row, i, timing['frames'])
            assert frame.size == (128, 128)
            assert frame.getchannel('A').getbbox() is not None, (row, i)
