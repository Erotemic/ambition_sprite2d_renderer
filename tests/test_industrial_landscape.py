"""Assembly options and material palettes remain independent of dimension."""
from dataclasses import replace

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds import industrial_landscape as industry
from ambition_sprite2d_renderer.backgrounds import industry_cards as cards
from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds._scenery_canvas import SceneryCanvas


def alpha_at(layer, x, y):
    n = layer.shape[0]-1
    return layer[round(y*n),round(x*n),3]


def test_material_rebind_preserves_assembly_geometry():
    art = Art(192,'industrial material')
    original = industry.loading_gantry(art,cards.STEEL)
    alternate = industry.loading_gantry(art,replace(cards.STEEL,steel=(80,92,101),accent=(130,167,152)))
    assert np.array_equal(original[:,:,3],alternate[:,:,3])
    assert not np.array_equal(original[:,:,:3],alternate[:,:,:3])


def test_pier_preserves_water_openings():
    art = Art(192,'quay materials')
    pier = industry.quay(art,cards.HARBOR,wood=True)
    wall = industry.quay(art,cards.HARBOR,wood=False)
    assert alpha_at(pier,.045,.569) == 1
    assert alpha_at(pier,.045,.659) == 0
    assert alpha_at(wall,.045,.659) == 1
    assert alpha_at(wall,.045,.86) == 0


def test_warehouse_foundation_can_be_removed_without_redrawing_buildings():
    art = Art(192,'warehouse foundation')
    grounded = industry.warehouse_district(art,cards.BRICK)
    elevated = industry.warehouse_district(art,cards.BRICK,ground=False)
    assert np.array_equal(grounded[:round(.62*art.n)],elevated[:round(.62*art.n)])
    assert alpha_at(grounded,.50,.83) == 1
    assert alpha_at(elevated,.50,.83) == 0


def test_waterwheel_has_transparent_spoke_gaps():
    art = Art(192,'wheel')
    canvas = SceneryCanvas(art)
    industry.waterwheel(canvas,.5,.5,.15,cards.HARBOR,paddles=8)
    layer = canvas.layer()
    assert alpha_at(layer,.5,.5) == 1
    assert alpha_at(layer,.5+.075,.5) == 1
    assert alpha_at(layer,.5+.075,.5+.030) == 0


def test_wheel_count_changes_geometry():
    art = Art(192,'mill count')
    a = industry.watermill_bank(art,cards.HARBOR,wheels=1)
    b = industry.watermill_bank(art,cards.HARBOR,wheels=2)
    assert not np.array_equal(a[:,:,3],b[:,:,3])
    for layer in (a,b):
        assert not layer[:,0,3].any()
        assert not layer[:,-1,3].any()


@pytest.mark.parametrize('count', [2,3])
def test_pump_bay_counts_keep_edges_continuous(count):
    art = Art(192,'pump counts')
    a = industry.pump_gallery(art,cards.STEEL,count=count)
    np.testing.assert_array_equal(a[:,0,3],a[:,-1,3])
    assert alpha_at(a,.5,.406) == 1
    assert alpha_at(a,.5,.30) == 0
