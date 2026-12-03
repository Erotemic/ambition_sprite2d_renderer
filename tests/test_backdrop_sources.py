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
    if slot == 'foreground_atmosphere':
        # Atmosphere is the explicit soft-alpha exception to solid scenery.
        # It must leave some air clear and cannot be an opaque backdrop.
        assert np.isfinite(alpha).all()
        assert alpha.min() == 0 and 0 < alpha.max() < 1
        assert np.any((alpha > 0) & (alpha < 1))
    else:
        assert np.all((alpha == 0) | (alpha == 1))
        if slot == 'sky':
            assert alpha.min() == 1
        else:
            assert alpha.min() == 0 and alpha.max() == 1
    wrong_slot = next(key for key in scenes.LAYERS if key != slot)
    with pytest.raises(ValueError):
        scenes.render(source, wrong_slot, size=128)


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


@pytest.mark.parametrize('source', [name for name, (slot, _) in scenes.LAYER_SOURCES.items()
                                    if slot == scenes.FOREGROUND])
def test_foreground_source_leaves_play_clear(source):
    from PIL import Image

    w, h = 480, 270
    scale, fx, fy = scenes.RUNTIME[scenes.FOREGROUND]
    n = int(w * scale)
    image = scenes.render(source, scenes.FOREGROUND, size=256)
    panel = image.resize((n, n), Image.Resampling.BILINEAR)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            x0 = int((n-w)/2*(1+x*fx))
            y0 = int((n-h)/2*(1+y*fy))
            alpha = np.asarray(panel.crop((x0,y0,x0+w,y0+h)))[:,:,3] / 255.
            assert alpha.mean() < .12
            assert alpha[h//4:3*h//4].mean() < .02
