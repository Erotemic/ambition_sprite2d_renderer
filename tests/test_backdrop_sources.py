"""Reusable backdrop cards publish only their own slot, never a flat scene."""
import numpy as np
import pytest
from ambition_sprite2d_renderer.backgrounds import scenes
from ambition_sprite2d_renderer.backgrounds.__main__ import plan
from ambition_sprite2d_renderer.backgrounds.artkit import Art


@pytest.mark.parametrize('source', scenes.LAYER_SOURCES)
def test_source_contract(source, tmp_path):
    slot, paint = scenes.LAYER_SOURCES[source]
    assert scenes.output_layers(source) == (slot,)
    assert {p.name for p, _ in plan(tmp_path, [source]).units[source]} == {f'{source}_{slot}.png'}
    alpha = paint(Art(128, source, slot))[:, :, 3]
    assert np.all((alpha == 0) | (alpha == 1))
    assert alpha.min() == 0 and alpha.max() == 1
    with pytest.raises(ValueError):
        scenes.render(source, 'sky', size=128)


@pytest.mark.parametrize('source', scenes.LAYER_SOURCES)
@pytest.mark.parametrize('size', [256, 512])
def test_source_wrap_and_determinism(source, size):
    slot, _ = scenes.LAYER_SOURCES[source]
    image = np.asarray(scenes.render(source, slot, size=size))
    assert np.array_equal(image, np.asarray(scenes.render(source, slot, size=size)))
    tile = image.astype(np.float32)
    tile[:, :, :3] *= tile[:, :, 3:4] / 255.
    diff = np.abs(tile[:, 0, :] - tile[:, -1, :])
    assert diff[:, 3].max() <= 2
    assert diff.mean() < 2
    assert np.percentile(diff, 99) <= 6
