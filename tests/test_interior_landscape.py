from dataclasses import replace

import numpy as np
import pytest

from ambition_sprite2d_renderer.backgrounds.artkit import Art
from ambition_sprite2d_renderer.backgrounds.interior_cards import ACADEMIC, DOMESTIC, CIVIC
from ambition_sprite2d_renderer.backgrounds.interior_landscape import ceiling, furnishings, wall, window_wall


def panel():
    return Art(256, 'interior geometry test')


@pytest.mark.parametrize('style', ['sash','lancet'])
def test_window_openings(style):
    a=panel(); layer=window_wall(a,ACADEMIC,style=style,bays=5)
    for x in (.065,.265,.465,.665,.865):
        assert layer[round(.54*(a.n-1)),round(x*(a.n-1)),3]==0
    assert layer[round(.54*(a.n-1)),round(.20*(a.n-1)),3]==1
    assert layer[round(.65*(a.n-1)),round(.10*(a.n-1)),3]==1


@pytest.mark.parametrize('vaulted',[False,True])
def test_ceiling_clearance(vaulted):
    a=panel(); layer=ceiling(a,ACADEMIC,vaulted=vaulted,bays=4)
    assert layer[round(.20*(a.n-1)),a.n//2,3]==1
    assert layer[round(.59*(a.n-1)),round(.375*(a.n-1)),3]==0


def test_material_is_independent_of_geometry():
    a=panel(); b=panel();p=replace(DOMESTIC,wood=(65,91,118),wood_light=(121,161,193),wood_dark=(34,50,74))
    first=furnishings(a,DOMESTIC,kind='books',count=4)
    second=furnishings(b,p,kind='books',count=4)
    assert np.array_equal(first[:,:,3],second[:,:,3])
    assert np.any(first[:,:,:3]!=second[:,:,:3])


def test_furnishing_count_and_clear_shoulders():
    a=panel(); three=furnishings(a,CIVIC,kind='waiting',count=3); five=furnishings(panel(),CIVIC,kind='waiting',count=5)
    assert not np.array_equal(three[:,:,3],five[:,:,3])
    for layer in (three,five):
        assert not np.any(layer[:,[0,-1],3])
        assert not np.any(layer[:int(a.n*.30),:,3])


@pytest.mark.parametrize('kind',['plaster','wainscot','ashlar','enamel'])
def test_wall_material_and_opacity(kind):
    a=panel(); layer=wall(a,DOMESTIC,kind=kind)
    assert np.all(layer[:,:,3]==1)
    assert np.isfinite(layer).all()
