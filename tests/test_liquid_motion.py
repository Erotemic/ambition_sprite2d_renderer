"""The shared liquid atlases' layout, periodic motion, and sampling guards."""
import numpy as np
import pytest

from ambition_sprite2d_renderer.terrain import liquid_motion as lm
from ambition_sprite2d_renderer.terrain.__main__ import jobs


@pytest.mark.parametrize('look', [lm.CLEAR, lm.MURKY], ids=['clear', 'murky'])
@pytest.mark.parametrize('draw,repeat_y', [(lm.body, True), (lm.surface, False)], ids=['body', 'surface'])
def test_periodic_guarded_atlas(look, draw, repeat_y):
    frames = [np.asarray(draw(look, i)) for i in range(lm.FRAMES)]
    assert len({f.tobytes() for f in frames}) == lm.FRAMES
    assert np.array_equal(frames[0], draw(look, lm.FRAMES))
    h, w, _ = frames[0].shape
    page = np.asarray(lm.atlas(look, draw, repeat_y=repeat_y))
    assert page.shape == ((h + 2) * 8, (w + 2) * 2, 4)
    for i, f in enumerate(frames):
        x, y = (i % 2) * (w + 2), (i // 2) * (h + 2)
        cell = page[y:y+h+2, x:x+w+2]
        assert np.array_equal(cell[1:-1, 1:-1], f)
        assert np.array_equal(cell[1:-1, 0], f[:, -1])
        assert np.array_equal(cell[1:-1, -1], f[:, 0])
        assert np.array_equal(cell[0], cell[-2 if repeat_y else 1])
        assert np.array_equal(cell[-1], cell[1 if repeat_y else -2])
        rgb = f[:, :, :3].astype(float) * f[:, :, 3:4] / 255
        seam = np.abs(rgb[:, 0] - rgb[:, -1]).mean()
        inside = np.abs(rgb[:, 1:] - rgb[:, :-1]).mean(axis=(0, 2))
        assert seam <= np.percentile(inside, 99) + 4
        if repeat_y:
            assert np.abs(rgb[0] - rgb[-1]).mean() < 1
            assert f[:, :, 3].min() == round(look.alpha * 255)
        else:
            assert not f[-1, :, 3].any()


def test_liquid_is_an_independently_regenerable_product():
    assert {(unit, part) for unit, part, _, _ in jobs(['liquid'])} == {
        ('liquid', part) for part in lm.PAINTERS
    }
    assert sum(fn().width * fn().height * 4 for fn in lm.PAINTERS.values()) == 5415936
