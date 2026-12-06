"""The danger art varies by theme without changing the terrain geometry."""
import numpy as np
import pytest

from PIL import Image

from ambition_sprite2d_renderer.terrain import fixtures, hazard_art, skins
from ambition_sprite2d_renderer.terrain.__main__ import jobs
from ambition_sprite2d_renderer.targets.props import entities


EXAMPLES = {
    None: "steel", "hobford": "fantasy", "hobford_woods": "thorn",
    "primeval": "primeval", "pirate_port": "pirate", "ninja_village": "ninja",
    "frontier": "western", "lab": "science", "math_town": "math",
    "noodly": "noodle", "art": "art", "automaton_life": "automaton",
    "neural": "neural", "authority": "authority", "military_tower": "military",
    "business_office": "business", "starlight": "candy", "void": "void",
    "history_nile": "history", "unfinished_void": "unfinished", "boss": "boss",
}


def test_every_style_has_a_representative_theme():
    assert set(EXAMPLES.values()) == set(hazard_art.STYLES)
    for skin in skins.SKINS:
        assert hazard_art.family_for_theme(skin.key) in hazard_art.STYLES
    assert hazard_art.family_for_theme("not_an_authored_theme") == "steel"


@pytest.mark.parametrize("theme,family", EXAMPLES.items())
def test_hazard_contract_and_horizontal_repeat(theme, family):
    assert hazard_art.family_for_theme(theme) == family
    assert 64 % hazard_art.STYLES[family].pitch == 0
    edge = np.asarray(fixtures.hazard_edge(theme))
    fill = np.asarray(fixtures.hazard_fill(theme))
    assert edge.shape == (24, 128, 4)
    assert fill.shape == (128, 128, 4)
    # The outward edge is predominantly transparent, but has visible tips.
    tip_alpha = 120 if hazard_art.STYLES[family].shape == "wire" else 160
    assert (edge[:5, :, 3] > tip_alpha).any()
    assert (edge[:5, :, 3] > tip_alpha).mean() < .50
    # The inward edge never has a gap in its foundation.
    assert edge[-2, :, 3].min() > 200
    for image, axes in ((edge, (1,)), (fill, (0, 1))):
        premult = image[:, :, :3].astype(float) * (image[:, :, 3:4] / 255)
        for axis in axes:
            array = np.moveaxis(premult, axis, 0)
            seam = np.abs(array[0] - array[-1]).mean()
            interior = np.abs(np.diff(array, axis=0)).mean(axis=(1, 2))
            assert seam <= np.percentile(interior, 99) + 4
    assert np.array_equal(edge, np.asarray(fixtures.hazard_edge(theme)))


@pytest.mark.parametrize("theme", EXAMPLES)
def test_hazard_tip_gaps_remain_clear_at_reduced_scale(theme):
    edge = fixtures.hazard_edge(theme)
    alpha = np.asarray(edge)[:, :, 3]
    # No rectangular tint across the open space above the teeth. Local glow
    # is allowed, but the silhouette must remain separated from its neighbours.
    assert (alpha[:5] < 12).mean() >= .5
    small = np.asarray(edge.resize((64, 12), Image.Resampling.BOX))[:, :, 3]
    family = hazard_art.family_for_theme(theme)
    strong_alpha = 96 if hazard_art.STYLES[family].shape == "wire" else 160
    assert (small[:4] > strong_alpha).sum() >= 16 if hazard_art.STYLES[family].shape == "wire" else (small[:4] > strong_alpha).sum() >= 20
    assert (small[:4] < 32).mean() >= .3


def test_skin_publication_jobs_use_the_theme_not_the_default():
    # Exercise the production job closures, not just the standalone painters.
    selected = { (theme, part): draw for theme, part, _, draw in jobs(["noodly", "lab"])
                 if part in {"hazard_edge", "hazard_fill"} }
    for part in ("hazard_edge", "hazard_fill"):
        for theme in ("noodly", "lab"):
            assert selected[theme, part]().tobytes() == getattr(fixtures, part)(theme).tobytes()
        assert selected["noodly", part]().tobytes() != selected["lab", part]().tobytes()


def test_fallback_keeps_native_size_and_shares_blades():
    spec = next(s for s in entities.ENTITY_SPECS if s.key == "hazard_tile")
    tile = entities.render_entity_sprite(spec)
    assert tile.size == (32, 16)
    assert np.asarray(tile)[-1, :, 3].min() == 255
    assert tile.tobytes() == hazard_art.fallback_tile().tobytes()
