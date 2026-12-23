"""The parallax scenes keep the contract the game draws them by."""

from __future__ import annotations

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds import scenes

SMALL = 96


@pytest.mark.parametrize("theme", sorted(scenes.SCENES))
def test_a_scene_has_an_opaque_sky_and_layers_the_sky_shows_through(theme: str) -> None:
    # The sky is the last thing behind a room: a hole in it shows the clear
    # colour. Each other layer is in front of it, so a layer with no empty
    # part hides the sky and each layer behind it.
    for layer in scenes.LAYERS:
        image = scenes.render(theme, layer, size=SMALL)
        if image is None:
            assert layer == scenes.FOREGROUND, "only a foreground can be absent"
            continue
        assert image.size == (SMALL, SMALL)
        alpha = np.asarray(image)[:, :, 3]
        if layer == "sky":
            assert alpha.min() == 255, f"{theme} sky has a hole"
        elif (theme, layer) == ("forest", "foreground_atmosphere"):
            assert alpha.max() == 0, "Forest mist is painted into the sky card"
        elif (theme, layer) == ("frontier_interior", "near_background"):
            assert alpha.max() == 0, "Frontier interiors place furnishings as props"
        elif theme == "castle_godwin_throne":
            assert alpha.max() == 0, "The hall is scenery cards, and only its air is a panel"
        elif (theme, layer) == ("skybridge", "foreground_atmosphere"):
            assert alpha.max() == 0, "Skybridge cloud shading is on the sky card"
        else:
            assert alpha.max() > 0, f"{theme} {layer} draws nothing"
            assert (alpha < 16).mean() > 0.05, f"{theme} {layer} hides what is behind it"


def test_a_scene_is_the_same_picture_each_time() -> None:
    first = np.asarray(scenes.render("cove", "near_background", size=SMALL))
    second = np.asarray(scenes.render("cove", "near_background", size=SMALL))
    assert (first == second).all()


def test_the_view_shows_the_middle_band_of_each_panel() -> None:
    # A panel that is white only in the band a 16:9 view shows of it at the
    # middle of a room must fill the view, and the same band moved off the
    # middle must not.
    from PIL import Image

    def panel(v0: float, v1: float, size: int = 256) -> Image.Image:
        image = Image.new("RGBA", (size, size), (0, 0, 0, 255))
        image.paste((255, 255, 255, 255), (0, int(v0 * size), size, int(v1 * size)))
        return image

    clear = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    layers = {key: clear for key in scenes.LAYERS}
    layers[scenes.FOREGROUND] = None
    layers["sky"] = panel(0.25, 0.75)
    assert np.asarray(scenes.view(layers, (320, 180))).min() == 255
    layers["sky"] = panel(0.0, 0.25)
    assert np.asarray(scenes.view(layers, (320, 180)))[:, :, :3].max() == 0


@pytest.mark.parametrize("theme", sorted(scenes.SCENES))
def test_a_foreground_leaves_the_middle_of_the_view_empty(theme: str) -> None:
    # The foreground is in front of the play. What a view at rest shows of it
    # must be empty in its middle half, and the layer must hide little of the
    # view in all.
    from ambition_sprite2d_renderer.backgrounds import foregrounds

    image = scenes.render(theme, scenes.FOREGROUND, size=256)
    if image is None:
        return
    alpha = np.asarray(image)[:, :, 3].astype(float) / 255.0
    top, bottom = int(foregrounds.REST_TOP * 256), int(foregrounds.REST_BOTTOM * 256)
    rest = alpha[top:bottom]
    quarter = rest.shape[0] // 4
    assert rest[quarter : 3 * quarter].mean() < 0.02, f"{theme} foreground is in the middle of the view"
    assert rest.mean() < 0.16, f"{theme} foreground hides too much of the view"


def test_the_flat_backdrop_is_opaque_and_leaves_out_the_foreground() -> None:
    # A tier with no parallax draws only this behind the play: a hole shows the
    # clear colour. The foreground is in front of the play, so it is not in it.
    layers = {layer: scenes.render("cove", layer, size=SMALL) for layer in scenes.LAYERS}
    flat = scenes.flat(layers)
    assert flat.size == (scenes.FLAT_SIDE, scenes.FLAT_SIDE)
    assert np.asarray(flat)[:, :, 3].min() == 255
    without = scenes.flat({**layers, scenes.FOREGROUND: None})
    assert (np.asarray(flat) == np.asarray(without)).all()


def test_the_space_parts_publish_at_their_sizes_and_the_dark_fades_to_clear() -> None:
    # The game poses each part by its size in the table, and slides the dark
    # down with its soft edge as the front: whole above `DARK_TO_V`, clear at
    # its bottom.
    from ambition_sprite2d_renderer.backgrounds import sky_parts

    for name in sky_parts.PARTS:
        assert sky_parts.render(name).size == sky_parts.SIZES[name], name
    alpha = np.asarray(sky_parts.render("mockingbird_space"))[:, :, 3].astype(float) / 255.0
    v = sky_parts.SPACE_V
    whole_row = int((sky_parts.DARK_TO_V - v[0]) / (v[1] - v[0]) * alpha.shape[0]) - 2
    assert alpha[:whole_row].min() > 0.99, "the dark has a hole above its front"
    assert alpha[-1].max() < 0.02, "the dark does not fade to clear at its bottom"
