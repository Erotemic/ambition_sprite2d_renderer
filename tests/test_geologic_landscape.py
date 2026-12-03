"""Geometry and material substitution checks for the natural scenery kit."""
import numpy as np
from ambition_sprite2d_renderer.backgrounds._scenery_canvas import SceneryCanvas
from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds import geology_cards as cards
from ambition_sprite2d_renderer.backgrounds.geologic_landscape import (
    basalt_bank, flooded_lowlands, marsh, mineral_terraces, stratified_face,
    shield_slopes,
)


def _art():
    return Art(128, 'geometry test')


def _same_geometry(a, b):
    assert np.array_equal(a[:,:,3], b[:,:,3])
    assert not np.array_equal(a[:,:,:3], b[:,:,:3])


def test_basalt_material_independent_of_geometry():
    groups=((.25,5,.23),(.70,6,.32))
    a=basalt_bank(_art(),cards.BASALT,groups=groups,width=.04)
    b=basalt_bank(_art(),cards.DISTANT_BASALT,groups=groups,width=.04)
    _same_geometry(a,b)
    c=basalt_bank(_art(),cards.BASALT,groups=((.25,3,.23),(.70,4,.32)),width=.04)
    assert not np.array_equal(a[:,:,3],c[:,:,3])


def test_bedding_material_and_erosion_independent():
    profile=[(0.,.62),(.2,.49),(.4,.41),(.6,.45),(.8,.53),(1.,.62)]
    def paint(style):
        art=_art();c=SceneryCanvas(art)
        stratified_face(c,art.rand('cliff'),profile,style,levels=(.45,.5,.57,.64))
        return c.layer()
    _same_geometry(paint(cards.SHALE),paint(cards.REDSTONE))


def test_shield_peaks_are_configurable():
    def paint(peaks):
        art=_art();c=SceneryCanvas(art)
        shield_slopes(c,art.rand('range'),cards.SHIELD,peaks)
        return c.layer()
    a=paint([(.5,.36,.4)]);b=paint([(.5,.28,.4)])
    assert b[:,:,3].sum()>a[:,:,3].sum()


def test_water_palette_does_not_change_marsh_silhouette():
    clusters=((.2,.11,.24),(.6,.11,.32))
    for trees in (False,True):
        a=marsh(_art(),cards.MARSH,clusters=clusters,trees=trees)
        b=marsh(_art(),cards.SWAMP,clusters=clusters,trees=trees)
        _same_geometry(a,b)


def test_plant_morphologies_have_distinct_silhouettes():
    clusters=((.25,.11,.27),(.7,.12,.31))
    a=marsh(_art(),cards.MARSH,clusters=clusters)
    b=marsh(_art(),cards.MARSH,clusters=clusters,trees=True)
    assert not np.array_equal(a[:,:,3],b[:,:,3])


def test_water_level_and_pool_count_are_parameters():
    a=flooded_lowlands(_art(),cards.FLOODPLAIN,base=.54,pools=3)
    b=flooded_lowlands(_art(),cards.FLOODPLAIN,base=.60,pools=4)
    assert a[:,:,3].sum()>b[:,:,3].sum()
    a=mineral_terraces(_art(),cards.SINTER,(90,120,110),count=3)
    b=mineral_terraces(_art(),cards.SINTER,(90,120,110),count=5)
    assert not np.array_equal(a[:,:,3],b[:,:,3])
