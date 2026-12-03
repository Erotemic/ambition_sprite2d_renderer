"""Check independent cave geometry, material and opening parameters."""
import numpy as np
from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds import subterranean_cards as c
from ambition_sprite2d_renderer.backgrounds.subterranean_landscape import (
    solution_arches, rooted_ceiling, river_channel, lava_tube, geode_faces, mineral_ledge,
)


def art():
    return Art(128, 'cavern geometry')


def test_rock_material_changes_without_changing_openings():
    a=solution_arches(art(),c.LIMESTONE)
    b=solution_arches(art(),c.BASALT)
    assert np.array_equal(a[...,3],b[...,3])
    assert not np.array_equal(a[...,:3],b[...,:3])
    assert a[...,3].min()==0 and a[...,3].max()==1
    assert a[100:150,40:70,3].min()==0


def test_solution_window_span_changes_open_area():
    a=solution_arches(art(),c.LIMESTONE,spans=((.5,.10),))
    b=solution_arches(art(),c.LIMESTONE,spans=((.5,.23),))
    assert b[...,3].sum()<a[...,3].sum()


def test_root_height_and_material():
    sites=((.25,.20,.017,.04),(.70,.23,.02,-.04))
    a=rooted_ceiling(art(),c.EARTH,c.ROOTS,sites=sites)
    b=rooted_ceiling(art(),c.LIMESTONE,c.ROOTS,sites=sites)
    assert np.array_equal(a[...,3],b[...,3])
    taller=rooted_ceiling(art(),c.EARTH,c.ROOTS,sites=((.25,.33,.017,.04),(.70,.23,.02,-.04)))
    assert taller[...,3].sum()>a[...,3].sum()


def test_river_bank_and_water_share_one_silhouette():
    a=river_channel(art(),c.LIMESTONE,c.WATER,shore=.51)
    b=river_channel(art(),c.LIMESTONE,c.WATER,shore=.60)
    assert a[...,3].sum()>b[...,3].sum()
    assert np.all(a[-1,:,3]==1)
    assert np.all(a[0,:,3]==0)


def test_lava_tube_rib_count_changes_detail_not_silhouette():
    a=lava_tube(art(),c.BASALT,ribs=3)
    b=lava_tube(art(),c.BASALT,ribs=5)
    assert np.array_equal(a[...,3],b[...,3])
    assert not np.array_equal(a[...,:3],b[...,:3])


def test_mineral_palette_independent_of_geometry():
    for paint,sites in [(mineral_ledge,((.25,.10),(.66,.10))),
                        (geode_faces,((.26,.07,.04),(.7,.09,.05)))]:
        a=paint(art(),c.ORE_ROCK,c.COPPER,sites=sites)
        b=paint(art(),c.ORE_ROCK,c.AMETHYST,sites=sites)
        assert np.array_equal(a[...,3],b[...,3])
        assert not np.array_equal(a[...,:3],b[...,:3])
