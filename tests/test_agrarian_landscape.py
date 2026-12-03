"""Palette, morphology and texture reuse are independently configurable."""
from dataclasses import replace

import numpy as np
from ambition_sprite2d_renderer.backgrounds import agrarian_landscape as ag
from ambition_sprite2d_renderer.backgrounds import history_agriculture_cards as cards
from ambition_sprite2d_renderer.backgrounds.artkit import Art


def test_settlement_material_rebind_preserves_geometry():
    a=ag.settlement(Art(192,'rebind test'),cards.DRY,cards.ADOBE,form='adobe')
    b=ag.settlement(Art(192,'rebind test'),cards.DRY,replace(cards.ADOBE,wall=(151,117,88)),form='adobe')
    assert np.array_equal(a[:,:,3],b[:,:,3])
    assert not np.array_equal(a[:,:,:3],b[:,:,:3])


def test_crop_palette_rebind_preserves_geometry():
    a=ag.crop_field(Art(192,'crop rebind'),cards.DRY,cards.WHEAT)
    b=ag.crop_field(Art(192,'crop rebind'),cards.DRY,replace(cards.WHEAT,seed=(183,149,95)))
    assert np.array_equal(a[:,:,3],b[:,:,3])
    assert not np.array_equal(a[:,:,:3],b[:,:,:3])


def test_shared_terrain_supports_distinct_forms():
    a=ag.cultivated_terrain(Art(192,'terrain form'),cards.UPLAND,relief=.09,terraces=False)
    b=ag.cultivated_terrain(Art(192,'terrain form'),cards.UPLAND,relief=.09,terraces=True)
    assert np.array_equal(a[:,:,3],b[:,:,3])
    assert not np.array_equal(a[:,:,:3],b[:,:,:3])
