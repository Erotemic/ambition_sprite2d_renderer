"""The Capital landmark can be selected without replacing its skyline."""

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds import scenes


@pytest.mark.parametrize('size', [96, 256])
def test_ladder_sky_preserves_the_sunset_outside_the_landmark(size):
    base = np.asarray(scenes.render('capital_sunset', 'sky', size))
    ladder = np.asarray(scenes.render('capital_ladder_sky', 'sky', size))
    assert np.all(ladder[:, :, 3] == 255)
    # The legacy cloud screen-blend can round unchanged pixels by one LSB.
    delta = np.abs(base.astype(np.int16) - ladder.astype(np.int16))
    assert delta[:, :size // 2].max() <= 1
    assert delta[:, 3 * size // 4:].max() <= 1
    assert np.any(base != ladder)


@pytest.mark.parametrize('size', [96, 256])
def test_ladder_is_a_transparent_far_source(size):
    image = np.asarray(scenes.render('capital_corporate_ladder', 'far_backplate', size))
    alpha = image[:, :, 3]
    assert alpha.max() > 128
    assert (alpha == 0).mean() > 0.9
    assert not alpha[:, 0].any()
    assert not alpha[:, -1].any()
    assert scenes.output_layers('capital_corporate_ladder') == ('far_backplate',)
    assert scenes.output_layers('capital_ladder_sky') == ('sky',)
    assert np.array_equal(image, np.asarray(scenes.render('capital_corporate_ladder', 'far_backplate', size)))


@pytest.mark.parametrize('theme,wrong_slot', [('capital_ladder_sky', 'far_backplate'),
                                            ('capital_corporate_ladder', 'sky')])
def test_ladder_source_rejects_wrong_slot(theme, wrong_slot):
    with pytest.raises(ValueError, match='supplies only'):
        scenes.render(theme, wrong_slot, 96)
