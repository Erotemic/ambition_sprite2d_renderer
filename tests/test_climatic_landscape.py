"""Weather, material, and haze parameters change independently."""
from dataclasses import replace

import numpy as np
from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds import climate_cards as c
from ambition_sprite2d_renderer.backgrounds.climatic_landscape import (
    cloud_deck, suspended_haze, snowy_woodland, dune_sea,
)
from ambition_sprite2d_renderer.backgrounds.fantasy_landscape import LandscapeBrush, fir


def art():
    return Art(128, 'climate geometry')


def test_cloud_coverage_changes_opaque_sky():
    a=cloud_deck(art(),c.STORM,base=.35)
    b=cloud_deck(art(),c.STORM,base=.48)
    assert np.all(a[...,3]==1) and np.all(b[...,3]==1)
    assert not np.array_equal(a[...,:3],b[...,:3])


def test_haze_density_colour_and_height_independent():
    a=suspended_haze(art(),(180,205,220),bands=((.58,.10,.5),))
    b=suspended_haze(art(),(200,170,110),bands=((.58,.10,.5),))
    assert np.array_equal(a[...,3],b[...,3])
    assert not np.array_equal(a[...,:3],b[...,:3])
    thin=suspended_haze(art(),(180,205,220),bands=((.58,.10,.5),),density=.4)
    assert thin[...,3].max()<a[...,3].max()<1
    high=suspended_haze(art(),(180,205,220),bands=((.35,.10,.5),))
    assert high[80:120,:,3].sum()>a[80:120,:,3].sum()
    assert np.all(a[0,:,3]==0) and np.all(a[-1,:,3]==0)
    assert np.any((a[...,3]>0)&(a[...,3]<1))


def test_snow_material_changes_not_woodland_coverage():
    a=snowy_woodland(art(),c.WINTER_NEAR,count=7)
    b=snowy_woodland(art(),replace(c.WINTER_NEAR,snow=(240,206,190)),count=7)
    assert np.array_equal(a[...,3],b[...,3])
    assert not np.array_equal(a[...,:3],b[...,:3])
    more=snowy_woodland(art(),c.WINTER_NEAR,count=16)
    assert not np.array_equal(a[...,3],more[...,3])


def test_fir_snow_is_opt_in_and_does_not_move_rng():
    a,b,d=(art(),art(),art());ba,bb,bd=map(LandscapeBrush,(a,b,d))
    for ar,brush,kwargs in [(a,ba,{}),(b,bb,{'snow':None}),(d,bd,{'snow':(220,235,238)})]:
        fir(brush,ar.rng,.5,.7,.4,(65,110,120),**kwargs)
    assert np.array_equal(np.asarray(ba.image),np.asarray(bb.image))
    assert not np.array_equal(np.asarray(ba.image),np.asarray(bd.image))
    assert a.rng.getstate()==b.rng.getstate()==d.rng.getstate()


def test_dune_relief_and_palette_independent():
    a=dune_sea(art(),c.ARID,relief=.06)
    b=dune_sea(art(),replace(c.ARID,face=(104,102,177)),relief=.06)
    assert np.array_equal(a[...,3],b[...,3])
    assert not np.array_equal(a[...,:3],b[...,:3])
    taller=dune_sea(art(),c.ARID,relief=.10)
    assert not np.array_equal(a[...,3],taller[...,3])
